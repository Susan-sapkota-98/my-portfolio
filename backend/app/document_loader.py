from pathlib import Path


DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load_documents():
    documents = []

    for file_path in DATA_DIR.glob("*.md"):
        content = file_path.read_text(encoding="utf-8").strip()

        if content:
            documents.append({
                "source": file_path.name,
                "content": content
            })

    return documents