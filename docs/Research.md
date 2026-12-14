# Does more computation improve evidence retrieval?

The challenge is to find judged scientific evidence quickly and distinguish that task from deciding whether a statement follows from a source. This is a CPU case study on one collection. The original three test baselines were known before development.

## Protocol

We sampled 32 sorted training query IDs without replacement with Python seed 42. Selection maximized mean validation nDCG@5 with lower mean query latency breaking ties. The sample is small, so selection variance may be substantial. Hybrid sums reciprocal ranks with constant 60 and 20 candidates per branch. The reranking pool sweep also raises branch depth to 50 at pool 50, so this comparison includes a candidate-depth change.

|Validation arm|nDCG@5|Mean ms|
|---|---:|---:|
|Hybrid|0.6781|110|
|Pool 10|0.7038|1193|
|Pool 20|0.7132|1978|
|Pool 50|0.7226|6391|
|Semantic|0.6650|43|
|160 tokens, overlap 24|0.6519|87|
|240 tokens, overlap 32|0.6234|55|

Pool 50 and 160/24 were frozen for their respective arms before evaluating 300 test queries. The document baseline remains a control. The encoder uses normalized 384-dimensional vectors and exact FAISS inner product. Of 5,183 title-plus-text documents, 3,681 exceed 254 content tokens. Windows use token IDs, then decode and re-encode. All audited windows fit within 256 tokens including special tokens. Boundary fragments may change spelling. Each parent's strongest window determines its rank. Reranking uses the full parent clipped to a 256-token query-document pair, so late evidence can disappear again.

## Results

![Quality and timing](quality.png)

[All cutoffs and timing](summary.csv) · [Paired effects](paired.csv)

Per query we divide relevant hits by k for precision and by all known positives for recall. MRR averages reciprocal first relevant rank with zero beyond k. Hit rate measures any hit. Binary nDCG uses log2(rank+1) discount and ideal ranking normalization. Scores are macro means. Latencies are sequential wall times after one warm-up, one observation per query and method, including query encoding where applicable. Runs used at most four Torch threads. Method order was fixed. Machine load and thermal effects can affect the comparison. Original times are from a different run.

![Effects](effects.png)

Eight contrasts use paired differences in nDCG@5, 10,000 paired percentile bootstrap resamples and 20,000 two-sided sign flips with a plus-one p-value correction. Seed 42. The intervals are pointwise. Holm adjustment controls family-wise error across eight tests at 0.05, assuming query-level exchangeability under the null. Topic dependence may weaken this assumption.

- Hybrid gained 0.04243 over Semantic (95% interval 0.01531 to 0.06989, adjusted p 0.0216) and 0.03568 over BM25 (0.01071 to 0.06116, adjusted p 0.0399). Only these two contrasts cleared the threshold.
- ChunkHybrid led observed recall@5 at 0.7738 and nDCG@5 at 0.6721. Its nDCG difference from Hybrid was 0.00040 (−0.01648 to 0.01691). It improved 24 queries, tied 244 and lost 32. Its mean cost rose from 94.55 to 124.13 ms. Prefer Hybrid for a balanced default or Semantic at 30.42 ms when latency dominates.
- Rerank scored 0.6643 versus Hybrid 0.6717 (difference −0.00744, interval −0.03987 to 0.02485). It averaged 4,618 ms. Validation gains failed to carry over. This does not prove reranking harms quality. Domain mismatch and truncation are hypotheses for future controlled studies.
- Hybrid missed every known positive through rank 10 for 43 queries. In 23 more, the first hit appeared at 6–10. Another 13 recovered only some positives at five. Missing judgments can hide valid evidence. Hybrid nDCG@5 was 0.6711, 0.6676 and 0.6928 for 1–10, 11–20 and 21+ words respectively (124, 144 and 32 queries). These descriptive groups do not establish a length effect.
- Document FAISS used 7,961,133 bytes. Phase 1 recorded 406.43 s to build and 1.03 s for cached startup. The 160/24 cache used 22,073,901 bytes for 14,371 vectors, 496.10 s build and 7.59 s cached initialization. The 240/32 cache used 15,581,229 bytes for 10,144 vectors, 630.99 s build and 20.20 s initialization. Build times exclude initial corpus preparation. These are individual observations, not comparable speedup trials. BM25 is rebuilt in memory.

## Reliability

Extractive mode selects at most two abstract sentences using distinct non-stopword matches. At least two matches and full coverage are required by default. Paraphrases can be missed and topical matches need not answer the question. FLAN-T5-small attempts a constrained copy. Its output must exactly equal the source sentence. In a single smoke example extraction took 65 ms and cold local generation with fallback took 7,517 ms, excluding retrieval. The generated text failed the check. This is evidence presentation, not validated free-form synthesis.

For verification, the premise is the cited abstract sentence with highest lexical overlap. A general-domain NLI model classifies the premise and claim at a preset 0.70 confidence threshold. Missing or unknown citations, neutral labels and low confidence yield insufficient evidence. The sentence splitter can mishandle abbreviations and compound claims. Uncalibrated confidence is not a probability of truth.

SciFact query metadata supplied 209 explicitly labeled test claim-document pairs with unambiguous labels. No neutral references were inferred from missing annotations. Retrieval qrels defined split membership only. Sentence indices in metadata were not used because BEIR flattens abstracts. Of 138 support pairs, 27 were supported, 11 contradicted and 100 insufficient. Of 71 contradiction pairs, 28 were contradicted, 2 supported and 41 insufficient. Counting abstentions as misses, agreement was 55/209 (26.32%). This measures sentence selection plus classification against document labels, not generated-answer hallucination rate. No generated-answer reference set exists here. Keep evidence visible and require human review.

Future work should compare domain-specific NLI on a new validation set, use multi-sentence rationales, assess calibrated abstention, and evaluate generated answers with blinded annotators. Do not tune against this test run.
