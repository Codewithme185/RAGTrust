PRAGMA foreign_keys=ON;
CREATE TABLE documents(doc_id TEXT PRIMARY KEY,title TEXT);
CREATE TABLE queries(qid TEXT PRIMARY KEY,question TEXT);
CREATE TABLE experiments(method TEXT PRIMARY KEY,config TEXT);
CREATE TABLE categories(error TEXT PRIMARY KEY,meaning TEXT);
CREATE TABLE metrics(method TEXT REFERENCES experiments,qid TEXT REFERENCES queries,
 error TEXT REFERENCES categories,words INTEGER,p5 REAL,r5 REAL,mrr5 REAL,ndcg5 REAL,hit5 INTEGER,
 PRIMARY KEY(method,qid));
CREATE TABLE rankings(method TEXT,qid TEXT,position INTEGER,doc_id TEXT REFERENCES documents,score REAL,
 PRIMARY KEY(method,qid,position),FOREIGN KEY(method,qid) REFERENCES metrics);
CREATE TABLE latency(method TEXT,qid TEXT,ms REAL CHECK(ms>=0),PRIMARY KEY(method,qid),FOREIGN KEY(method,qid) REFERENCES metrics);
CREATE TABLE claims(qid TEXT REFERENCES queries,doc_id TEXT REFERENCES documents,reference TEXT,label TEXT,confidence REAL,PRIMARY KEY(qid,doc_id));
CREATE INDEX query_scores ON metrics(qid,method);
CREATE INDEX ranks_doc ON rankings(doc_id);
CREATE INDEX latency_order ON latency(method,ms);
CREATE INDEX failure ON metrics(error);
