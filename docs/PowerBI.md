# RAGTrust | Power BI Desktop build guide

**Start with [RAGTrust.pbip](../powerbi/RAGTrust.pbip).** This is editable project source. The report and import model are included, the local data cache is excluded. The three pages answer three questions. Which retrieval method is practical? Which differences survive statistical testing? Where do retrieval and verification fail?

[Exact Power Query and DAX expressions](PowerBI-formulas.md) · [Expected values for every method](PowerBI-checks.csv) · [Study protocol](Research.md)

## 1. Open and refresh

### October 2026 compatibility check

Power BI Desktop 2.159.883.0 opened RAGTrust after correcting the shortcut to Microsoft's [Fabric PBIP schema](https://raw.githubusercontent.com/microsoft/json-schemas/main/fabric/pbip/pbipProperties/1.0.0/schema.json). Keep the shortcut version at 1.0 and the schema URL at `https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json`. The former `powerbi/pbip` namespace caused UnrecognizedSchemaVersion. Use the checked-in project source instead of regenerating it with the old scratch builder.

Desktop listed 9 tables, 27 measures and 10 relationships. The opening session showed incomplete data and pending relationship refresh. The placeholder `C:/RAGTrust/reports` must point to the actual reports directory before refreshing. If Desktop opens in TMDL view, dismiss the introductory panel and select Report view from the left rail. The TMDL editor is unnecessary for refresh. No report rendering or DAX result is certified by this check.

For a local offline check run `.\venv312\Scripts\python.exe src/validate_pbip.py` from the repository root with the Microsoft schemas cached in outputs/schema. This validates 39 schema-bearing files including the shortcut, checks the TMSL model structure separately and follows visual field references. The cache is local and excluded from Git. The separate data audit in section 6 checks the CSV results.

1. Keep RAGTrust.pbip, RAGTrust.Report and RAGTrust.SemanticModel together under powerbi. The supplied project uses Microsoft's [PBIR report structure](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report) and [TMSL semantic model](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-dataset). Use a current Power BI Desktop for Windows. If your version lists Power BI Project or enhanced report format under File → Options and settings → Options → Preview features, enable them and restart Desktop.
2. In File Explorer open the repository's **reports** directory and copy its full path from the address bar. Include reports, omit the final slash and do not include powerbi.
3. Double-click powerbi/RAGTrust.pbip. Under Home → Transform data → Edit parameters replace the portable ReportsFolder placeholder with that full path. Alternatively open Transform data → Manage parameters → ReportsFolder → Current Value. A missing-folder message before this step is expected. The project has no imported rows until refresh.
4. Choose Close & Apply, then Home → Refresh. Use local file access. Keep source data private. Confirm nine tables in Model view and check the ten active relationships below. Do not re-import the CSVs on top of the project.
5. Use View → Fit to page. Check the values in section 6 and the visual settings in section 5. Save a working copy outside the source project using File → Save As → Power BI Desktop file (.pbix) if desired. Do not commit a local absolute path, data cache, or source text. No PBIX is supplied here.
6. If Desktop cannot open the source, start a blank report and follow sections 2–5. This is also the procedure for building it manually. Desktop opening, M and DAX execution and rendering still need local confirmation.

## 2. Exact inputs and Power Query

The eight files in reports/powerbi are the relational export. One additional file, **reports/paired.csv**, supplies inferential statistics absent from those eight. The original baseline CSV and summary reports are validation references only. Importing them as query rows would double count results.

|File relative to reports|Query name|Rows|Power Query types|
|---|---|---:|---|
|powerbi/categories.csv|categories|4|Text error, meaning|
|powerbi/claims.csv|claims|209|Text qid, doc_id, reference, label. Decimal confidence|
|powerbi/documents.csv|documents|5,183|Text doc_id, title|
|powerbi/experiments.csv|experiments|7|Text method, config|
|powerbi/latency.csv|latency|2,100|Text method, qid. Decimal ms|
|powerbi/metrics.csv|metrics|2,100|Text method, qid, error. Whole words, hit5. Decimal p5, r5, mrr5, ndcg5|
|powerbi/queries.csv|queries|1,109|Text qid, question. Add Text sample through the supplied merge|
|powerbi/rankings.csv|rankings|21,000|Text method, qid, doc_id. Whole position. Decimal score|
|paired.csv|paired|8|Text method, reference. Whole wins, ties, losses. Decimal delta, low, high, p, holm|

For a manual build, open Home → Transform data → Manage parameters → New parameter. Name it ReportsFolder, choose Text and enter the absolute path from step 2 above. Create a Blank Query for each row, starting with metrics before queries. Rename each exactly as shown. In Advanced Editor replace the entire query with the matching [M block](PowerBI-formulas.md). Enable load for all nine tables. The queries use UTF-8, CSV quoting, comma delimiter, one promoted header and explicit en-US numeric parsing. Preserve the multiline JSON in experiments[config] as one field and hide it in report view. Remove automatic Changed Type steps if using the Text/CSV wizard before pasting M.

The queries table uses a left join to distinct metrics query IDs to label Test vs Other without multiplying rows. Retain all 1,109 queries. A test-only query filter can use queries[sample] = Test. Preserve ID strings including query 0. Avoid dropping duplicate scores, filling nulls with zero, or rounding raw values. Set numeric columns to Don't summarize. Use explicit measures.

## 3. Model relationships

In Model view → Manage relationships delete any inferred links outside this list. Create active **1 to many** relationships with **Single** cross-filter direction from the left dimension to the right fact. Each destination below is a separate relationship.

|One side|Many side|
|---|---|
|experiments[method]|metrics[method], latency[method], rankings[method]|
|queries[qid]|metrics[qid], latency[qid], rankings[qid], claims[qid]|
|documents[doc_id]|rankings[doc_id], claims[doc_id]|
|categories[error]|metrics[error]|

Keep paired disconnected. Its reference column is a comparison method, while claims[reference] is a human annotation. No fact-to-fact or bidirectional relationships. The metric and latency grain is one method-query pair. Rankings adds ten positions. Claims uses a separate query-document grain. The two document tables support source inspection through the Filters pane. A document filter must never be interpreted as a recalculated retrieval benchmark.

## 4. Measures

All measures are embedded in the [model](../powerbi/RAGTrust.SemanticModel/model.bim). For manual setup select the indicated home table → Modeling → New measure and paste **one expression at a time** in [this exact list](PowerBI-formulas.md), in order. Use the stated formats. Set visual display units to None. Keep retrieval quality at four decimals, fractions labeled as rates at two percentage decimals, timing in milliseconds to two decimals and counts as integers.

Use metrics for quality. Average per query within a method. Each method has 300 rows. Use PERCENTILEX.INC for interpolated p95, matching summary.csv. The nearest-rank example in sql/analysis.sql uses another convention. Hits per second counts queries with at least one relevant top-five result per second of accumulated sequential retrieval time. It maps both method and qid to latency using TREATAS. It excludes API, loading and generation costs. Raw scores differ by pipeline and must not be averaged across methods.

## 5. Three-page design

Use a 1440 × 900 canvas, 20 px outer margins, 12–14 px gutters, pale gray #F1F5F8 background, navy #112D46 headers, white tiles and teal #087E83 for emphasis. Titles use Segoe UI Semibold. Use 24 pt card values, 12 pt tile titles and 10–11 pt table text. A navy page title sits at y=14 and a teal interpretation strip at y=828. Keep page tabs visible. The layouts and field assignments are included. Confirm sorting, interactions, label density and axis scales after refresh as these can depend on Desktop defaults.

### 01 Executive Performance Overview

- Top row, y=92. Five cards in order: Test queries, Methods, Runs, Hybrid nDCG, Hybrid mean ms. The two Hybrid measures use the designated default method. ChunkHybrid has the highest observed nDCG. Avoid calling Hybrid the statistically proven overall winner.
- Left, x=20 y=220, 676 × 322. Clustered bar. Y axis experiments[method], X axis [nDCG at 5]. Sort descending by the measure, start at zero, show four decimal labels.
- Right, x=710 y=220, 710 × 322. Scatter. Legend experiments[method], X [Mean ms], Y [nDCG at 5], tooltips [Recall at 5] and [P95 ms]. Confirm seven dots. Set X to log scale for 30–5,051 ms, Y to 0.62–0.68. If labels overlap, leave names in legend and tooltips.
- Bottom, y=556. Full-width table with experiments[method], Precision at 5, Recall at 5, MRR at 5, nDCG at 5, Hit rate at 5, Mean ms, P95 ms and Hits per second. Sort by nDCG descending. Disable totals. For manual finishing use teal data bars on Recall and amber on P95.
- Keep this page as the full test overview. In Format → Edit interactions set chart interactions with KPI cards to None to keep the scope fixed. Clear selections before saving.

### 02 Retrieval Performance and Statistical Analysis

- At y=92 use a page-local dropdown on experiments[method]. Allow multiple selections and Select all. Do not sync to page 3.
- At y=204 use two clustered bars, both with experiments[method] on Y. Left X values are Precision at 5, Recall at 5, MRR at 5 and nDCG at 5. Use a common 0–1 scale. Right X values are Median ms and P95 ms. Filter to the faster methods for a closer latency comparison.
- Lower full-width table at y=505. Use paired[method], paired[reference], [Difference], [CI low], [CI high], [Holm p], [Decision], paired[wins], paired[ties], paired[losses]. Do not summarize the counts. Turn totals off. Sort Holm p ascending. Apply a teal background for adjusted p below 0.05 and leave other values neutral. Keep text decisions visible.
- This table always represents all 300 test queries. Positive delta favors the first method. Intervals are pointwise 95% paired bootstrap intervals. The decision uses the unrounded Holm-adjusted p across eight comparisons. Filtering the charts must leave all eight contrasts visible. No new significance test is implied by slicer changes.

### 03 Query Failure and Reliability Analysis

- Five upper cards show Labeled pairs, Matched pairs, Agreement, Insufficient share and Supported share. These are NLI outcomes. The denominator is the labeled query-document pairs.
- At x=20 and 344 y=219 place dropdowns experiments[method] and categories[meaning]. Use single method selection for diagnosis and multiple outcomes. Default to all. Clear Outcome before comparing method rates. Method runs, Miss rate at 5 and No hit at 10 deliberately ignore the category dimension.
- Left middle, y=328. Stacked horizontal bar with experiments[method] as Y, [Runs] as X and categories[error] as legend. Use teal complete5, blue partial5, amber rank6_10 and coral miss10. Use absolute counts. The two last categories form no-hit-at-five. Partial retrieval still counts as a hit.
- Left bottom, y=598. Inspection table with metrics[qid], experiments[method], metrics[error], [nDCG at 5], queries[question]. Enable word wrap and sort ascending by quality. For a concrete demo select Hybrid and No judged relevant hit at 10. Verify 43 query rows. Clear both filters afterwards.
- Right top, x=700 y=219. Matrix with claims[reference] rows, claims[label] columns, [Labeled pairs] values. Turn on row and column grand totals. Keep all three prediction columns. Use a light intensity scale for volume, not a green scale implying correctness.
- Right bottom, y=458. Table with experiments[method], [Method runs], [Miss rate at 5], [No hit at 10]. Sort descending by Miss rate at 5. Avoid totals across methods.
- Format → Edit interactions. Set both slicers and retrieval visuals to None on the five NLI cards and matrix. Disable matrix-to-card filtering. Leave method and outcome filtering on the bar and inspection table. Avoid report-wide qid filters, which would resize the NLI cohort. The verification classifier was evaluated separately from the seven retrieval methods.

## 6. Reconciliation checklist

With no selections, compare the scorecard to [all seven expected rows](PowerBI-checks.csv). Run the following from the repository root to regenerate that CSV and verify all eight inputs, including keys, document ranks, labels, timing and statistical results.

~~~powershell
.\venv312\Scripts\python.exe src/audit_powerbi.py
~~~

|Check|Expected value|Source|
|---|---|---|
|Overview cards|300 · 7 · 2,100 · 0.6717 · 94.55 ms|test.csv, summary.csv|
|Hybrid quality|Precision 0.1673, recall 0.7612, MRR 0.6487, hit rate 78.00%|summary.csv|
|Hybrid timing|Median 87.31 ms, p95 158.55 ms, 8.25 hit queries/s|latency.csv, test.csv|
|Best observed nDCG and recall|ChunkHybrid 0.6721 and 0.7738|summary.csv|
|Fastest mean|Semantic 30.42 ms|summary.csv|
|Significant comparisons|Hybrid vs Semantic +0.0424, adjusted p 0.0216. Hybrid vs BM25 +0.0357, adjusted p 0.0399|paired.csv|
|ChunkHybrid vs Hybrid|+0.0004, 95% interval −0.0165 to +0.0169, adjusted p 1.0000|paired.csv|
|Hybrid outcomes|221 complete, 13 partial, 23 first hit at 6–10, 43 miss at 10. Miss rate at five 22.00%|errors.csv|
|NLI cards|209 · 55 · 26.32% · 67.46% · 13.88%|claims.csv, sql2.csv|

|Reference / prediction|Contradicted|Insufficient|Supported|Total|
|---|---:|---:|---:|---:|
|Contradicted|28|41|2|71|
|Supported|11|100|27|138|
|Total|39|141|29|209|

The original results/benchmark_summary.csv is preserved. Its three quality baselines reproduce at four decimals. Dashboard latencies come from the later seven-method top-ten run. Agreement counts abstentions as misses. Supported share is the fraction of predictions labeled supported, not answer correctness. Neither quantity is a generated-answer hallucination rate.

## Recruiter walkthrough

Start with the quality versus latency scatter. Show why Hybrid is a practical default. Move to page 2 and compare the tiny ChunkHybrid gain with the interval crossing zero. Close on page 3 by separating the 43 complete top-ten misses from the 23 late hits and explaining the 141 NLI abstentions. Keep raw questions, document titles and claim exports local pending licensing review.
