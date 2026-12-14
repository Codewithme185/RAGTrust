"""Shared retrieval study primitives. Run scripts from the repository root."""
import csv
import json
import random
from pathlib import Path
from time import perf_counter
import numpy as np
import pandas as pd
import torch
from sentence_transformers import CrossEncoder
from evaluation import precision_at_k, recall_at_k, reciprocal_rank, ndcg_at_k
from hybrid_retrieval import HybridRetriever
from retrieval import BM25Retriever
from semantic_retrieval import SemanticRetriever, REVISIONS

ROOT = Path("data/raw/scifact")
OUT = Path("reports")
OUT.mkdir(exist_ok=True)
SEED = 42
torch.set_num_threads(min(torch.get_num_threads(), 4))
torch.manual_seed(SEED)
MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"


def cases(split):
    queries = {str(x["_id"]): x["text"] for x in map(json.loads, (ROOT/"queries.jsonl").read_text(encoding="utf8").splitlines())}
    labels = {}
    with (ROOT/f"qrels/{split}.tsv").open() as f:
        for q, d, y in list(csv.reader(f, delimiter="\t"))[1:]:
            if int(y) > 0:
                labels.setdefault(q, {})[d] = int(y)
    ids = sorted(labels)
    if split == "train":
        ids = random.Random(SEED).sample(ids, 32)
    return [(q, queries[q], labels[q]) for q in ids]


class Reranker:
    def __init__(self, hybrid, pool, model=None):
        self.hybrid, self.pool = hybrid, pool
        self.model = model or CrossEncoder(MODEL, revision=REVISIONS[MODEL], device="cpu", max_length=256)

    def search(self, query, top_k=5):
        if top_k > self.pool:
            raise ValueError("top_k exceeds candidate pool")
        hits = self.hybrid.search(query, self.pool, fetch_k=max(20, self.pool))
        if not hits:
            return []
        scores = self.model.predict([(query, h["text"]) for h in hits], batch_size=16, show_progress_bar=False)
        ranked = [dict(h, score=float(s)) for h, s in zip(hits, scores, strict=True)]
        return sorted(ranked, key=lambda h: -h["score"])[:top_k]


def measure(method, engine, case):
    qid, query, labels = case
    start = perf_counter()
    hits = engine.search(query, 10)
    ms = (perf_counter()-start)*1000
    ids = [h["document_id"] for h in hits]
    assert len(ids) == len(set(ids))
    row = dict(method=method, qid=qid, words=len(query.split()), ms=ms,
               ids="|".join(ids), scores="|".join(str(h["score"]) for h in hits),
               missing="|".join(sorted(set(labels)-set(ids[:5]))))
    for k in (1, 3, 5, 10):
        row[f"p{k}"] = precision_at_k(ids, labels, k)
        row[f"r{k}"] = recall_at_k(ids, labels, k)
        row[f"mrr{k}"] = reciprocal_rank(ids[:k], labels)
        row[f"hit{k}"] = int(row[f"r{k}"] > 0)
        if k >= 5:
            row[f"ndcg{k}"] = ndcg_at_k(ids, labels, k)
    row["error"] = ("miss10" if not row["hit10"] else "rank6_10" if not row["hit5"]
                    else "partial5" if row["missing"] else "complete5")
    return row


def validate(name, engines):
    rows = []
    for method, engine in engines.items():
        rows.extend(measure(method, engine, c) for c in cases("train"))
        frame = pd.DataFrame(rows)
        frame.to_csv(OUT/f"{name}_validation.csv", index=False)
        print(frame.groupby("method")[["ndcg5", "ms"]].mean(), flush=True)
    means = frame.groupby("method")[["ndcg5", "ms"]].mean()
    return means.drop("control").sort_values(["ndcg5","ms"], ascending=[False,True]).index[0]


if __name__ == "__main__":
    hybrid = HybridRetriever(BM25Retriever(), SemanticRetriever())
    model = CrossEncoder(MODEL, revision=REVISIONS[MODEL], device="cpu", max_length=256)
    selected = validate("pool", {"control":hybrid, **{str(n):Reranker(hybrid,n,model) for n in (10,20,50)}})
    (OUT/"pool.json").write_text(selected)
