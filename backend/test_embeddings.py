
from test_ingestion import process_pdf
from app.embeddings.embedding_generator import EmbeddingGenerator

PDF_PATH = "sample_documents/machine_learning_notes.pdf"


# 1. Extract and chunk the PDF
chunks = process_pdf(PDF_PATH)

# 2. Extract text from all chunks
texts = [chunk["text"] for chunk in chunks]

# 3. Initialize the embedding model
embedding_generator = EmbeddingGenerator()

# 4. Generate embeddings
embeddings = embedding_generator.generate_embeddings(texts)

# 5. Attach embeddings to their corresponding chunks
for chunk, embedding in zip(chunks, embeddings):
    chunk["embedding"] = embedding

# 6. Display results
print("\nTotal chunks:", len(chunks))
print("Total embeddings:", len(embeddings))

for chunk in chunks:
    print("\n" + "=" * 50)
    print("Page:", chunk["page_number"])
    print("Chunk:", chunk["chunk_index"])
    print("Embedding dimensions:", len(chunk["embedding"]))
    print("First 5 embedding values:", chunk["embedding"][:5])
