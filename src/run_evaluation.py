
import csv
import json
import sys
from pathlib import Path
from collections import defaultdict

sys.path.insert(0, str(Path(__file__).resolve().parent))

from retrieval import BM25Retriever
from evaluation import (
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
    ndcg_at_k
)

DATA_DIR = Path("data/raw/scifact")
K = 5

# Load test queries
queries = {}

with open(DATA_DIR / "queries.jsonl", encoding="utf-8") as file:
    for line in file:
        item = json.loads(line)
        queries[item["_id"]] = item["text"]

# Load relevance judgments
qrels = defaultdict(dict)

with open(DATA_DIR / "qrels/test.tsv", encoding="utf-8") as file:
    reader = csv.reader(file, delimiter="\t")
    header = next(reader)

    for row in reader:
        query_id, doc_id, score = row
        qrels[query_id][doc_id] = int(score)

# Initialize retriever
retriever = BM25Retriever()

results = []

for query_id, relevance_scores in qrels.items():
    query = queries.get(query_id)

    if not query:
        continue

    retrieved_results = retriever.search(query, top_k=K)

    retrieved_ids = [
        item["document_id"] for item in retrieved_results
    ]

    relevant_ids = {
        doc_id for doc_id, score in relevance_scores.items()
        if score > 0
    }

    results.append({
        "precision": precision_at_k(
            retrieved_ids, relevant_ids, K
        ),
        "recall": recall_at_k(
            retrieved_ids, relevant_ids, K
        ),
        "mrr": reciprocal_rank(
            retrieved_ids, relevant_ids
        ),
        "ndcg": ndcg_at_k(
            retrieved_ids, relevance_scores, K
        )
    })

count = len(results)

if count == 0:
    raise RuntimeError("No test queries were evaluated.")

print("\n--- SCIFACT BM25 EVALUATION ---")
print("Evaluated queries:", count)
print("Precision@5:", round(sum(r["precision"] for r in results) / count, 4))
print("Recall@5:", round(sum(r["recall"] for r in results) / count, 4))
print("MRR:", round(sum(r["mrr"] for r in results) / count, 4))
print("nDCG@5:", round(sum(r["ndcg"] for r in results) / count, 4))
