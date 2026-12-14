"""Citation checks with an independent NLI estimate."""
import json
import re
from functools import lru_cache
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer
from answers import abstracts, sentences, terms
from study import ROOT, OUT, cases, REVISIONS
import pandas as pd

NLI = "cross-encoder/nli-MiniLM2-L6-H768"


@lru_cache
def classifier():
    return AutoTokenizer.from_pretrained(NLI,revision=REVISIONS[NLI]), AutoModelForSequenceClassification.from_pretrained(NLI,revision=REVISIONS[NLI]).eval()


@torch.inference_mode()
def judge(claim, doc, threshold=.7):
    if not doc or not claim:
        return dict(label="insufficient",excerpt="",confidence=0.,reason="Empty claim or evidence")
    options = sentences(doc)
    if not options:
        return dict(label="insufficient",excerpt="",confidence=0.,reason="No sentences")
    words = terms(claim)
    i = max(range(len(options)),key=lambda j:len(terms(options[j]) & words))
    quote = options[i]
    tok,model = classifier()
    batch = tok(quote,claim,return_tensors="pt",truncation=True,max_length=384)
    probs = model(**batch).logits[0].softmax(-1)
    idx = int(probs.argmax())
    raw = model.config.id2label[idx].lower()
    conf = float(probs[idx])
    label = {"entailment":"supported","contradiction":"contradicted"}.get(raw,"insufficient")
    if conf < threshold:
        label = "insufficient"
    return dict(label=label,confidence=conf,excerpt=quote,reason=f"NLI {raw}, threshold {threshold:g}")


def verify(text,threshold=.7):
    rows = []
    normalized = re.sub(r"([.!?])\s+(\[\d+\])",r" \2\1",text)
    for line in sentences(normalized):
        ids = re.findall(r"\[(\d+)\]",line)
        claim = re.sub(r"\[\d+\]","",line).strip()
        for doc_id in ids or [""]:
            exists = doc_id in abstracts()
            result = judge(claim,abstracts()[doc_id],threshold) if exists else dict(
                label="insufficient",excerpt="",confidence=0.,reason="Unknown document" if doc_id else "Missing citation")
            rows.append(dict(claim=claim,document_id=doc_id,exists=exists,**result))
    return rows


def evaluate():
    test_ids = {q for q,_,_ in cases("test")}
    rows = []
    for x in map(json.loads,(ROOT/"queries.jsonl").read_text(encoding="utf8").splitlines()):
        if x["_id"] not in test_ids:
            continue
        for d, rationales in x["metadata"].items():
            labels = {r["label"] for r in rationales}
            if len(labels)!=1 or d not in abstracts():
                continue
            ref = {"SUPPORT":"supported","CONTRADICT":"contradicted"}[labels.pop()]
            pred = judge(x["text"],abstracts()[d])
            rows.append(dict(qid=x["_id"],document_id=d,reference=ref,**pred))
    frame = pd.DataFrame(rows)
    frame.to_csv(OUT/"claims.csv",index=False)
    print(pd.crosstab(frame.reference,frame.label))
    print(len(rows), (frame.reference==frame.label).mean())
    example = json.loads((OUT/"answers.json").read_text())[0]["answer"]
    (OUT/"verified.json").write_text(json.dumps(verify(example),indent=2))


if __name__=="__main__":
    evaluate()
