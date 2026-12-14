import csv
import hashlib
import json
import sqlite3
import unittest
from pathlib import Path
import pandas as pd
from openpyxl import load_workbook

ROOT=Path("data/raw/scifact")
OUT=Path("reports")


class AuditTests(unittest.TestCase):
    def test_sources(self):
        hashes=json.loads(Path("fingerprints.json").read_text(encoding="utf-8-sig"))
        for entry in hashes:
            file=entry["File"]
            path=(Path("results") if file.endswith("csv") else ROOT/"qrels" if file.endswith("tsv") else ROOT)/file
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest().upper(),entry["Hash"])
        docs,queries=[{x["_id"] for x in map(json.loads,(ROOT/p).read_text(encoding="utf8").splitlines())}
                       for p in ("corpus.jsonl","queries.jsonl")]
        self.assertEqual((len(docs),len(queries)),(5183,1109))
        splits=[]
        for name in ("train","test"):
            with (ROOT/f"qrels/{name}.tsv").open() as f:
                rows=list(csv.reader(f,delimiter="\t"))[1:]
            self.assertTrue(all(q in queries and d in docs for q,d,y in rows))
            splits.append({q for q,d,y in rows})
        self.assertFalse(splits[0]&splits[1])
        self.assertEqual((len(rows),len(splits[1])),(339,300))

    def test_reports(self):
        frame=pd.read_csv(OUT/"test.csv")
        self.assertEqual(len(frame.drop_duplicates(["qid","method"])),2100)
        means=frame.groupby("method").ndcg5.mean()
        published=pd.read_csv(OUT/"summary.csv",index_col=0).ndcg5.sort_index()
        pd.testing.assert_series_equal(means,published)
        for row in pd.read_csv("results/benchmark_summary.csv").itertuples():
            self.assertAlmostEqual(means[row.method],row.ndcg_at_5)
        self.assertTrue(all(len(set(x.split("|")))==10 for x in frame.ids))
        self.assertEqual(len(pd.read_csv(OUT/"paired.csv")),8)
        for file in ("quality.png","effects.png"):
            self.assertTrue((OUT/file).read_bytes().startswith(b"\x89PNG"))

    def test_exports(self):
        with sqlite3.connect("file:reports/ragtrust.sqlite?mode=ro",uri=True) as con:
            self.assertEqual(con.execute("pragma integrity_check").fetchone()[0],"ok")
            self.assertFalse(con.execute("pragma foreign_key_check").fetchall())
            for path in (OUT/"powerbi").glob("*.csv"):
                self.assertEqual(len(pd.read_csv(path)),con.execute(f"SELECT count(*) FROM {path.stem}").fetchone()[0])
        book=load_workbook(OUT/"RAGTrust.xlsx")
        self.assertEqual(book["Queries"].max_row,2101)
        self.assertEqual(len(book.active._charts),2)
        book.close()
