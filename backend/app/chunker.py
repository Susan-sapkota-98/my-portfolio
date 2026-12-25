from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter
)


markdown_splitter = MarkdownHeaderTextSplitter(
    headers_to_split_on=[
        ("#", "section"),
        ("##", "subsection"),
        ("###", "topic")
    ],
    strip_headers=False
)

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=500,
    chunk_overlap=60,
    separators=["\n\n", "\n", ". ", " ", ""]
)


def chunk_documents(documents):
    chunks = []

    for document in documents:
        sections = markdown_splitter.split_text(document["content"])
        chunk_id = 0

        for section in sections:
            section_name = (
                section.metadata.get("topic")
                or section.metadata.get("subsection")
                or section.metadata.get("section")
                or "General"
            )

            content = section.page_content.strip()

            if not content:
                continue

            text_chunks = text_splitter.split_text(content)

            for text in text_chunks:
                chunk_id += 1

                chunks.append({
                    "source": document["source"],
                    "section": section_name,
                    "chunk_id": chunk_id,
                    "content": text
                })

    return chunks