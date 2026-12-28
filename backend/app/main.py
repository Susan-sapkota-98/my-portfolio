
import re
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.document_loader import load_documents
from app.chunker import chunk_documents
from app.vector_store import (
    build_vector_store,
    search_similar_chunks,
    get_chunks_by_source
)
from app.answer_generator import generate_answer, rewrite_question


@asynccontextmanager
async def lifespan(app: FastAPI):
    documents = load_documents()

    if not documents:
        raise RuntimeError("No knowledge documents found.")

    chunks = chunk_documents(documents)

    if not chunks:
        raise RuntimeError("No document chunks were generated.")

    total = build_vector_store(chunks)

    print(f"Susan AI knowledge base loaded: {total} chunks")

    yield


app = FastAPI(
    title="Susan AI API",
    description="Personal AI assistant for Susan Sapkota's portfolio.",
    version="1.0.0",
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://www.susansapkota.com.np",
        "https://susansapkota.com.np",
        "https://my-portfolio-6p7jpf0cr-susan-sapkota-98s-projects.vercel.app"
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"]
)


class HistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    history: list[HistoryMessage] = Field(
        default_factory=list,
        max_length=8
    )


class Source(BaseModel):
    file: str
    section: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[Source]


def is_broad_project_question(question: str) -> bool:
    """Identify questions asking about multiple or all projects."""

    question = question.lower()

    patterns = [
        r"\bprojects\b",
        r"\bproject portfolio\b",
        r"\ball\s+projects\b",
        r"\bevery\s+project\b",
        r"\bproject list\b",
    ]

    return any(
        re.search(pattern, question)
        for pattern in patterns
    )


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "message": "Susan AI API is running."
    }


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty."
        )

    history = [
        message.model_dump()
        for message in request.history[-6:]
    ]

    try:
        # Rewrite follow-up questions using conversation history.
        search_query = rewrite_question(
            question,
            history
        )

        # Identify broad questions about all projects.
        broad_project_question = (
            is_broad_project_question(question)
            or is_broad_project_question(search_query)
        )

        # Retrieve all project chunks for broad project questions.
        if broad_project_question:
            retrieved_chunks = get_chunks_by_source(
                "projects.md"
            )

            # Fall back to BM25 if no project chunks are available.
            if not retrieved_chunks:
                retrieved_chunks = search_similar_chunks(
                    search_query,
                    top_k=12,
                    min_score=0.35
                )

        else:
            # Use normal BM25 retrieval for other questions.
            retrieved_chunks = search_similar_chunks(
                search_query,
                top_k=3,
                min_score=0.4
            )

        # Log retrieval information for debugging.
        print(f"Question: {question}")
        print(f"Search query: {search_query}")
        print(f"Broad project question: {broad_project_question}")
        print(f"Retrieved chunks: {len(retrieved_chunks)}")

        for chunk in retrieved_chunks:
            print(
                f"Source: {chunk['source']} | "
                f"Section: {chunk.get('section', 'General')} | "
                f"Score: {chunk.get('score', 0):.3f}"
            )

        # Generate an answer for BOTH broad and normal questions.
        result = generate_answer(
            question,
            retrieved_chunks,
            history
        )

        return result

    except FileNotFoundError as error:
        raise HTTPException(
            status_code=503,
            detail="The knowledge base is not available."
        ) from error

    except RuntimeError as error:
        raise HTTPException(
            status_code=503,
            detail="The AI service is not configured correctly."
        ) from error
