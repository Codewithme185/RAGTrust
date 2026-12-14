
import json
import re
from pathlib import Path

from rank_bm25 import BM25Okapi


class BM25Retriever:

    def __init__(self, dataset_path="data/raw/scifact"):

        self.dataset_path = Path(dataset_path)

        self.documents = []
        self.document_ids = []
        self.bm25 = None

        self.load_documents()
        self.build_index()

    def tokenize(self, text):

        return re.findall(r"\b\w+\b", text.lower())

    def load_documents(self):

        corpus_file = self.dataset_path / "corpus.jsonl"

        with open(corpus_file, "r", encoding="utf-8") as file:

            for line in file:

                item = json.loads(line)

                title = item.get("title", "")
                text = item.get("text", "")

                document = f"{title} {text}".strip()

                if document:

                    self.documents.append(document)
                    self.document_ids.append(str(item["_id"]))

        print(f"Loaded {len(self.documents)} full-text documents.")

    def build_index(self):

        tokenized_documents = [
            self.tokenize(document)
            for document in self.documents
        ]

        self.bm25 = BM25Okapi(tokenized_documents)

        print("BM25 full-text index built successfully.")

    def search(self, query, top_k=5):

        tokens = self.tokenize(query)

        if not tokens:
            return []

        scores = self.bm25.get_scores(tokens)

        ranked_indices = scores.argsort()[::-1][:top_k]

        results = []

        for index in ranked_indices:

            results.append({
                "document_id": self.document_ids[index],
                "score": float(scores[index]),
                "text": self.documents[index]
            })

        return results


if __name__ == "__main__":

    retriever = BM25Retriever()

    query = "What causes cardiovascular disease?"

    results = retriever.search(query, top_k=5)

    print("\nBM25 FULL-TEXT SEARCH RESULTS")

    for rank, result in enumerate(results, start=1):

        print(f"\nRank: {rank}")
        print("Document ID:", result["document_id"])
        print("Score:", round(result["score"], 4))
        print("Text:", result["text"][:500])
