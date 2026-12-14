import json
import time
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="RAGTrust | SciFact", layout="wide")
out = Path("reports")
summary = pd.read_csv(out/"summary.csv").set_index("method")
st.sidebar.title("RAGTrust")
page = st.sidebar.radio("Research workspace",["Overview","Search","Answers","Benchmarks","Errors"])
st.sidebar.caption("SciFact  /  local CPU study")
st.title(page)
if page == "Overview":
    st.subheader("How much does ranking change the evidence we find?")
    st.write("BM25 + MiniLM / FAISS → reciprocal rank fusion → optional reranking → cited excerpts → NLI checks")
    for col,name,value in zip(st.columns(4),["Documents","Queries","Test queries","Test judgments"],[5183,1109,300,339]):
        col.metric(name,f"{value:,}")
    st.dataframe(summary[["p5","r5","mrr5","ndcg5","ms"]].round(4))
    st.info("Hybrid improved nDCG@5 over both individual retrievers after Holm correction. ChunkHybrid’s small lead over Hybrid was inconclusive.")
    st.caption("Retrieval relevance does not establish answer correctness.")
    st.subheader("Original benchmark")
    st.dataframe(pd.read_csv("results/benchmark_summary.csv"))
elif page in ("Search","Answers"):
    q = st.text_input("Question","What is cerebral white matter development?")
    method = st.selectbox("Retrieval",sorted(summary.index),index=sorted(summary.index).index("Hybrid"))
    k = st.slider("Documents",1,10,5)
    if page=="Answers":
        mode = st.radio("Generation",["extractive","local"],horizontal=True)
        threshold = st.slider("NLI threshold",0.,1.,.7)
        st.warning("Sentence overlap can miss context. NLI is an estimate. Inspect the source before drawing conclusions.")
    if st.button("Run",disabled=not q.strip()):
        from experiment import engine
        if page=="Search":
            obj = engine(method)
            start = time.perf_counter()
            hits = obj.search(q,k)
            st.metric("Search time",f"{(time.perf_counter()-start)*1000:.1f} ms")
            for i,h in enumerate(hits,1):
                st.subheader(f"{i} · {h['document_id']}   /   {h['score']:.5f}")
                st.text(h.get("excerpt",h["text"][:400]))
                with st.expander("Source"):
                    st.text(h["text"])
        else:
            from answers import answer, abstracts
            from verify import verify
            result = answer(q,mode,method=method,top_k=k)
            st.caption(f"{result['mode']} · {result['generation_ms']:.1f} ms generation")
            st.text(result["answer"])
            if result["reason"]:
                st.info(result["reason"])
            if result["evidence"]:
                st.dataframe(verify(result["answer"],threshold))
                for h in result["evidence"]:
                    with st.expander(h["document_id"]):
                        st.text(abstracts()[h["document_id"]])
elif page=="Benchmarks":
    st.image(str(out/"quality.png"))
    st.bar_chart(summary[["p5","r5","mrr5","ndcg5"]],stack=False)
    st.image(str(out/"effects.png"))
    for name in ["summary","paired","indexes","length","pool_validation","chunk_validation"]:
        st.subheader(name.replace("_"," ").title())
        path = out/f"{name}.csv"
        st.dataframe(pd.read_csv(path))
        st.download_button("Export "+name,path.read_bytes(),path.name)
else:
    rows = pd.read_csv(out/"test.csv",dtype={"qid":str,"missing":str})
    method = st.selectbox("Method",summary.index)
    categories = st.multiselect("Failure types",sorted(rows.error.unique()),default=["miss10","rank6_10","partial5"])
    filtered = rows[(rows.method==method)&rows.error.isin(categories)]
    st.dataframe(filtered[["qid","error","missing","ids","ndcg5","ms"]])
    st.download_button("Export selection",filtered.to_csv(index=False),"errors.csv")
    if len(filtered):
        qid = st.selectbox("Compare query",filtered.qid)
        with open("data/raw/scifact/queries.jsonl",encoding="utf8") as f:
            st.text(next(x["text"] for x in map(json.loads,f) if x["_id"]==qid))
        st.dataframe(rows[rows.qid==qid])
