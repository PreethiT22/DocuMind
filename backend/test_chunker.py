
from app.ingestion.chunker import create_chunks

text = """
Supervised learning uses labeled data to train machine learning models.
Unsupervised learning discovers hidden patterns in unlabeled data.
Reinforcement learning trains an agent using rewards and penalties.
"""

chunks = create_chunks(
    text,
    chunk_size=15,
    chunk_overlap=5
)

for i, chunk in enumerate(chunks):
    print(f"\nChunk {i + 1}:")
    print(chunk)
    print("Word count:", len(chunk.split()))
