
import chromadb


class ChromaVectorStore:

    def __init__(
        self,
        collection_name="documind_documents",
        persist_directory="chroma_db"
    ):
        self.client = chromadb.PersistentClient(path=persist_directory)

        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"}
        )

    def add_chunks(self, chunks: list[dict]):

        if not chunks:
            return

        self.collection.upsert(
            ids=[chunk["chunk_id"] for chunk in chunks],
            documents=[chunk["text"] for chunk in chunks],
            embeddings=[chunk["embedding"] for chunk in chunks],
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

    def search(self, query_embedding, top_k=3, document_id=None):

        if self.collection.count() == 0:
            return {
                "documents": [[]],
                "metadatas": [[]],
                "distances": [[]]
            }

        filters = {"document_id": document_id} if document_id else None

        return self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, self.collection.count()),
            where=filters
        )

    def list_documents(self):

        results = self.collection.get(include=["metadatas"])

        documents = {}

        for metadata in results["metadatas"]:
            doc_id = metadata["document_id"]

            if doc_id not in documents:
                documents[doc_id] = {
                    "document_id": doc_id,
                    "document_name": metadata["document_name"],
                    "chunk_count": 0
                }

            documents[doc_id]["chunk_count"] += 1

        return list(documents.values())

    def delete_document(self, document_id):

        self.collection.delete(
            where={"document_id": document_id}
        )

    def get_chunk_count(self):
        return self.collection.count()
