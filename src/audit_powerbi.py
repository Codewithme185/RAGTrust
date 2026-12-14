"""Reconcile dashboard inputs against independent saved study outputs."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

root = Path(__file__).resolve().parents[1]
out = root / "reports"
tables = {p.stem: pd.read_csv(p, dtype={"qid":str, "doc_id":str}, keep_default_na=False)
          for p in (out/"powerbi").glob("*.csv")}
keys = dict(categories="error",claims="qid doc_id",documents="doc_id",experiments="method",
            latency="method qid",metrics="method qid",queries="qid",rankings="method qid position")
assert set(tables)==set(keys)
for name, df in tables.items():
    key=keys[name].split()
    assert not df.duplicated(key).any() and not df[key].isin([""]).any().any()
    for field, dim in [("qid","queries"),("doc_id","documents"),("method","experiments"),("error","categories")]:
        if field in df:
            assert set(df[field]) <= set(tables[dim][field])
    print(name,len(df),list(df.columns))
assert all(json.loads(x)==json.loads((out/"frozen.json").read_text()) for x in tables["experiments"].config)
m=tables["metrics"].merge(tables["latency"],on=["method","qid"],validate="one_to_one")
assert len(m)==len(tables["metrics"])==len(tables["latency"])==2100
test=pd.read_csv(out/"test.csv",dtype={"qid":str})
def compare(a,b,idx):
    pd.testing.assert_frame_equal(a.set_index(idx).sort_index(),b[a.columns].set_index(idx).sort_index(),
                                  check_dtype=False,atol=1e-11,rtol=1e-11)
compare(m,test,["method","qid"])
r=tables["rankings"].sort_values(["method","qid","position"])
assert len(r)==21000 and not r.duplicated(["method","qid","doc_id"]).any()
assert np.array_equal(r.position,np.tile(np.arange(1,11),2100))
t=test.sort_values(["method","qid"])
assert r.doc_id.tolist()==t.ids.str.split("|").explode().tolist()
np.testing.assert_allclose(r.score,t.scores.str.split("|").explode().astype(float))
g=m.groupby("method")
summary=g[["p5","r5","mrr5","ndcg5","hit5","ms"]].mean()
summary["median_ms"]=g.ms.median()
summary["p95_ms"]=g.ms.quantile(.95)
compare(summary.reset_index(),pd.read_csv(out/"summary.csv"),["method"])
errors=pd.crosstab(m.method,m.error)
compare(errors.rename_axis(columns=None).reset_index(),pd.read_csv(out/"errors.csv"),["method"])
assert ((errors.miss10+errors.rank6_10)==g.size()-g.hit5.sum()).all()
assert g.qid.nunique().eq(300).all() and len(summary)==7
summary["queries"]=g.qid.nunique()
summary["no_hit_5"]=1-summary.hit5
summary["miss10"]=errors.miss10
summary["hits_per_s"]=1000*g.hit5.sum()/g.ms.sum()
print(summary.round(5).to_string())
summary.to_csv(root/"docs/PowerBI-checks.csv")
c=tables["claims"]
compare(c,pd.read_csv(out/"claims.csv",dtype={"qid":str,"document_id":str}).rename(columns={"document_id":"doc_id"}),["qid","doc_id"])
counts=c.groupby(["reference","label"]).agg(pairs=("qid","size"),mean_confidence=("confidence","mean")).reset_index()
compare(counts,pd.read_csv(out/"sql2.csv"),["reference","label"])
print("Claims",len(c),"matched",sum(c.reference==c.label),c.label.value_counts().to_dict())
from analyze import paired
repeated=paired(m.pivot(index="qid",columns="method",values="ndcg5"))
compare(repeated,pd.read_csv(out/"paired.csv"),["method","reference"])
print("All eight contrasts and published measures reconciled.")
