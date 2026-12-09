
from pathlib import Path
import hashlib

from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel, Field

from app.ingestion.ingestion_pipeline import process_pdf
from app.embeddings.embedding_generator import EmbeddingGenerator
from app.vector_stores.vector_store import ChromaVectorStore
from app.services.llm_service import (
    generate_answer,
    evaluate_faithfulness
)
from app.evaluation.metrics import (
    precision_at_k,
    recall_at_k,
    reciprocal_rank
)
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
class CompareRequest(BaseModel):
    document_id_1: str
    document_id_2: str
class EvaluationTestCase(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    relevant_chunk_ids: list[str] = Field(min_length=1)


class EvaluationRequest(BaseModel):
    test_cases: list[EvaluationTestCase] = Field(min_length=1)
    top_k: int = Field(default=3, ge=1, le=10)

class FaithfulnessRequest(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    answer: str = Field(min_length=1)
    sources: list[dict] = Field(min_length=1)
@app.get("/")
def home():
    return {
        "message": "Welcome to DocuMind API",
        "status": "running"
    }



@app.post("/documents/upload")
async def upload_document(file: UploadFile = File(...)):

    # Validate file type
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed."
        )

    # Read uploaded file
    contents = await file.read()

    if not contents:
        raise HTTPException(
            status_code=400,
            detail="Uploaded PDF is empty."
        )

    # Limit file size to 20 MB
    if len(contents) > 20 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="PDF size cannot exceed 20 MB."
        )

    # Generate document ID
    document_id = hashlib.sha256(contents).hexdigest()

    file_path = UPLOAD_DIR / f"{document_id}.pdf"

    try:
        # Save PDF
        file_path.write_bytes(contents)

        # Extract, clean and chunk PDF
        chunks = process_pdf(
            str(file_path),
            document_name=file.filename
        )

        if not chunks:
            file_path.unlink(missing_ok=True)
            raise HTTPException(
                status_code=400,
                detail="No readable text found in this PDF."
            )

        # Generate embeddings
        embeddings = embedding_generator.generate_embeddings(
            [chunk["text"] for chunk in chunks]
        )

        # Attach embeddings to chunks
        for chunk, embedding in zip(chunks, embeddings):
            chunk["embedding"] = embedding

        # Store chunks in ChromaDB
        vector_store.add_chunks(chunks)

    except HTTPException:
        raise

    except Exception as e:
        print("UPLOAD ERROR:", repr(e))

        import traceback
        traceback.print_exc()

        file_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail="Failed to process the uploaded PDF."
        )

    return {
        "message": "PDF uploaded and processed successfully.",
        "document_id": document_id,
        "document_name": file.filename,
        "total_chunks": len(chunks)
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
        query_text=request.question,
        top_k=request.top_k,
        document_id=request.document_id
    )

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]
    distances = results["distances"][0]
    rrf_scores = results["rrf_scores"][0]

    sources = []

    for text, metadata, distance, rrf_score in zip(
        documents, metadatas, distances, rrf_scores
    ):
        sources.append({
            "document_name": metadata["document_name"],
            "document_id": metadata["document_id"],
            "page_number": metadata["page_number"],
            "chunk_index": metadata["chunk_index"],
            "distance": round(distance, 4) if distance is not None else None,
            "rrf_score": rrf_score,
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


@app.post("/documents/compare")
def compare_documents(request: CompareRequest):

    # Prevent comparing the same document
    if request.document_id_1 == request.document_id_2:
        raise HTTPException(
            status_code=400,
            detail="Please select two different documents."
        )

    # Retrieve both documents
    document_1 = vector_store.get_document_chunks(
        request.document_id_1
    )

    document_2 = vector_store.get_document_chunks(
        request.document_id_2
    )

    # Validate document existence
    if not document_1:
        raise HTTPException(
            status_code=404,
            detail="First document not found."
        )

    if not document_2:
        raise HTTPException(
            status_code=404,
            detail="Second document not found."
        )

    # Prepare document content for Gemini
    content_1 = "\n\n".join(
        chunk["text"] for chunk in document_1
    )

    content_2 = "\n\n".join(
        chunk["text"] for chunk in document_2
    )

    prompt = f"""
You are a document comparison assistant.

Compare the following two documents carefully.

DOCUMENT 1: {document_1[0]["document_name"]}
{content_1}

DOCUMENT 2: {document_2[0]["document_name"]}
{content_2}

Provide your comparison using these sections:

1. Overview of each document
2. Common topics and similarities
3. Key differences
4. Information unique to Document 1
5. Information unique to Document 2
6. Final comparison summary

Only use information present in the supplied documents.
Do not invent facts.
If a document does not contain enough information for a comparison,
clearly mention that.
"""

    try:
        comparison = generate_answer(
            question=prompt,
            sources=[]
        )

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Gemini could not compare the documents. Try again later."
        )

    return {
        "message": "Documents compared successfully.",
        "document_1": {
            "document_id": request.document_id_1,
            "document_name": document_1[0]["document_name"],
            "chunk_count": len(document_1)
        },
        "document_2": {
            "document_id": request.document_id_2,
            "document_name": document_2[0]["document_name"],
            "chunk_count": len(document_2)
        },
        "comparison": comparison
    }

@app.post("/evaluation/run")
def run_evaluation(request: EvaluationRequest):

    if vector_store.get_chunk_count() == 0:
        raise HTTPException(
            status_code=404,
            detail="No documents have been uploaded yet."
        )

    results = []
    all_reciprocal_ranks = []

    for test_case in request.test_cases:

        question_embedding = embedding_generator.generate_embeddings(
            [test_case.question]
        )[0]

        retrieved = vector_store.search(
            query_embedding=question_embedding,
            query_text=test_case.question,
            top_k=request.top_k
        )

        retrieved_ids = retrieved["ids"][0]
        relevant_ids = set(test_case.relevant_chunk_ids)

        precision = precision_at_k(
            retrieved_ids, relevant_ids, request.top_k
        )

        recall = recall_at_k(
            retrieved_ids, relevant_ids, request.top_k
        )

        rr = reciprocal_rank(
            retrieved_ids, relevant_ids
        )

        all_reciprocal_ranks.append(rr)

        results.append({
            "question": test_case.question,
            "retrieved_chunk_ids": retrieved_ids,
            "relevant_chunk_ids": list(relevant_ids),
            "precision_at_k": round(precision, 4),
            "recall_at_k": round(recall, 4),
            "reciprocal_rank": round(rr, 4)
        })

    mean_rr = sum(all_reciprocal_ranks) / len(all_reciprocal_ranks)

    return {
        "message": "RAG evaluation completed successfully.",
        "top_k": request.top_k,
        "total_test_cases": len(results),
        "average_precision_at_k": round(
            sum(item["precision_at_k"] for item in results) / len(results), 4
        ),
        "average_recall_at_k": round(
            sum(item["recall_at_k"] for item in results) / len(results), 4
        ),
        "mean_reciprocal_rank": round(mean_rr, 4),
        "results": results
    }
@app.get("/evaluation/chunks")
def get_evaluation_chunks():

    results = vector_store.collection.get(
        include=["documents", "metadatas"]
    )

    chunks = []

    for chunk_id, text, metadata in zip(
        results["ids"],
        results["documents"],
        results["metadatas"]
    ):
        chunks.append({
            "chunk_id": chunk_id,
            "document_name": metadata["document_name"],
            "page_number": metadata["page_number"],
            "chunk_index": metadata["chunk_index"],
            "text": text
        })

    return {"chunks": chunks}

@app.post("/evaluation/faithfulness")
def evaluate_answer_faithfulness(request: FaithfulnessRequest):

    try:
        evaluation = evaluate_faithfulness(
            question=request.question,
            answer=request.answer,
            sources=request.sources
        )

    except Exception as e:
        print("FAITHFULNESS EVALUATION ERROR:", repr(e))

        raise HTTPException(
            status_code=502,
            detail="Gemini could not evaluate answer faithfulness."
        )

    return {
        "message": "Faithfulness evaluation completed successfully.",
        "question": request.question,
        "faithfulness": evaluation
    }
