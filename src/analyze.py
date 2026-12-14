"""Paired query analysis of the locked seven-arm benchmark."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path("reports")
CONTRASTS = [("Semantic","BM25"),("Hybrid","BM25"),("Hybrid","Semantic"),
             ("Rerank","Hybrid"),("Chunk","Semantic"),("ChunkHybrid","Hybrid"),
             ("ChunkRerank","ChunkHybrid"),("ChunkRerank","Rerank")]


def paired(matrix):
    rng = np.random.default_rng(42)
    rows = []
    for a,b in CONTRASTS:
        d = (matrix[a]-matrix[b]).to_numpy()
        draws = rng.choice(d,(10000,len(d))).mean(1)
        lo,hi = np.quantile(draws,[.025,.975])
        null = (rng.choice([-1,1],(20000,len(d)))*d).mean(1)
        p = (1+(np.abs(null)>=abs(d.mean())-1e-14).sum())/20001
        rows.append(dict(method=a,reference=b,delta=d.mean(),low=lo,high=hi,p=p,
                         wins=(d>0).sum(),ties=(d==0).sum(),losses=(d<0).sum()))
    stats = pd.DataFrame(rows).sort_values("p")
    stats["holm"] = np.minimum(1,(stats.p*np.arange(len(rows),0,-1)).cummax())
    return stats


def main():
    f = pd.read_csv(OUT/"test.csv",dtype={"qid":str})
    matrix = f.pivot(index="qid",columns="method",values="ndcg5")
    assert matrix.shape==(300,7) and not matrix.isna().any().any()
    groups = f.groupby("method")
    summary = groups.mean(numeric_only=True).drop(columns="words")
    summary["median_ms"] = groups.ms.median()
    summary["p95_ms"] = groups.ms.quantile(.95)
    summary = summary.sort_values("ndcg5",ascending=False)
    stats = paired(matrix)
    summary.to_csv(OUT/"summary.csv")
    stats.to_csv(OUT/"paired.csv",index=False)
    pd.crosstab(f.method,f.error).to_csv(OUT/"errors.csv")
    bins = pd.cut(f.words,[0,10,20,np.inf],labels=["1-10","11-20","21+"])
    f.groupby(["method",bins],observed=True).agg(n=("qid","size"),ndcg5=("ndcg5","mean"),
        recall5=("r5","mean"),mean_ms=("ms","mean")).to_csv(OUT/"length.csv")
    chunks = pd.read_csv(OUT/"chunks.csv")
    indexes = pd.DataFrame([dict(name="Document (Phase 1)",build_s=406.43,init_s=1.03,
        bytes=Path("results/semantic_index.faiss").stat().st_size,vectors=5183)])
    pd.concat([indexes,chunks]).to_csv(OUT/"indexes.csv",index=False)
    print(summary[["p5","r5","mrr5","ndcg5","ms","median_ms","p95_ms"]].to_string())
    print(stats.to_string(index=False))
    fig,axes = plt.subplots(1,2,figsize=(13,5),layout="constrained")
    axes[0].barh(summary.index,summary.ndcg5,color="#137c83")
    axes[0].invert_yaxis()
    axes[0].set(xlabel="Mean nDCG@5",xlim=(0,1),title="SciFact   /   300 test queries")
    for name,row in summary.iterrows():
        axes[1].scatter(row.ms,row.ndcg5,color="#124775",s=55)
        axes[1].annotate(name,(row.ms,row.ndcg5),xytext=(5,4),textcoords="offset points",fontsize=8)
    axes[1].set(xscale="log",xlabel="Mean query latency (ms, log scale)",ylabel="nDCG@5",title="Quality and CPU time")
    axes[1].margins(x=.22,y=.18)
    fig.savefig(OUT/"quality.png",dpi=240)
    fig,ax = plt.subplots(figsize=(9,5),layout="constrained")
    ax.errorbar(stats.delta,stats.method+" vs "+stats.reference,
                xerr=[stats.delta-stats.low,stats.high-stats.delta],fmt="o",capsize=4,color="#137c83")
    ax.axvline(0,ls="--",color="gray")
    ax.set(xlabel="Paired change in mean nDCG@5",title="95% bootstrap intervals   /   10,000 resamples")
    fig.savefig(OUT/"effects.png",dpi=240)


if __name__=="__main__":
    main()
