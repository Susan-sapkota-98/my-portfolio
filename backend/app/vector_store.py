
import re
from pathlib import Path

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
    "work", "worked", "explain", "describe",
    "show", "list", "give", "share", "provide", "know",
    "find", "want", "learn"
}


bm25_index = None
document_chunks = []
tokenized_chunks = []


def normalize_token(word):
    """Normalize simple plural word forms."""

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
    """Convert text into normalized searchable tokens."""

    words = re.findall(r"[a-z0-9]+", text.lower())

    return [
        normalize_token(word)
        for word in words
        if word not in STOP_WORDS
    ]


def get_source_name(chunk):
    """Return the filename without its directory path."""

    return Path(str(chunk.get("source", ""))).name.lower()


def is_identity_question(query):
    """Identify questions asking about Susan's identity or introduction."""

    query = query.lower()

    mentions_susan = bool(
        re.search(r"\b(susan|sapkota)\b", query)
    )

    identity_intent = bool(
        re.search(
            r"\b(who|introduce|introduction|profile|biography|bio)\b",
            query
        )
        or re.search(r"\btell\s+me\s+about\b", query)
        or re.search(r"\bpersonal\s+background\b", query)
    )

    return mentions_susan and identity_intent


def get_preferred_source(query, query_terms):
    """Identify the most relevant knowledge-base file for a question."""

    project_terms = {
        "project", "build", "develop"
    }

    skill_terms = {
        "skill", "technical", "frontend", "backend",
        "technology", "programming", "language",
        "framework", "database", "tool", "ability"
    }

    education_terms = {
        "education", "academic", "university",
        "campus", "degree", "study", "course"
    }

    experience_terms = {
        "experience", "teaching", "teach",
        "workshop", "leadership", "spokesperson"
    }

    research_terms = {
        "research", "paper", "publication", "thesis"
    }

    # Prefer specific topics before general identity questions.
    if query_terms.intersection(project_terms):
        return "projects.md"

    if query_terms.intersection(skill_terms):
        return "skills.md"

    if query_terms.intersection(education_terms):
        return "education.md"

    if query_terms.intersection(experience_terms):
        return "experience.md"

    if query_terms.intersection(research_terms):
        return "research.md"

    if is_identity_question(query):
        return "about_me.md"

    return None


def build_vector_store(chunks):
    """Build the BM25 index from document chunks."""

    global bm25_index, document_chunks, tokenized_chunks

    document_chunks = []
    tokenized_chunks = []

    for chunk in chunks:
        content = chunk.get("content", "").strip()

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
    """Load and index documents if the BM25 index is not initialized."""

    if bm25_index is not None:
        return

    documents = load_documents()

    if not documents:
        raise FileNotFoundError("No knowledge documents found.")

    chunks = chunk_documents(documents)

    if not chunks:
        raise ValueError("No document chunks were generated.")

    build_vector_store(chunks)



def get_chunks_by_source(source):
    """Return all chunks belonging to a specific document."""

    ensure_index_exists()

    target_source = Path(source).name.lower()

    return [
        chunk.copy()
        for chunk in document_chunks
        if get_source_name(chunk) == target_source
    ]

def search_similar_chunks(query, top_k=3, min_score=0.4):
    """Retrieve relevant chunks using BM25 and keyword coverage."""

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    ensure_index_exists()

    query_tokens = list(dict.fromkeys(tokenize(query)))

    if not query_tokens:
        return []

    query_terms = set(query_tokens)

    raw_scores = bm25_index.get_scores(query_tokens)

    preferred_source = get_preferred_source(
        query,
        query_terms
    )

    candidates = []

    for index, raw_score in enumerate(raw_scores):
        chunk_tokens = set(tokenized_chunks[index])
        matched_terms = query_terms.intersection(chunk_tokens)

        if not matched_terms:
            continue

        keyword_coverage = (
            len(matched_terms) / len(query_terms)
        )

        # Short questions need at least one matching keyword.
        # Longer questions need at least two.
        required_matches = (
            1 if len(query_terms) <= 2 else 2
        )

        if len(matched_terms) < required_matches:
            continue

        if keyword_coverage < 0.5:
            continue

        candidates.append({
            "index": index,
            "raw_score": float(raw_score),
            "keyword_coverage": keyword_coverage
        })

    if not candidates:
        return []

    # Normalize BM25 scores among matching documents.
    # This also handles negative BM25 scores.
    candidate_scores = [
        item["raw_score"]
        for item in candidates
    ]

    minimum_score = min(candidate_scores)
    maximum_score = max(candidate_scores)

    score_range = maximum_score - minimum_score

    results = []

    for candidate in candidates:
        if score_range > 1e-9:
            normalized_score = (
                candidate["raw_score"] - minimum_score
            ) / score_range
        else:
            normalized_score = 1.0

        keyword_coverage = candidate["keyword_coverage"]

        final_score = (
            0.65 * normalized_score
            + 0.35 * keyword_coverage
        )

        if final_score < min_score:
            continue

        index = candidate["index"]

        result = document_chunks[index].copy()

        result["score"] = float(final_score)
        result["bm25_score"] = candidate["raw_score"]
        result["keyword_coverage"] = keyword_coverage

        results.append(result)

    if not results:
        return []

    # Prefer the relevant knowledge-base document.
    if preferred_source:
        preferred_results = [
            item for item in results
            if get_source_name(item) == preferred_source
        ]

        if preferred_results:
            results = preferred_results

    # Rank the selected results by relevance.
    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return results[:top_k]
