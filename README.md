# RAGTrust

**Scientific evidence retrieval on a CPU** &nbsp; · &nbsp; 5,183 abstracts · 300 test queries · 7 methods

[Dashboard tour](#dashboard-tour) · [Benchmark results](#results-on-300-scifact-test-queries) · [Run locally](#windows-quick-start) · [Power BI setup](docs/PowerBI.md) · [Study protocol](docs/Research.md)

How much ranking quality does a second retrieval method buy? On SciFact, combining BM25 and MiniLM raised nDCG@5 from **0.6360 to 0.6717** at a cost of about **21 ms per query**. Reranking 50 candidates took about 49 times as long as Hybrid and showed no statistically significant gain.

![Power BI executive overview comparing ranking quality and CPU latency across seven methods](docs/screenshots/powerbi-overview.png)

## Dashboard tour

The [Power BI project](powerbi/RAGTrust.pbip) compares all 2,100 runs. The Streamlit app lets you try a question and inspect the evidence returned by each method.

| Power BI · Performance | Power BI · Reliability |
|---|---|
| [![Top-five scores, latency distributions and paired tests](docs/screenshots/powerbi-performance.png)](docs/screenshots/powerbi-performance.png) | [![Retrieval failures and verifier agreement with query text masked](docs/screenshots/powerbi-reliability.png)](docs/screenshots/powerbi-reliability.png) |
| Compare median and tail latency, then check which differences survived multiple testing. | Separate late hits from complete misses and inspect verifier errors. Query text is masked for distribution. |

| Streamlit · Overview | Streamlit · Search |
|---|---|
| [![Streamlit corpus counts and benchmark summary](docs/screenshots/streamlit-overview.png)](docs/screenshots/streamlit-overview.png) | [![Streamlit question input with Hybrid selected and five documents requested](docs/screenshots/streamlit-search.png)](docs/screenshots/streamlit-search.png) |

## Results on 300 SciFact test queries

Higher nDCG@5 rewards relevant abstracts near the top of the first five results. Recall@5 measures the fraction of judged relevant abstracts retrieved. Times are observed CPU means after warm-up.

| Pipeline | nDCG@5 | Recall@5 | Mean ms/query |
|---|---:|---:|---:|
| BM25 | 0.6360 | 0.7284 | 73.88 |
| Semantic | 0.6293 | 0.7379 | 30.42 |
| **Hybrid** | **0.6717** | **0.7612** | **94.55** |
| Rerank | 0.6643 | 0.7518 | 4,618.49 |
| Chunk | 0.6415 | 0.7370 | 63.49 |
| ChunkHybrid | 0.6721 | 0.7738 | 124.13 |
| ChunkRerank | 0.6667 | 0.7552 | 5,051.40 |

ChunkHybrid had the highest observed nDCG@5. Its small lead over Hybrid was inconclusive. Only Hybrid versus BM25 and Hybrid versus Semantic passed the 0.05 threshold after Holm correction (adjusted p = 0.0399 and 0.0216 respectively).

![SciFact quality and latency](docs/quality.png)

## Methodology

1. Index 5,183 abstracts with BM25 and normalized MiniLM embeddings in FAISS. Combine lexical and semantic results using reciprocal rank fusion (RRF).
2. Compare reranking pools and overlapping windows on 32 training queries sampled with seed 42. Freeze a pool of 50 and 160-token windows with 24-token overlap for the respective variants.
3. Rank ten parent documents per query and method. Compare the same queries across methods using 10,000 bootstrap resamples for pointwise 95% intervals and 20,000 sign flips per contrast for eight paired tests.

![Paired differences in nDCG@5 with bootstrap intervals](docs/effects.png)

## Limitations

- The original baseline scores were already known. One corpus and a small validation sample limit generalization. Timing depends on hardware and cache state.
- Retrieval scores measure relevance. The separate sentence selection and natural language inference (NLI) pipeline matched only **55 of 209** labeled pairs and returned insufficient evidence for 141. Generated-answer accuracy remains unmeasured.
- Power BI requires local exports. After reproduction, open the [PBIP project](powerbi/RAGTrust.pbip), set ReportsFolder to the absolute reports directory and refresh. Keep a local working copy of the project to avoid committing a personal path. The screenshots show the refreshed local report. Independent checks cover the CSV inputs and project structure.

## Architecture

```mermaid
flowchart LR
  A[SciFact] --> B[BM25]
  A --> C[MiniLM documents or windows]
  C --> D[Validated FAISS]
  B --> E[RRF]
  D --> E
  E --> F[Optional cross-encoder]
  E --> G
  F --> G[Extracted evidence or constrained FLAN]
  G --> H[Citation lookup and NLI]
  B --> I[Paired retrieval study]
  D --> I
  F --> I
  E --> I
  I --> J[SQLite / Excel / Power BI]
  H --> K[FastAPI and Streamlit]
  I --> K
```

Both interfaces call Python modules directly. They can run independently. This is a local research prototype. Do not use quotes or NLI predictions as medical advice or automatic fact checks.

## Windows quick start

Run PowerShell from the project root. On a new computer install Python 3.12.10, create a fresh environment with `py -3.12 -m venv venv312`, then run the setup below. Review [dataset terms](LICENSING.md) before use. Download [BEIR SciFact](https://public.ukp.informatik.tu-darmstadt.de/thakur/BEIR/datasets/scifact.zip) from the [BEIR distribution](https://github.com/beir-cellar/beir). Extract under data/raw so data/raw/scifact contains corpus.jsonl, queries.jsonl and qrels/{train,test}.tsv. Do not overwrite an existing dataset. fingerprints.json records local file bytes.

```powershell
$py = ".\venv312\Scripts\python.exe"
& $py -m pip install -r requirements.txt
& $py -m pip check
& $py src/download.py
$env:HF_HUB_OFFLINE = "1"
$env:MPLCONFIGDIR = "$PWD\outputs\mpl"
```

Set the PowerShell variables above for each terminal. On a clean checkout reproduce the reports first. The dashboard, API integration tests and artifact checks read local reports. Building both chunk indexes and running two 50-pair rerankers across 300 queries can take over an hour on a laptop.

### Reproduce the study

```powershell
& $py src/study.py
& $py src/chunks.py
& $py src/experiment.py
& $py src/analyze.py
& $py src/answers.py
& $py src/verify.py
& $py src/export.py
& $py src/audit_powerbi.py
& $py -m unittest discover -s tests -v
```

The optional src/validate_pbip.py requires Microsoft schema files cached under outputs/schema, excluded from Git. The document build and startup times in src/analyze.py are historical constants.

For a new experiment use a fresh project copy without reports/ and preserve the previous directory. study.py and chunks.py write validation rows and freeze a configuration. Check against [the saved settings](docs/frozen.json). experiment.py resumes completed rows only when the frozen file matches its test_config.json. Do not mix code or dataset revisions within a run. analyze.py requires a complete matrix. The original src/benchmark.py writes results/benchmark_summary.csv and is intentionally excluded. All model revisions are recorded in models.json. Never select a method by optimizing test judgments.

### Launch locally

```powershell
& $py -m uvicorn api:app --app-dir src --host 127.0.0.1 --port 8000 --no-access-log
# In a second terminal after setting $py and HF_HUB_OFFLINE
& $py -m streamlit run src/dashboard.py --server.address 127.0.0.1 --server.headless true --browser.gatherUsageStats false
```

Open [API docs](http://127.0.0.1:8000/docs) or [dashboard](http://127.0.0.1:8501). Models load lazily. The single-process API serializes inference and returns X-Latency-Ms. No authentication or public hosting is configured.

|Route|Input or output|
|---|---|
|GET /health|Process liveness|
|GET /models|Configured model names|
|GET /experiments|Methods and frozen settings|
|GET /metrics|Saved seven-method summary|
|POST /search|query, method and top_k from 1–10. Returns parent documents and method-specific scores|
|POST /rerank|Same request, always uses Hybrid candidates or ChunkHybrid for chunk methods|
|POST /answer|Search fields plus mode extractive or local and threshold 0.5–1 for word coverage|
|POST /verify|text with numeric citations and threshold 0–1. Returns one estimate per sentence-citation pair|

```powershell
Invoke-RestMethod http://127.0.0.1:8000/search -Method Post -ContentType application/json -Body '{"query":"What is cerebral white matter development?","method":"Hybrid","top_k":5}'
```

Methods are BM25, Semantic, Hybrid, Rerank, Chunk, ChunkHybrid and ChunkRerank. Use a citation such as [4983] after each claim. Invalid requests return 422. Missing local assets may return 503. Retrieved content is untrusted. The generator has no tools and only a verbatim source match is accepted. A limited instruction filter is not a security guarantee.

## Files

|Location|Purpose|
|---|---|
|src/retrieval.py, semantic_retrieval.py, hybrid_retrieval.py, evaluation.py|Original retrieval and metrics, pinned embedding revision|
|src/study.py, chunks.py, experiment.py, analyze.py|Validation, cached indexes, frozen test, paired statistics|
|src/answers.py, verify.py, api.py, dashboard.py|Evidence, inference and interfaces|
|src/download.py, export.py, sql/|Model preparation, schema and analytical queries|
|tests/|Cache, ranking, chunk, statistics, citation, endpoint, UI and artifact tests|
|results/|Preserved baseline and local indexes|
|reports/|Per-query data, summaries, figures, ragtrust.sqlite, RAGTrust.xlsx and powerbi/|
|docs/|Aggregate snapshots, dictionary, research and portfolio notes|

See [summary](docs/summary.csv) for all cutoffs and [dictionary](docs/dictionary.csv) for the relational columns. In summary.csv, p, r, mrr, hit and ndcg suffixes are cutoffs. ms is mean per-query time. In paired.csv, delta is method minus reference, low/high are pointwise 95% limits and holm is adjusted p. Missing in test.csv lists absent top-five relevant IDs. Row-level exports stay local.

[Paired comparisons](docs/paired.csv) · [Portfolio guide](docs/Portfolio.md) · [Project status](PROJECT_STATUS.md) · [Terms](LICENSING.md)
