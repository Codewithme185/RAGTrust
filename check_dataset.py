
import json
from pathlib import Path

DATA_DIR = Path("data/raw/scifact")

corpus_file = DATA_DIR / "corpus.jsonl"
queries_file = DATA_DIR / "queries.jsonl"
qrels_file = DATA_DIR / "qrels" / "test.tsv"

# Check required files
for file in [corpus_file, queries_file, qrels_file]:
    print("FOUND:" if file.exists() else "MISSING:", file)

# Count records
with open(corpus_file, encoding="utf-8") as f:
    documents = sum(1 for line in f if line.strip())

with open(queries_file, encoding="utf-8") as f:
    queries = sum(1 for line in f if line.strip())

with open(qrels_file, encoding="utf-8") as f:
    relevance_judgments = sum(1 for line in f if line.strip()) - 1

print("\n--- DATASET SUMMARY ---")
print("Documents:", documents)
print("Queries:", queries)
print("Test relevance judgments:", relevance_judgments)
print("\nDataset validation completed!")
