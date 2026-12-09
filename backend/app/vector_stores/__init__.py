
import chromadb
from pathlib import Path


class ChromaVectorStore:

    def __init__(
        self,
        collection_name: str = "documind_documents",
        persist_directory: str = "chroma_db"
    ):

        # Create a persistent local database
        self.client = chromadb.PersistentClient(
            path=persist_directory
        )

        # Get the collection or create it if it doesn't exist
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"}
        )

    def add_chunks(self, chunks: list[dict]):

        if not chunks:
            return

        self.collection.upsert(
            ids=[
                chunk["chunk_id"]
                for chunk in chunks
            ],

            documents=[
                chunk["text"]
                for chunk in chunks
            ],

            embeddings=[
                chunk["embedding"]
                for chunk in chunks
            ],

            metadatas=[
                {
                    "document_id": chunk["document_id"],
                    "document_name": chunk["document_name"],
                    "page_number": chunk["page_number"],
                    "chunk_index": chunk["chunk_index"]
                }
                for chunk in chunks
            ]
        )

    def search(
        self,
        query_embedding: list[float],
        top_k: int = 3
    ):

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k
        )

        return results

    def get_chunk_count(self):

        return self.collection.count()
