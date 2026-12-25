from app.vector_store import search_similar_chunks


queries = [
    "What frontend development technologies has Susan used?",
    "What backend development technologies has Susan used?",
    "Tell me about Susan's Corrective RAG project.",
    "What machine learning and AI projects has Susan worked on?"
]


for query in queries:
    print("\n" + "=" * 60)
    print("QUESTION:", query)
    print("=" * 60)

    results = search_similar_chunks(query, top_k=5)

    for result in results:
        print(
            f"\nSource: {result['source']} | "
            f"Section: {result['section']} | "
            f"Score: {result['score']:.4f}"
        )

        print(result["content"])