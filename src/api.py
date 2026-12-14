import json
import logging
import time
from threading import RLock
from typing import Literal
import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, ConfigDict
from experiment import engine, METHODS, OUT
from study import MODEL, SemanticRetriever
from answers import answer, GEN
from verify import verify, NLI

app = FastAPI(title="RAGTrust",version="1.0")
lock = RLock()
log = logging.getLogger("uvicorn.error")


class Query(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True,extra="forbid")
    query: str = Field(min_length=1,max_length=500)
    top_k: int = Field(default=5,ge=1,le=10)
    method: Literal["BM25","Semantic","Hybrid","Chunk","ChunkHybrid","Rerank","ChunkRerank"]="Hybrid"


class Question(Query):
    mode: Literal["local","extractive"]="extractive"
    threshold: float = Field(default=1,ge=.5,le=1)


class Verification(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True,extra="forbid")
    text: str = Field(min_length=1,max_length=4000)
    threshold: float = Field(default=.7,ge=0,le=1)


class Hit(BaseModel):
    document_id: str
    text: str
    score: float
    chunk_id: str|None=None
    excerpt: str|None=None


class Evidence(BaseModel):
    document_id: str
    excerpt: str
    overlap: float


class Answer(BaseModel):
    answer: str
    evidence: list[Evidence]
    mode: str
    reason: str
    generation_ms: float
    total_ms: float


class Claim(BaseModel):
    claim: str
    document_id: str
    exists: bool
    label: str
    confidence: float
    excerpt: str
    reason: str


@app.exception_handler(RequestValidationError)
async def invalid(request,exc):
    return JSONResponse({"detail":"Invalid input. See /docs."},422)


@app.middleware("http")
async def track(request:Request,call_next):
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        response = JSONResponse({"detail":"Local inference or report unavailable"},503)
    ms = round((time.perf_counter()-start)*1000,2)
    response.headers["X-Latency-Ms"] = str(ms)
    log.info(json.dumps(dict(route=getattr(request.scope.get("route"),"path","unknown"),ms=ms,status=response.status_code)))
    return response


@app.get("/health")
def health()->dict[str,str]:
    return {"status":"ok"}


@app.get("/models")
def models()->dict[str,str]:
    return dict(embedding=SemanticRetriever.MODEL_NAME,reranker=MODEL,nli=NLI,generator=GEN)


@app.get("/experiments")
def experiments()->dict:
    return dict(methods=METHODS,config=json.loads((OUT/"frozen.json").read_text()))


@app.get("/metrics")
def metrics()->list[dict]:
    return pd.read_csv(OUT/"summary.csv").to_dict("records")


@app.post("/search")
def search(q:Query)->list[Hit]:
    with lock:
        return engine(q.method).search(q.query,q.top_k)


@app.post("/rerank")
def rerank(q:Query)->list[Hit]:
    method = "ChunkRerank" if q.method.startswith("Chunk") else "Rerank"
    return search(q.model_copy(update={"method":method}))


@app.post("/answer")
def respond(q:Question)->Answer:
    with lock:
        return answer(q.query,q.mode,q.threshold,q.method,q.top_k)


@app.post("/verify")
def check(q:Verification)->list[Claim]:
    if q.text.count("[")>20:
        raise HTTPException(422,"At most 20 citations")
    with lock:
        return verify(q.text,q.threshold)
