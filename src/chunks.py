"""Token windows, independent caches and max pooling by parent."""
import json
from time import perf_counter
from study import OUT, SemanticRetriever, validate


def windows(tokens, size, overlap):
    if not 0 <= overlap < size:
        raise ValueError("Expected 0 <= overlap < size")
    for start in range(0, len(tokens), size-overlap):
        yield tokens[start:start+size]
        if start+size >= len(tokens):
            break


def parents(hits, k):
    best = {}
    for hit in hits:
        parent = hit["document_id"].rsplit(":",1)[0]
        if parent not in best:
            best[parent] = dict(hit, document_id=parent, chunk_id=hit["document_id"])
        if len(best) == k:
            break
    return list(best.values())


class ChunkRetriever(SemanticRetriever):
    def __init__(self, size, overlap):
        self.size, self.overlap = size, overlap
        self.built = None
        super().__init__(index_dir=f"results/chunks-{size}-{overlap}")

    def load_documents(self):
        super().load_documents()
        tok = self.model.tokenizer
        if self.size + tok.num_special_tokens_to_add() > self.model.max_seq_length:
            raise ValueError("Window exceeds model limit")
        self.full = dict(zip(self.document_ids,self.documents))
        self.documents, self.document_ids = [], []
        for parent, doc in self.full.items():
            tokens = tok.encode(doc, add_special_tokens=False, truncation=False)
            for i, piece in enumerate(windows(tokens,self.size,self.overlap)):
                text = tok.decode(piece, clean_up_tokenization_spaces=False)
                self.document_ids.append(f"{parent}:{i}")
                self.documents.append(text)

    def _metadata(self):
        import hashlib
        return dict(super()._metadata(), size=self.size, overlap=self.overlap,
                    parent_sha256=hashlib.sha256(json.dumps(self.full).encode()).hexdigest())

    def build_index(self):
        start = perf_counter()
        super().build_index()
        self.built = perf_counter()-start

    def search(self, query, top_k=5):
        # Exact search over this small corpus, so repeated parents cannot crowd out other hits.
        hits = super().search(query, self.index.ntotal)
        result = parents(hits, top_k)
        for h in result:
            h["excerpt"] = h["text"]
            h["text"] = self.full[h["document_id"]]
        return result


if __name__ == "__main__":
    records = []
    engines = {"control":SemanticRetriever()}
    for size, overlap in [(160,24),(240,32)]:
        name = f"{size}-{overlap}"
        first = ChunkRetriever(size,overlap)
        start = perf_counter()
        cached = ChunkRetriever(size,overlap)
        assert cached.built is None
        records.append(dict(name=name,build_s=first.built,init_s=perf_counter()-start,
                            bytes=first.index_file.stat().st_size, vectors=first.index.ntotal))
        import pandas as pd
        path = OUT/"chunks.csv"
        if path.exists():
            old = pd.read_csv(path).set_index("name")
            if name in old.index and first.built is None:
                records[-1]["build_s"] = old.loc[name,"build_s"]
        pd.DataFrame(records).to_csv(path,index=False)
        engines[name] = cached
    winner = validate("chunk",engines)
    config = dict(pool=int((OUT/"pool.json").read_text()), chunk=list(map(int,winner.split("-"))),
                  seed=42, fetch=20, rrf=60, max_pair_tokens=256)
    frozen = OUT/"frozen.json"
    if frozen.exists() and json.loads(frozen.read_text()) != config:
        raise RuntimeError("Archive previous reports before changing frozen settings")
    frozen.write_text(json.dumps(config,indent=2))
