from contextlib import asynccontextmanager

from app.document_loader import load_documents
from app.chunker import chunk_documents
from app.embedder import embed_chunks
from app.vector_store import (build_vector_store,search_similar_chunks)

from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from app.answer_generator import (
    generate_answer,
    rewrite_question
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    documents = load_documents()

    if not documents:
        raise RuntimeError("No knowledge documents found.")

    chunks = chunk_documents(documents)

    if not chunks:
        raise RuntimeError("No document chunks were generated.")

    embeddings = embed_chunks(chunks)

    total = build_vector_store(chunks, embeddings)

    print(f"Susan AI knowledge base loaded: {total} vectors")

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
        "https://susansapkota.com.np"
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
        search_query = rewrite_question(
            question,
            history
        )

        retrieved_chunks = search_similar_chunks(
            search_query,
            top_k=3,
            min_score=0.4
        )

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