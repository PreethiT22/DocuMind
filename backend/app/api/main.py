
from pathlib import Path
import hashlib

from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel, Field

from app.ingestion.ingestion_pipeline import process_pdf
from app.embeddings.embedding_generator import EmbeddingGenerator
from app.vector_stores.vector_store import ChromaVectorStore
from app.services.llm_service import generate_answer
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI(
    title="DocuMind API",
    description="RAG-based document knowledge assistant",
    version="1.0.0"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

# Load the embedding model once when the API starts
embedding_generator = EmbeddingGenerator()

# Connect to the persistent vector database
vector_store = ChromaVectorStore()


class ChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    top_k: int = Field(default=3, ge=1, le=10)
    document_id: str | None = None


@app.get("/")
def home():
    return {
        "message": "Welcome to DocuMind API",
        "status": "running"
    }



@app.post("/chat")
def chat(request: ChatRequest):

    if not request.question.strip():
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    if vector_store.get_chunk_count() == 0:
        raise HTTPException(
            status_code=404,
            detail="No documents have been uploaded yet."
        )

    question_embedding = embedding_generator.generate_embeddings(
        [request.question]
    )[0]

    results = vector_store.search(
        query_embedding=question_embedding,
        top_k=request.top_k,
        document_id=request.document_id
    )

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]
    distances = results["distances"][0]

    sources = []

    for text, metadata, distance in zip(
        documents, metadatas, distances
    ):
        sources.append({
            "document_name": metadata["document_name"],
            "document_id": metadata["document_id"],
            "page_number": metadata["page_number"],
            "chunk_index": metadata["chunk_index"],
            "distance": round(distance, 4),
            "excerpt": text
        })

    if not sources:
        return {
            "question": request.question,
            "answer": "I couldn't find relevant information in the selected documents.",
            "sources": []
        }

    try:
        answer = generate_answer(
            question=request.question,
            sources=sources
        )

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Gemini could not generate an answer. Check your API configuration or try again later."
        )

    return {
        "question": request.question,
        "answer": answer,
        "sources": sources
    }



@app.get("/documents")
def get_documents():

    return {
        "documents": vector_store.list_documents()
    }


@app.delete("/documents/{document_id}")
def delete_document(document_id: str):

    documents = vector_store.list_documents()

    document_exists = any(
        document["document_id"] == document_id
        for document in documents
    )

    if not document_exists:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    vector_store.delete_document(document_id)

    file_path = UPLOAD_DIR / f"{document_id}.pdf"

    if file_path.exists():
        file_path.unlink()

    return {
        "message": "Document deleted successfully.",
        "document_id": document_id
    }


@app.post("/chat")
def chat(request: ChatRequest):

    if not request.question.strip():
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    if vector_store.get_chunk_count() == 0:
        raise HTTPException(
            status_code=404,
            detail="No documents have been uploaded yet."
        )

    question_embedding = embedding_generator.generate_embeddings(
        [request.question]
    )[0]

    results = vector_store.search(
        query_embedding=question_embedding,
        top_k=request.top_k,
        document_id=request.document_id
    )

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]
    distances = results["distances"][0]

    sources = []

    for text, metadata, distance in zip(
        documents, metadatas, distances
    ):
        sources.append({
            "document_name": metadata["document_name"],
            "document_id": metadata["document_id"],
            "page_number": metadata["page_number"],
            "chunk_index": metadata["chunk_index"],
            "distance": round(distance, 4),
            "excerpt": text
        })

    return {
        "question": request.question,
        "message": "Relevant document passages retrieved successfully.",
        "answer": None,
        "sources": sources
    }
