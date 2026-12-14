
import hashlib
import json
import time
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer


REVISIONS = json.loads((Path(__file__).resolve().parents[1] / "models.json").read_text(encoding="utf-8-sig"))


class SemanticRetriever:
    """Embed title and text together, truncated at the model's token limit."""

    MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

    def __init__(self, dataset_path="data/raw/scifact", *, index_dir="results"):

        self.dataset_path = Path(dataset_path)

        self.documents = []
        self.document_ids = []

        self.model = SentenceTransformer(self.MODEL_NAME, revision=REVISIONS[self.MODEL_NAME])
        # Capture before encode() changes the tokenizer's batch padding state.
        tokenizer = self.model.tokenizer.backend_tokenizer.to_str()
        self._tokenizer_hash = hashlib.sha256(tokenizer.encode()).hexdigest()

        self.index = None

        self.index_dir = Path(index_dir)
        self.metadata_file = self.index_dir / "semantic_index.metadata.json"
        self.index_file = self.index_dir / "semantic_index.faiss"
        self.ids_file = self.index_dir / "semantic_document_ids.json"

        self.load_documents()

        if not self.load_index():
            self.build_index()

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

        if not self.documents or len(set(self.document_ids)) != len(self.documents):
            raise ValueError("Expected nonempty documents with unique IDs")
        print(f"Loaded {len(self.documents)} full-text documents.")

    def _metadata(self):
        # Fingerprint the ordered inputs before token truncation.
        corpus = hashlib.sha256()
        for pair in zip(self.document_ids, self.documents):
            corpus.update(json.dumps(pair).encode() + b"\n")

        weights = hashlib.sha256()
        for name, tensor in self.model.state_dict().items():
            weights.update(name.encode())
            weights.update(tensor.detach().cpu().contiguous().numpy().tobytes())
        return {
            "schema": 1,
            "input": "title + space + text, stripped",
            "corpus_sha256": corpus.hexdigest(),
            "count": len(self.documents),
            "model": self.MODEL_NAME,
            "weights_sha256": weights.hexdigest(),
            "tokenizer_sha256": self._tokenizer_hash,
            "modules": str(self.model),
            "versions": {p: version(p) for p in ("sentence-transformers", "transformers")},
            "max_seq_length": self.model.max_seq_length,
            "dimension": self.model.get_embedding_dimension(),
            "normalize_embeddings": True,
            "index": "IndexFlatIP",
        }

    def build_index(self):

        start_time = time.perf_counter()
        metadata = self._metadata()

        print("Generating full-text document embeddings...")

        embeddings = self.model.encode(
            self.documents,
            convert_to_numpy=True,
            show_progress_bar=True,
            normalize_embeddings=metadata["normalize_embeddings"]
        )

        embeddings = np.asarray(
            embeddings,
            dtype="float32"
        )

        dimension = embeddings.shape[1]
        if embeddings.shape != (metadata["count"], metadata["dimension"]):
            raise ValueError("Unexpected document embedding shape")

        self.index = faiss.IndexFlatIP(dimension)
        self.index.add(embeddings)

        self.index_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        # Publish the manifest last so interrupted writes fail validation.
        with TemporaryDirectory(dir=self.index_dir) as tmp:
            index = Path(tmp) / self.index_file.name
            ids = Path(tmp) / self.ids_file.name
            manifest = Path(tmp) / self.metadata_file.name
            faiss.write_index(self.index, str(index))
            metadata["index_sha256"] = hashlib.sha256(index.read_bytes()).hexdigest()
            ids.write_text(json.dumps(self.document_ids), encoding="utf-8")
            manifest.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
            index.replace(self.index_file)
            ids.replace(self.ids_file)
            manifest.replace(self.metadata_file)

        elapsed = time.perf_counter() - start_time

        print("FAISS full-text index built successfully.")
        print(f"Index saved: {self.index_file}")
        print(f"Build time: {elapsed:.2f} seconds.")

    def load_index(self) -> bool:
        """Return True only after validating all local cache artifacts."""
        try:
            saved = json.loads(self.metadata_file.read_text(encoding="utf-8"))
            expected = self._metadata()
            data = self.index_file.read_bytes()
            expected["index_sha256"] = hashlib.sha256(data).hexdigest()
            if saved != expected:
                raise ValueError("metadata or index checksum mismatch")
            if json.loads(self.ids_file.read_text(encoding="utf-8")) != self.document_ids:
                raise ValueError("document ID order mismatch")
            index = faiss.deserialize_index(np.frombuffer(data, dtype=np.uint8))
            if (not isinstance(index, faiss.IndexFlatIP)
                    or index.metric_type != faiss.METRIC_INNER_PRODUCT
                    or index.d != expected["dimension"]
                    or index.ntotal != expected["count"]):
                raise ValueError("unexpected FAISS structure")
        except (OSError, ValueError, RuntimeError) as error:
            print(f"Semantic cache miss: {error}")
            return False
        self.index = index
        print("Saved FAISS index loaded successfully.")
        return True

    def search(self, query, top_k=5):

        query_embedding = self.model.encode(
            [query],
            convert_to_numpy=True,
            normalize_embeddings=True
        )

        query_embedding = np.asarray(
            query_embedding,
            dtype="float32"
        )

        top_k = min(top_k, self.index.ntotal)

        scores, indices = self.index.search(
            query_embedding,
            top_k
        )

        results = []

        for score, index in zip(scores[0], indices[0]):

            if index == -1:
                continue

            results.append({
                "document_id": self.document_ids[index],
                "score": float(score),
                "text": self.documents[index]
            })

        return results


if __name__ == "__main__":

    retriever = SemanticRetriever()

    query = "What causes cardiovascular disease?"

    results = retriever.search(query, top_k=5)

    print("\nSEMANTIC FULL-TEXT SEARCH RESULTS")

    for rank, result in enumerate(results, start=1):

        print(f"\nRank: {rank}")
        print("Document ID:", result["document_id"])
        print("Similarity:", round(result["score"], 4))
        print("Text:", result["text"][:500])
