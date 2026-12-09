
from app.ingestion.ingestion_pipeline import process_pdf
from app.embeddings.embedding_generator import EmbeddingGenerator
from app.vector_stores.vector_store import ChromaVectorStore

PDF_PATH = "sample_documents/machine_learning_notes.pdf"

# 1. Process PDF
chunks = process_pdf(PDF_PATH)

# 2. Generate embeddings
embedding_generator = EmbeddingGenerator()

texts = [chunk["text"] for chunk in chunks]
embeddings = embedding_generator.generate_embeddings(texts)

# 3. Attach embeddings
for chunk, embedding in zip(chunks, embeddings):
    chunk["embedding"] = embedding

# 4. Store in ChromaDB
vector_store = ChromaVectorStore()
vector_store.add_chunks(chunks)

# 5. Display database information
print("\n========== DOCUMIND DATABASE ==========")

print("Chunks processed:", len(chunks))
print("Total chunks stored:", vector_store.get_chunk_count())

print("\n========== DOCUMENTS ==========")

for document in vector_store.list_documents():
    print(document)
