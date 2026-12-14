
import math


def precision_at_k(retrieved, relevant, k=5):
    top_k = retrieved[:k]

    if not top_k:
        return 0.0

    relevant_count = sum(
        1 for doc_id in top_k if doc_id in relevant
    )

    return relevant_count / k


def recall_at_k(retrieved, relevant, k=5):
    if not relevant:
        return 0.0

    top_k = retrieved[:k]

    relevant_count = sum(
        1 for doc_id in top_k if doc_id in relevant
    )

    return relevant_count / len(relevant)


def reciprocal_rank(retrieved, relevant):
    for rank, doc_id in enumerate(retrieved, start=1):
        if doc_id in relevant:
            return 1 / rank

    return 0.0


def ndcg_at_k(retrieved, relevance_scores, k=5):
    top_k = retrieved[:k]

    dcg = sum(
        relevance_scores.get(doc_id, 0) / math.log2(rank + 1)
        for rank, doc_id in enumerate(top_k, start=1)
    )

    ideal_scores = sorted(
        relevance_scores.values(),
        reverse=True
    )[:k]

    idcg = sum(
        score / math.log2(rank + 1)
        for rank, score in enumerate(ideal_scores, start=1)
    )

    return dcg / idcg if idcg > 0 else 0.0


if __name__ == "__main__":
    retrieved = ["doc1", "doc2", "doc3", "doc4", "doc5"]

    relevance_scores = {
        "doc1": 1,
        "doc3": 1,
        "doc5": 1
    }

    relevant = set(relevance_scores)

    print("Precision@5:", precision_at_k(retrieved, relevant))
    print("Recall@5:", recall_at_k(retrieved, relevant))
    print("MRR:", reciprocal_rank(retrieved, relevant))
    print("nDCG@5:", ndcg_at_k(retrieved, relevance_scores))
