
import re
import chromadb
from rank_bm25 import BM25Okapi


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

    @staticmethod
    def tokenize(text: str) -> list[str]:
        """Convert text into lowercase word tokens."""
        return re.findall(r"\b[a-z0-9]+\b", text.lower())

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

    def search(self, query_embedding, query_text, top_k=3, document_id=None):
        """
        Hybrid retrieval:
        1. Semantic search using ChromaDB.
        2. Keyword search using BM25.
        3. Reciprocal Rank Fusion to combine rankings.
        """

        filters = {"document_id": document_id} if document_id else None

        # Fetch documents for BM25 keyword search.
        stored = self.collection.get(
            where=filters,
            include=["documents", "metadatas"]
        )

        if not stored["ids"]:
            return {
                "ids": [[]],
                "documents": [[]],
                "metadatas": [[]],
                "distances": [[]],
                "rrf_scores": [[]]
            }

        ids = stored["ids"]
        documents = stored["documents"]
        metadatas = stored["metadatas"]

        # -----------------------------
        # 1. BM25 keyword search
        # -----------------------------

        tokenized_corpus = [
            self.tokenize(document or "")
            for document in documents
        ]

        query_tokens = self.tokenize(query_text)

        bm25_ranking = []

        if query_tokens and any(tokenized_corpus):
            bm25 = BM25Okapi(tokenized_corpus)
            bm25_scores = bm25.get_scores(query_tokens)

            bm25_ranking = sorted(
                range(len(bm25_scores)),
                key=lambda index: bm25_scores[index],
                reverse=True
            )

        # -----------------------------
        # 2. Semantic vector search
        # -----------------------------

        candidate_count = min(
            max(top_k * 5, 20),
            len(ids)
        )

        vector_results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=candidate_count,
            where=filters
        )

        vector_ids = vector_results["ids"][0]
        vector_distances = vector_results["distances"][0]

        vector_distance_map = dict(
            zip(vector_ids, vector_distances)
        )

        # -----------------------------
        # 3. Reciprocal Rank Fusion
        # -----------------------------

        rrf_constant = 60
        rrf_scores = {}

        for rank, index in enumerate(bm25_ranking, start=1):
            chunk_id = ids[index]
            rrf_scores[chunk_id] = (
                rrf_scores.get(chunk_id, 0)
                + 1 / (rrf_constant + rank)
            )

        for rank, chunk_id in enumerate(vector_ids, start=1):
            rrf_scores[chunk_id] = (
                rrf_scores.get(chunk_id, 0)
                + 1 / (rrf_constant + rank)
            )

        # Highest combined score comes first.
        ranked_ids = sorted(
            rrf_scores,
            key=rrf_scores.get,
            reverse=True
        )[:top_k]

        # Map chunk IDs back to their stored content.
        chunk_map = {
            chunk_id: (document, metadata)
            for chunk_id, document, metadata
            in zip(ids, documents, metadatas)
        }

        ranked_documents = []
        ranked_metadatas = []
        ranked_distances = []
        ranked_scores = []

        for chunk_id in ranked_ids:
            document, metadata = chunk_map[chunk_id]

            ranked_documents.append(document)
            ranked_metadatas.append(metadata)

            # None means this chunk was not returned by vector search.
            ranked_distances.append(
                vector_distance_map.get(chunk_id)
            )

            ranked_scores.append(
                round(rrf_scores[chunk_id], 6)
            )

        return {
            "ids": [ranked_ids],
            "documents": [ranked_documents],
            "metadatas": [ranked_metadatas],
            "distances": [ranked_distances],
            "rrf_scores": [ranked_scores]
        }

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

    def get_document_chunks(self, document_id):

        results = self.collection.get(
            where={"document_id": document_id},
            include=["documents", "metadatas"]
        )

        chunks = []

        for text, metadata in zip(
            results["documents"],
            results["metadatas"]
        ):
            chunks.append({
                "text": text,
                "document_id": metadata["document_id"],
                "document_name": metadata["document_name"],
                "page_number": metadata["page_number"],
                "chunk_index": metadata["chunk_index"]
            })

        return chunks
    def delete_document(self, document_id):

        self.collection.delete(
            where={"document_id": document_id}
        )

    def get_chunk_count(self):
        return self.collection.count()
