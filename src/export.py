"""Build a local analytics mart, Power BI tables and an Excel report."""
import json
import sqlite3
from pathlib import Path
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import PatternFill, Font
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import ColorScaleRule

OUT = Path("reports")
BI = OUT/"powerbi"
DATA = Path("data/raw/scifact")
ERRORS = dict(miss10="No judged relevant hit at 10",rank6_10="First hit in positions 6 to 10",
              partial5="Some relevant documents missing at 5",complete5="All judged relevant documents found at 5")
FIELDS = dict(method="Retrieval pipeline",qid="SciFact query ID",doc_id="Parent document ID",position="One-based rank",
    score="Within-method retrieval score",words="Whitespace word count",error="Retrieval outcome code",meaning="Outcome definition",
    ms="Wall-clock query milliseconds",p5="Relevant hits divided by 5",r5="Fraction of judged relevant documents found at 5",
    mrr5="Reciprocal first hit rank through 5, else zero",ndcg5="Normalized discounted gain at 5",hit5="Any relevant result at 5",
    label="NLI estimate",reference="Explicit claim label",confidence="Maximum NLI probability",question="SciFact text",
    title="Source title",config="Study-wide frozen settings")


def db_build(f):
    BI.mkdir(exist_ok=True)
    tmp = OUT/"build.sqlite"
    if tmp.exists():
        raise FileExistsError("Previous staging DB exists, inspect before retry")
    con = sqlite3.connect(tmp)
    con.executescript(Path("sql/schema.sql").read_text(encoding="utf-8-sig"))
    def insert(table,rows):
        rows = list(rows)
        con.executemany(f"INSERT INTO {table} VALUES ({','.join('?' for _ in rows[0])})",rows)
    for table,file,col in [("documents","corpus","title"),("queries","queries","text")]:
        items = map(json.loads,(DATA/f"{file}.jsonl").read_text(encoding="utf8").splitlines())
        insert(table,((x["_id"],x[col]) for x in items))
    insert("experiments",((m,(OUT/"frozen.json").read_text()) for m in f.method.unique()))
    insert("categories",ERRORS.items())
    insert("metrics",f["method qid error words p5 r5 mrr5 ndcg5 hit5".split()].itertuples(index=False,name=None))
    insert("latency",f[["method","qid","ms"]].itertuples(index=False,name=None))
    insert("rankings",((r.method,r.qid,i,d,float(s)) for r in f.itertuples()
                       for i,(d,s) in enumerate(zip(r.ids.split("|"),r.scores.split("|"),strict=True),1)))
    c = pd.read_csv(OUT/"claims.csv",dtype={"qid":str,"document_id":str})
    insert("claims",c[["qid","document_id","reference","label","confidence"]].itertuples(index=False,name=None))
    con.commit()
    assert con.execute("PRAGMA integrity_check").fetchone()==("ok",)
    assert not con.execute("PRAGMA foreign_key_check").fetchall()
    fields = []
    for (name,) in con.execute("SELECT name FROM sqlite_master WHERE type='table'"):
        df = pd.read_sql_query(f"SELECT * FROM {name}",con)
        df.to_csv(BI/f"{name}.csv",index=False,encoding="utf-8-sig")
        fields.extend((name,col,FIELDS[col]) for col in df.columns)
        print(name,len(df))
    for i,query in enumerate(Path("sql/analysis.sql").read_text(encoding="utf-8-sig").strip(";\n ").split(";")):
        pd.read_sql_query(query,con).to_csv(OUT/f"sql{i}.csv",index=False)
    con.close()
    tmp.replace(OUT/"ragtrust.sqlite")
    return pd.DataFrame(fields,columns=["Table","Field","Definition"])


def workbook(f,dictionary):
    path = OUT/"RAGTrust.xlsx"
    comparison = pd.read_csv(OUT/"summary.csv")[["method","ndcg5","r5","p5","mrr5","ms","median_ms","p95_ms"]]
    with pd.ExcelWriter(path,engine="openpyxl") as writer:
        tables = {"Executive summary":pd.DataFrame({"KPI":["Highest observed nDCG@5","Best observed method","Query-method pairs","Mean latency (ms)"],
          "Value":["=MAX(Comparison!B2:B8)","=Comparison!A2","=COUNTA(Queries!A2:A2101)","=AVERAGE(Comparison!F2:F8)"]}),
          "Comparison":comparison,"Queries":f.drop(columns=["ids","scores"]),"Statistics":pd.read_csv(OUT/"paired.csv"),
          "Failures":pd.read_csv(OUT/"errors.csv"),"Operations":pd.read_csv(OUT/"indexes.csv"),
          "Verification":pd.read_csv(OUT/"sql2.csv"),"Dictionary":dictionary}
        for name,df in tables.items():
            df.to_excel(writer,index=False,sheet_name=name)
            ws = writer.sheets[name]
            ws.freeze_panes="B2"
            ws.auto_filter.ref=ws.dimensions
            ws.sheet_view.showGridLines=False
            for cell in ws[1]:
                cell.fill=PatternFill("solid",fgColor="103553")
                cell.font=Font(color="FFFFFF",bold=True)
                ws.column_dimensions[cell.column_letter].width=48 if name in ["Dictionary","Executive summary"] else 20
            for row in ws.iter_rows(min_row=2):
                for cell in row:
                    if isinstance(cell.value,float):
                        cell.number_format="0.0000"
            ws.row_dimensions[1].height=24
        sheet=writer.sheets["Comparison"]
        sheet.conditional_formatting.add("B2:B8",ColorScaleRule(start_type="min",start_color="FFE8D6",end_type="max",end_color="56C4B5"))
        for col,title,anchor in [(2,"Test nDCG@5","A8"),(6,"Mean query latency (ms)","A25")]:
            chart=BarChart()
            chart.type="bar"
            chart.title=title
            chart.legend=None
            chart.add_data(Reference(sheet,min_col=col,min_row=1,max_row=8),titles_from_data=True)
            chart.set_categories(Reference(sheet,min_col=1,min_row=2,max_row=8))
            writer.sheets["Executive summary"].add_chart(chart,anchor)
    wb=load_workbook(path)
    assert len(wb.sheetnames)==8 and wb["Queries"].max_row==2101 and len(wb.active._charts)==2
    assert wb.active["B2"].data_type=="f"
    print("Workbook verified")


if __name__=="__main__":
    frame=pd.read_csv(OUT/"test.csv",dtype={"qid":str,"missing":str})
    dictionary=db_build(frame)
    dictionary.to_csv(OUT/"dictionary.csv",index=False)
    workbook(frame,dictionary)
