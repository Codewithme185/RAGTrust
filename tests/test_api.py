import unittest
import sys
sys.path.insert(0,"src")
from fastapi.testclient import TestClient
from api import app


class ApiTests(unittest.TestCase):
    def test_endpoints(self):
        with TestClient(app) as c:
            for path in ("health","models","experiments","metrics","docs","openapi.json"):
                self.assertEqual(c.get("/"+path).status_code,200)
            self.assertEqual(c.post("/search",json={"query":" "}).status_code,422)
            self.assertEqual(c.post("/search",json={"query":"a","top_k":11}).status_code,422)
            for path in ("search","rerank","answer"):
                r = c.post("/"+path,json={"query":"What is cerebral white matter development?"})
                self.assertEqual(r.status_code,200,r.text[:200])
                self.assertIn("x-latency-ms",r.headers)
                self.assertTrue(r.json())
            self.assertTrue(r.json()["evidence"])
            v = c.post("/verify",json={"text":r.json()["answer"]})
            self.assertTrue(v.json()[0]["exists"])
