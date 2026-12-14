WITH ordered AS (
 SELECT *, CUME_DIST() OVER(PARTITION BY method ORDER BY ms) AS fraction FROM latency
), comparison AS (
 SELECT m.method, AVG(ndcg5) quality, AVG(ms) mean_ms,
 MIN(CASE WHEN fraction>=.95 THEN ms END) p95_nearest_ms, 1-AVG(hit5) failure_rate
 FROM metrics m JOIN ordered USING(method,qid) GROUP BY m.method
)
SELECT *, DENSE_RANK() OVER(ORDER BY quality DESC) quality_rank FROM comparison ORDER BY quality_rank;

SELECT q.qid,q.question,COUNT(*) methods_missing FROM queries q JOIN metrics m USING(qid)
WHERE error='miss10' GROUP BY q.qid HAVING COUNT(*)>1 ORDER BY methods_missing DESC;

SELECT reference,label,COUNT(*) pairs,AVG(confidence) mean_confidence FROM claims GROUP BY reference,label;
