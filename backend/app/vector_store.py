
import re

from rank_bm25 import BM25Okapi

from app.chunker import chunk_documents
from app.document_loader import load_documents


STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by",
    "can", "could", "did", "do", "does", "for", "from",
    "had", "has", "have", "he", "her", "his", "how",
    "i", "in", "is", "it", "me", "of", "on", "or",
    "please", "that", "the", "their", "them", "this",
    "to", "was", "we", "were", "what", "when", "where",
    "which", "who", "why", "with", "would", "you", "your",
    "about", "also", "tell", "use", "used", "using",
    "work", "worked", "susan", "explain", "describe",
    "show", "list", "give", "share", "provide", "know",
    "find", "want", "learn"
}


bm25_index = None
document_chunks = []
tokenized_chunks = []


def normalize_token(word):
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"

    if (
        len(word) > 3
        and word.endswith("s")
        and not word.endswith(("ss", "us", "is"))
    ):
        return word[:-1]

    return word


def tokenize(text):
    words = re.findall(r"[a-z0-9]+", text.lower())

    return [
        normalize_token(word)
        for word in words
        if word not in STOP_WORDS
    ]


def build_vector_store(chunks):
    global bm25_index, document_chunks, tokenized_chunks

    document_chunks = []
    tokenized_chunks = []

    for chunk in chunks:
        content = chunk["content"].strip()

        if not content:
            continue

        searchable_text = (
            f"{chunk.get('section', '')} {content}"
        )

        tokens = tokenize(searchable_text)

        if not tokens:
            continue

        document_chunks.append(chunk)
        tokenized_chunks.append(tokens)

    if not tokenized_chunks:
        raise ValueError("No searchable document chunks found.")

    bm25_index = BM25Okapi(tokenized_chunks)

    return len(document_chunks)


def ensure_index_exists():
    if bm25_index is not None:
        return

    documents = load_documents()
    chunks = chunk_documents(documents)

    build_vector_store(chunks)


def search_similar_chunks(query, top_k=3, min_score=0.4):
    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    ensure_index_exists()

    query_tokens = list(dict.fromkeys(tokenize(query)))

    if not query_tokens:
        return []

    query_terms = set(query_tokens)

    scores = bm25_index.get_scores(query_tokens)
    max_score = float(max(scores))

    if max_score <= 0:
        return []

    project_question = bool(
        query_terms.intersection({"project"})
    )

    skill_question = bool(
        query_terms.intersection({
            "skill",
            "frontend",
            "backend",
            "technology",
            "programming",
            "language"
        })
    )

    results = []

    for index, raw_score in enumerate(scores):
        if raw_score <= 0:
            continue

        chunk_tokens = set(tokenized_chunks[index])
        matched_terms = query_terms.intersection(chunk_tokens)

        keyword_coverage = (
            len(matched_terms) / len(query_terms)
        )

        # Require stronger keyword matching for longer questions.
        required_matches = 1 if len(query_terms) <= 2 else 2

        if len(matched_terms) < required_matches:
            continue

        if keyword_coverage < 0.5:
            continue

        normalized_score = float(raw_score) / max_score

        final_score = (
            0.75 * normalized_score
            + 0.25 * keyword_coverage
        )

        if final_score < min_score:
            continue

        result = document_chunks[index].copy()

        result["score"] = final_score
        result["bm25_score"] = float(raw_score)
        result["keyword_coverage"] = keyword_coverage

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

    return results[:top_k]
