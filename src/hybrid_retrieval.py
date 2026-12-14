
from retrieval import BM25Retriever
from semantic_retrieval import SemanticRetriever


class HybridRetriever:

    def __init__(self, bm25=None, semantic=None):

        if bm25 is None:
            print("Initializing BM25...")
            self.bm25 = BM25Retriever()
        else:
            self.bm25 = bm25

        if semantic is None:
            print("\nInitializing Semantic Search...")
            self.semantic = SemanticRetriever()
        else:
            self.semantic = semantic

        print("Hybrid Retriever initialized successfully.")

    def search(self, query, top_k=5, fetch_k=20, rrf_k=60):

        bm25_results = self.bm25.search(query, fetch_k)
        semantic_results = self.semantic.search(query, fetch_k)

        scores = {}
        documents = {}

        # BM25 ranking
        for rank, result in enumerate(bm25_results, start=1):

            doc_id = str(result["document_id"])

            scores[doc_id] = (
                scores.get(doc_id, 0) +
                1 / (rrf_k + rank)
            )

            documents[doc_id] = result["text"]

        # Semantic ranking
        for rank, result in enumerate(semantic_results, start=1):

            doc_id = str(result["document_id"])

            scores[doc_id] = (
                scores.get(doc_id, 0) +
                1 / (rrf_k + rank)
            )

            documents[doc_id] = result["text"]

        ranked = sorted(
            scores.items(),
            key=lambda item: item[1],
            reverse=True
        )

        return [
            {
                "document_id": doc_id,
                "score": float(score),
                "text": documents[doc_id]
            }
            for doc_id, score in ranked[:top_k]
        ]


if __name__ == "__main__":

    retriever = HybridRetriever()

    query = "What causes cardiovascular disease?"

    results = retriever.search(query, top_k=5)

    print("\nHYBRID SEARCH RESULTS")

    for rank, result in enumerate(results, start=1):

        print(f"\nRank: {rank}")
        print("Document ID:", result["document_id"])
        print("RRF Score:", round(result["score"], 5))
        print("Text:", result["text"][:300])
