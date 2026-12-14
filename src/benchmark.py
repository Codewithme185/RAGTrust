
import csv
import json
import sys
import time

from pathlib import Path
from collections import defaultdict

sys.path.insert(0, str(Path(__file__).resolve().parent))

from retrieval import BM25Retriever
from semantic_retrieval import SemanticRetriever
from hybrid_retrieval import HybridRetriever

from evaluation import (
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
    ndcg_at_k
)


DATA_DIR = Path("data/raw/scifact")
RESULTS_DIR = Path("results")

K = 5


def load_queries():
    queries = {}

    with open(
        DATA_DIR / "queries.jsonl",
        "r",
        encoding="utf-8"
    ) as file:

        for line in file:
            item = json.loads(line)
            queries[str(item["_id"])] = item["text"]

    return queries


def load_qrels():
    qrels = defaultdict(dict)

    with open(
        DATA_DIR / "qrels/test.tsv",
        "r",
        encoding="utf-8"
    ) as file:

        reader = csv.reader(file, delimiter="\t")

        header = next(reader)

        if header != ["query-id", "corpus-id", "score"]:
            raise ValueError(f"Unexpected qrels header: {header}")

        for row in reader:
            query_id, doc_id, score = row

            qrels[str(query_id)][str(doc_id)] = int(score)

    return qrels


def evaluate_retriever(name, retriever, queries, qrels):

    metrics = {
        "precision": [],
        "recall": [],
        "mrr": [],
        "ndcg": []
    }

    start_time = time.perf_counter()
    evaluated = 0

    for query_id, relevance_scores in qrels.items():

        query = queries.get(query_id)

        if query is None:
            continue

        results = retriever.search(query, top_k=K)

        retrieved_ids = [
            str(item["document_id"])
            for item in results
        ]

        relevant_ids = {
            doc_id
            for doc_id, score in relevance_scores.items()
            if score > 0
        }

        metrics["precision"].append(
            precision_at_k(retrieved_ids, relevant_ids, K)
        )

        metrics["recall"].append(
            recall_at_k(retrieved_ids, relevant_ids, K)
        )

        metrics["mrr"].append(
            reciprocal_rank(retrieved_ids, relevant_ids)
        )

        metrics["ndcg"].append(
            ndcg_at_k(retrieved_ids, relevance_scores, K)
        )

        evaluated += 1

        if evaluated % 50 == 0:
            print(f"{name}: {evaluated} queries completed")

    elapsed = time.perf_counter() - start_time

    if evaluated == 0:
        raise RuntimeError(f"No queries evaluated for {name}")

    summary = {
        "method": name,
        "queries": evaluated,
        "precision_at_5": sum(metrics["precision"]) / evaluated,
        "recall_at_5": sum(metrics["recall"]) / evaluated,
        "mrr": sum(metrics["mrr"]) / evaluated,
        "ndcg_at_5": sum(metrics["ndcg"]) / evaluated,
        "search_time_seconds": elapsed,
        "avg_time_per_query_ms": (elapsed / evaluated) * 1000
    }

    return summary


def main():

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading SciFact queries and qrels...")

    queries = load_queries()
    qrels = load_qrels()

    print(f"Total dataset queries: {len(queries)}")
    print(f"Queries with test judgments: {len(qrels)}")

    print("\nInitializing BM25...")
    bm25 = BM25Retriever()

    print("\nInitializing Semantic Retriever...")
    semantic = SemanticRetriever()

    print("\nInitializing Hybrid Retriever...")
    hybrid = HybridRetriever(
        bm25=bm25,
        semantic=semantic
    )

    retrievers = [
        ("BM25", bm25),
        ("Semantic", semantic),
        ("Hybrid", hybrid)
    ]

    summaries = []

    for name, retriever in retrievers:

        print(f"\nEvaluating {name}...")

        result = evaluate_retriever(
            name,
            retriever,
            queries,
            qrels
        )

        summaries.append(result)

        print(f"{name} evaluation completed.")

    summary_file = RESULTS_DIR / "benchmark_summary.csv"

    with open(
        summary_file,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=summaries[0].keys()
        )

        writer.writeheader()
        writer.writerows(summaries)

    print("\n" + "=" * 75)
    print("RAGTRUST - SCIFACT RETRIEVAL BENCHMARK")
    print("=" * 75)

    print(
        f"{'Method':<12}"
        f"{'P@5':<12}"
        f"{'R@5':<12}"
        f"{'MRR':<12}"
        f"{'nDCG@5':<12}"
        f"{'Time(s)':<12}"
    )

    for result in summaries:

        print(
            f"{result['method']:<12}"
            f"{result['precision_at_5']:<12.4f}"
            f"{result['recall_at_5']:<12.4f}"
            f"{result['mrr']:<12.4f}"
            f"{result['ndcg_at_5']:<12.4f}"
            f"{result['search_time_seconds']:<12.2f}"
        )

    print("\nDetailed summary saved:", summary_file)


if __name__ == "__main__":
    main()
