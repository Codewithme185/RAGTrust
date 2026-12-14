# RAGTrust completion record

Local Windows CPU study, Python 3.12.10 in venv312. See [README](README.md) for run commands and [research report](docs/Research.md) for interpretation.

|Phase|Delivered and checked|
|---|---|
|1|Persistent document FAISS, SHA-256 manifest and original benchmark retained. Phase 1 recorded a 406.43 s build and 1.03 s cached startup.|
|2|Hybrid candidate pools 10/20/50 on 32 seeded training queries. Pool 50 selected at 0.722571 nDCG@5 and 6,390.55 ms. Seven tests passed at this checkpoint.|
|3|Independent validated caches for 160/24 and 240/32 windows. No overlength windows after re-tokenization. Selected 160/24 for chunk arms. Nine tests passed.|
|4|Seven methods, 300 test queries, 2,100 measurements, eight paired contrasts. Ten tests passed. Test baseline was previously observed. No tuning used test labels.|
|5|Extractive evidence, abstention and constrained local generation executed. Initial overlap filter accepted unrelated titles. Revised to abstract sentences and full content-word coverage by default. FLAN sample failed exact-copy check and fell back.|
|6|NLI and citation checks tested. 55 of 209 explicit label pairs matched. 141 insufficient. Thirteen tests passed. No generated-answer hallucination benchmark.|
|7|All eight endpoints, validation and interactive docs passed TestClient. Live localhost health and search returned 200 with five hits.|
|8|Five dashboard pages, search and answer clicks passed AppTest. Localhost health returned ok. Both smoke servers stopped.|
|9|Eight SQLite tables with integrity and foreign-key checks. 21,000 ranking rows. SQL executed. Eight Power BI CSVs, dictionary, guide and eight-sheet Excel workbook with two charts.|
|10|Model revisions and dependency freeze, documentation, local Git and ignore rules. First combined run timed out on Streamlit at 180 seconds. Increased the test timeout to 420. Final 18/18 tests passed in 46.528 seconds. pip check passed.|

## Verified test comparison

|Method|P@5|R@5|MRR@5|nDCG@5|Mean ms|Median ms|P95 ms|
|---|---:|---:|---:|---:|---:|---:|---:|
|BM25|.1580|.7284|.6132|.6360|73.88|68.33|137.68|
|Semantic|.1640|.7379|.5997|.6293|30.42|30.14|38.57|
|Hybrid|.1673|.7612|.6487|.6717|94.55|87.31|158.55|
|Rerank|.1667|.7518|.6454|.6643|4618.49|4689.05|4913.62|
|Chunk|.1620|.7370|.6172|.6415|63.49|62.38|77.38|
|ChunkHybrid|.1687|.7738|.6443|.6721|124.13|119.77|190.48|
|ChunkRerank|.1673|.7552|.6476|.6667|5051.40|4841.03|5611.93|

The first three methods reproduced original rounded quality metrics. Their original mean latencies were 51.07, 25.43 and 65.63 ms respectively. The new study measured top ten after warm-up. See [baseline](results/benchmark_summary.csv) and [full results](docs/summary.csv). Hybrid significantly exceeded Semantic and BM25 on nDCG@5 with Holm-adjusted p of .0216 and .0399. No other adjusted comparison cleared .05.

## Remaining limits

The full local pipeline ran. No PBIX was created or tested. Power BI Desktop import, Excel desktop rendering and formula recalculation, an independent clean installation and browser visual review remain unverified. Workbook checks used openpyxl. Quality claims are limited to this benchmark. The verifier needs work before practical use. No generated prose passed the sample quote guard.

All four source hashes and the original results CSV matched fingerprints.json. No common credential patterns or absolute user-home paths were found in Git-eligible text files. This was a pattern scan only. No data, model or environment removal. Review [licensing](LICENSING.md) and [portfolio notes](docs/Portfolio.md) before sharing.

## Power BI project update

Three-page editable PBIP source in powerbi/ with nine import tables. See docs/PowerBI.md, docs/PowerBI-formulas.md and docs/PowerBI-checks.csv. The export audit reconciled seven methods, eight paired tests and the NLI confusion matrix. Microsoft JSON schema checks passed for 38 report/definition files. Power BI Desktop opening, refresh, visual rendering and DAX execution remain unverified. No PBIX created.

## Desktop compatibility — 2026-12-15

The Fabric shortcut fix supersedes the earlier unverified launch status. Desktop 2.159.883.0 opened RAGTrust and exposed the expected model counts. All 39 schema checks, structural model checks and CSV reconciliation passed. Set ReportsFolder and refresh the local import and relationships before evaluating visuals or DAX. See docs/PowerBI.md. No PBIX produced.

## Dashboard captures

The [dashboard tour](README.md#dashboard-tour) shows all three populated Power BI pages and two Streamlit views. The public PBIP keeps the portable ReportsFolder parameter. Independent DAX execution has not been audited.
