# RAGTrust calculation reference

Generated from the Power BI project. In Desktop create one measure at a time under the named table. The M queries require a Text parameter named ReportsFolder pointing at reports without a trailing slash.

## Power Query

### categories

~~~powerquery

let
    Source = Csv.Document(File.Contents(ReportsFolder & "/powerbi/categories.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"error", type text}, {"meaning", type text}}, "en-US")
in
    Typed

~~~

### claims

~~~powerquery

let
    Source = Csv.Document(File.Contents(ReportsFolder & "/powerbi/claims.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"qid", type text}, {"doc_id", type text}, {"reference", type text}, {"label", type text}, {"confidence", type number}}, "en-US")
in
    Typed

~~~

### documents

~~~powerquery

let
    Source = Csv.Document(File.Contents(ReportsFolder & "/powerbi/documents.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"doc_id", type text}, {"title", type text}}, "en-US")
in
    Typed

~~~

### experiments

~~~powerquery

let
    Source = Csv.Document(File.Contents(ReportsFolder & "/powerbi/experiments.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"method", type text}, {"config", type text}}, "en-US")
in
    Typed

~~~

### latency

~~~powerquery

let
    Source = Csv.Document(File.Contents(ReportsFolder & "/powerbi/latency.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"method", type text}, {"qid", type text}, {"ms", type number}}, "en-US")
in
    Typed

~~~

### metrics

~~~powerquery

let
    Source = Csv.Document(File.Contents(ReportsFolder & "/powerbi/metrics.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"method", type text}, {"qid", type text}, {"error", type text}, {"words", Int64.Type}, {"p5", type number}, {"r5", type number}, {"mrr5", type number}, {"ndcg5", type number}, {"hit5", Int64.Type}}, "en-US")
in
    Typed

~~~

### queries

~~~powerquery

let
    Source = Csv.Document(File.Contents(ReportsFolder & "/powerbi/queries.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"qid", type text}, {"question", type text}}, "en-US"),
    Evaluated = Table.NestedJoin(Typed, {"qid"}, Table.Distinct(Table.SelectColumns(metrics, {"qid"})), {"qid"}, "Matches", JoinKind.LeftOuter),
    Flagged = Table.AddColumn(Evaluated, "sample", each if Table.IsEmpty([Matches]) then "Other" else "Test", type text),
    Final = Table.RemoveColumns(Flagged, {"Matches"})
in
    Final

~~~

### rankings

~~~powerquery

let
    Source = Csv.Document(File.Contents(ReportsFolder & "/powerbi/rankings.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"method", type text}, {"qid", type text}, {"position", Int64.Type}, {"doc_id", type text}, {"score", type number}}, "en-US")
in
    Typed

~~~

### paired

~~~powerquery

let
    Source = Csv.Document(File.Contents(ReportsFolder & "/paired.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"method", type text}, {"reference", type text}, {"delta", type number}, {"low", type number}, {"high", type number}, {"p", type number}, {"wins", Int64.Type}, {"ties", Int64.Type}, {"losses", Int64.Type}, {"holm", type number}}, "en-US")
in
    Typed

~~~

## DAX

Formats are listed beside each measure. Set display units to None.

### metrics · Test queries · #,0

~~~dax

Test queries = DISTINCTCOUNT('metrics'[qid])

~~~

### metrics · Methods · #,0

~~~dax

Methods = DISTINCTCOUNT('metrics'[method])

~~~

### metrics · Runs · #,0

~~~dax

Runs = COUNTROWS('metrics')

~~~

### metrics · Precision at 5 · 0.0000

~~~dax

Precision at 5 = AVERAGE('metrics'[p5])

~~~

### metrics · Recall at 5 · 0.0000

~~~dax

Recall at 5 = AVERAGE('metrics'[r5])

~~~

### metrics · MRR at 5 · 0.0000

~~~dax

MRR at 5 = AVERAGE('metrics'[mrr5])

~~~

### metrics · nDCG at 5 · 0.0000

~~~dax

nDCG at 5 = AVERAGE('metrics'[ndcg5])

~~~

### metrics · Hit rate at 5 · 0.00%

~~~dax

Hit rate at 5 = AVERAGE('metrics'[hit5])

~~~

### metrics · Method runs · #,0

~~~dax

Method runs = CALCULATE([Runs], REMOVEFILTERS('categories'))

~~~

### metrics · Miss rate at 5 · 0.00%

~~~dax

Miss rate at 5 = IF([Method runs] > 0, 1 - CALCULATE([Hit rate at 5], REMOVEFILTERS('categories')))

~~~

### metrics · No hit at 10 · #,0

~~~dax

No hit at 10 = CALCULATE([Runs], REMOVEFILTERS('categories'), KEEPFILTERS('metrics'[error] = "miss10"))

~~~

### latency · Mean ms · #,0.00

~~~dax

Mean ms = AVERAGE('latency'[ms])

~~~

### latency · Median ms · #,0.00

~~~dax

Median ms = MEDIAN('latency'[ms])

~~~

### latency · P95 ms · #,0.00

~~~dax

P95 ms = PERCENTILEX.INC('latency', 'latency'[ms], 0.95)

~~~

### metrics · Hits per second · 0.00

~~~dax

Hits per second = DIVIDE(1000 * SUM('metrics'[hit5]), CALCULATE(SUM('latency'[ms]), TREATAS(SUMMARIZE('metrics', 'metrics'[method], 'metrics'[qid]), 'latency'[method], 'latency'[qid])))

~~~

### metrics · Hybrid nDCG · 0.0000

~~~dax

Hybrid nDCG = CALCULATE([nDCG at 5], REMOVEFILTERS('experiments'), 'experiments'[method] = "Hybrid")

~~~

### metrics · Hybrid mean ms · 0.00

~~~dax

Hybrid mean ms = CALCULATE([Mean ms], REMOVEFILTERS('experiments'), 'experiments'[method] = "Hybrid")

~~~

### claims · Labeled pairs · #,0

~~~dax

Labeled pairs = COUNTROWS('claims')

~~~

### claims · Matched pairs · #,0

~~~dax

Matched pairs = COUNTROWS(FILTER('claims', 'claims'[label] = 'claims'[reference]))

~~~

### claims · Agreement · 0.00%

~~~dax

Agreement = DIVIDE([Matched pairs], [Labeled pairs])

~~~

### claims · Insufficient share · 0.00%

~~~dax

Insufficient share = DIVIDE(CALCULATE([Labeled pairs], KEEPFILTERS('claims'[label] = "insufficient")), [Labeled pairs])

~~~

### claims · Supported share · 0.00%

~~~dax

Supported share = DIVIDE(CALCULATE([Labeled pairs], KEEPFILTERS('claims'[label] = "supported")), [Labeled pairs])

~~~

### paired · Difference · 0.0000

~~~dax

Difference = SELECTEDVALUE('paired'[delta])

~~~

### paired · CI low · 0.0000

~~~dax

CI low = SELECTEDVALUE('paired'[low])

~~~

### paired · CI high · 0.0000

~~~dax

CI high = SELECTEDVALUE('paired'[high])

~~~

### paired · Holm p · 0.0000

~~~dax

Holm p = SELECTEDVALUE('paired'[holm])

~~~

### paired · Decision · Text

~~~dax

Decision = IF(NOT ISBLANK([Holm p]), IF([Holm p] < 0.05, "Significant", "Inconclusive"))

~~~
