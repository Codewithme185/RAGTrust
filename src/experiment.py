"""Resumable test run. Only completed rows are reused."""
import json
import csv
from time import perf_counter
from functools import lru_cache
from study import (OUT, BM25Retriever, SemanticRetriever, HybridRetriever,
                   Reranker, cases, measure)
from chunks import ChunkRetriever


@lru_cache
def engine(name):
    cfg = json.loads((OUT/"frozen.json").read_text())
    if name == "BM25":
        return BM25Retriever()
    if name == "Semantic":
        return SemanticRetriever()
    if name == "Chunk":
        return ChunkRetriever(*cfg["chunk"])
    if name in ("Hybrid","ChunkHybrid"):
        return HybridRetriever(engine("BM25"),engine("Chunk" if name.startswith("Chunk") else "Semantic"))
    if name in ("Rerank","ChunkRerank"):
        return Reranker(engine(name.replace("Rerank","Hybrid")),cfg["pool"],
                        engine("Rerank").model if name == "ChunkRerank" else None)
    raise ValueError("Unknown method")


METHODS = ["BM25","Semantic","Hybrid","Chunk","ChunkHybrid","Rerank","ChunkRerank"]


def run():
    path = OUT/"test.csv"
    lock = OUT/"test_config.json"
    frozen = (OUT/"frozen.json").read_text()
    if path.exists() and lock.read_text() != frozen:
        raise ValueError("Frozen settings changed")
    lock.write_text(frozen)
    done = set()
    if path.exists():
        with path.open() as f:
            done = {(row["method"],row["qid"]) for row in csv.DictReader(f)}
    data = cases("test")
    assert len(data)==300
    for name in METHODS:
        start = perf_counter()
        obj = engine(name)
        duration = perf_counter()-start
        print(name, "incremental initialization",duration,flush=True)
        timing = OUT/f"{name}.json"
        if not timing.exists():
            timing.write_text(json.dumps(dict(init_s=duration)))
        obj.search(data[0][1],10)
        for i,case in enumerate(data):
            if (name,case[0]) in done:
                continue
            row = measure(name,obj,case)
            with path.open("a",newline="") as f:
                writer = csv.DictWriter(f,fieldnames=list(row))
                if not f.tell():
                    writer.writeheader()
                writer.writerow(row)
            if (i+1)%50 == 0:
                print(name,i+1,flush=True)


if __name__ == "__main__":
    run()
