from app.vector_store import search_similar_chunks
from app.answer_generator import generate_answer


def main():
    question = "Tell me about Susan's Nepali Whisper ASR project."

    retrieved_chunks = search_similar_chunks(
        question,
        top_k=3
    )

    result = generate_answer(
        question,
        retrieved_chunks
    )

    print("\nSusan AI")
    print("=" * 50)
    print(result["answer"])

    print("\nSources")
    print("=" * 50)

    for source in result["sources"]:
        print(f"{source['file']} - {source['section']}")


if __name__ == "__main__":
    main()