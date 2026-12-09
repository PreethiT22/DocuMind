
from app.evaluation.metrics import (
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
    mean_reciprocal_rank
)

retrieved = ["A", "B", "C", "D"]
relevant = {"B", "D", "E"}

print("Precision@3:", precision_at_k(retrieved, relevant, 3))
print("Recall@3:", recall_at_k(retrieved, relevant, 3))
print("Reciprocal Rank:", reciprocal_rank(retrieved, relevant))

results = [
    ["A", "B", "C"],
    ["D", "E", "F"]
]

relevant_sets = [
    {"B", "C"},
    {"E"}
]

print("Mean Reciprocal Rank:", mean_reciprocal_rank(results, relevant_sets))
