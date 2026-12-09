
from app.embeddings.embedding_generator import EmbeddingGenerator
from app.vector_stores.vector_store import ChromaVectorStore


# 1. Define a question
question = "Explain the difference between supervised and unsupervised learning."


# 2. Initialize the embedding model
embedding_generator = EmbeddingGenerator()


# 3. Convert the question into an embedding
query_embedding = embedding_generator.generate_embeddings(
    [question]
)[0]


# 4. Connect to the existing vector database
vector_store = ChromaVectorStore()


# 5. Search for the 3 most relevant chunks
results = vector_store.search(
    query_embedding=query_embedding,
    top_k=3
)


# 6. Display retrieved results
print("\n========== SEARCH RESULTS ==========")
print("Question:", question)

for index, (document, metadata, distance) in enumerate(
    zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0]
    ),
    start=1
):

    print("\n" + "=" * 60)
    print("Result:", index)
    print("Document:", metadata["document_name"])
    print("Page:", metadata["page_number"])
    print("Chunk:", metadata["chunk_index"])
    print("Cosine distance:", round(distance, 4))
    print("\nRetrieved text:")
    print(document)
