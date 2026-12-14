# Portfolio notes

## GitHub description

Benchmark seven scientific evidence retrieval pipelines on SciFact with BM25, MiniLM, FAISS and cross-encoders. Explore citations in Streamlit and compare quality and CPU latency in Power BI.

## GitHub topics

rag, information-retrieval, scifact, bm25, semantic-search, hybrid-search, faiss, sentence-transformers, reranking, natural-language-inference, python, fastapi, streamlit, sqlite, power-bi

## Resume bullets

- Built seven Python retrieval pipelines with BM25, MiniLM and FAISS, producing 21,000 ranked results across 300 SciFact queries.
- Improved mean nDCG@5 from 0.6360 to 0.6717 over BM25 using reciprocal rank fusion and validated the difference with a paired permutation test and Holm correction.
- Developed eight FastAPI endpoints and a Streamlit evidence explorer for search, reranking and citation checks, and audited NLI predictions against 209 labeled pairs.
- Designed a SQLite analytics database and a three-page Power BI project with 27 DAX measures to compare retrieval quality, CPU latency and verification errors.

## Interview questions

**Why use RRF?** BM25 and cosine similarities use different scales. Rank fusion combines ordered results without calibrating their raw scores.

**Why did you keep Hybrid?** The small ChunkHybrid lead had an interval spanning zero. Hybrid was faster and had higher MRR@5. Reranking added seconds and failed to reproduce its validation gain.

**How did you avoid leakage?** Selection used 32 training queries. Test settings were frozen before the new evaluation. Previously observed baseline results limit how strongly we can claim an untouched holdout.

**Why is support agreement low?** A single sentence may omit context, and the classifier is general-domain. The experiment measures both steps together. Isolating them would require reliable sentence-level alignment.

**Why separate fact tables?** A query-method has ten ranked documents but one latency. Joining them naively repeats time measurements. Claims use another grain and should never be averaged as retrieval scores.

## GitHub preparation

Run the complete audit, inspect git status and the staged diff, then commit locally if desired. Keep raw data, individual examples, caches, models, local environments and generated BI files private. Review redistribution terms before adding any outputs. Inspect the aggregate figures for identifying information. Choose a license for original code before distribution. Create a remote and push only after explicit approval.
