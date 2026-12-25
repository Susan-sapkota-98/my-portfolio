import json
from pathlib import Path
import re
import faiss
import numpy as np

from app.embedder import embed_query



STORAGE_DIR = Path(__file__).resolve().parent.parent / "storage"

INDEX_PATH = STORAGE_DIR / "faiss_index.bin"
METADATA_PATH = STORAGE_DIR / "metadata.json"

STOP_WORDS = {
    "what", "which", "who", "where", "when",
    "why", "how", "does", "do", "did",
    "has", "have", "had", "is", "are",
    "was", "were", "the", "a", "an",
    "of", "for", "to", "in", "on",
    "about", "me", "tell", "susan",
    "he", "his", "her", "and", "with",
    "used", "use", "worked", "work"
}


def get_keywords(text):
    words = set(re.findall(r"[a-z0-9]+", text.lower()))
    return words - STOP_WORDS

def build_vector_store(chunks, embeddings):
    if not chunks:
        raise ValueError("No chunks available to store.")

    if len(chunks) != len(embeddings):
        raise ValueError("Chunks and embeddings must have equal lengths.")

    embeddings = np.asarray(embeddings, dtype="float32")

    index = faiss.IndexFlatIP(embeddings.shape[1])
    index.add(embeddings)

    STORAGE_DIR.mkdir(parents=True, exist_ok=True)

    faiss.write_index(index, str(INDEX_PATH))

    with open(METADATA_PATH, "w", encoding="utf-8") as file:
        json.dump(chunks, file, ensure_ascii=False, indent=2)

    return index.ntotal


def search_similar_chunks(query, top_k=3,min_score=0.4):
    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not INDEX_PATH.exists() or not METADATA_PATH.exists():
        raise FileNotFoundError("Vector store has not been created yet.")

    index = faiss.read_index(str(INDEX_PATH))

    with open(METADATA_PATH, "r", encoding="utf-8") as file:
        metadata = json.load(file)

    if index.ntotal == 0:
        return []

    query_embedding = embed_query(query).reshape(1, -1)

    scores, indices = index.search(
        query_embedding,
        index.ntotal
    )

    query_keywords = get_keywords(query)

    project_question = bool(
        query_keywords.intersection({"project", "projects"})
    )

    skill_question = bool(
        query_keywords.intersection({
            "skill", "skills", "frontend", "backend",
            "technology", "technologies"
        })
    )

    results = []

    for similarity, index_id in zip(scores[0], indices[0]):
        if index_id == -1:
            continue

        result = metadata[index_id].copy()

        chunk_text = (
            result.get("section", "") + " " +
            result["content"]
        )

        chunk_keywords = get_keywords(chunk_text)

        if query_keywords:
            keyword_score = (
                len(query_keywords.intersection(chunk_keywords))
                / len(query_keywords)
            )
        else:
            keyword_score = 0.0

        final_score = (
            0.7 * float(similarity)
            + 0.3 * keyword_score
        )

        result["similarity"] = float(similarity)
        result["keyword_score"] = keyword_score
        result["score"] = final_score

        results.append(result)

    if project_question:
        results.sort(
            key=lambda item: (
                item["source"] == "projects.md",
                item["score"]
            ),
            reverse=True
        )

    elif skill_question:
        results.sort(
            key=lambda item: (
                item["source"] == "skills.md",
                item["score"]
            ),
            reverse=True
        )

    else:
        results.sort(
            key=lambda item: item["score"],
            reverse=True
        )

    relevant_results = [
    result for result in results
    if result["score"] >= min_score
    ]

    return relevant_results[:top_k]