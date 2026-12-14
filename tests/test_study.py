import sys
import unittest
from unittest.mock import Mock
sys.path.insert(0, "src")
from study import Reranker, cases, measure


class StudyTests(unittest.TestCase):
    def test_rank(self):
        base, model = Mock(), Mock()
        base.search.return_value = [dict(document_id=d,text=d) for d in "ab"]
        model.predict.return_value = [0.1,0.8]
        engine = Reranker(base,10,model)
        self.assertEqual(engine.search("test",1)[0]["document_id"],"b")
        self.assertEqual(measure("test",engine,("1","test",{"a":1}))["mrr5"],0.5)
        with self.assertRaises(ValueError):
            engine.search("test",11)

    def test_validation(self):
        self.assertEqual(len(set(q for q,_,_ in cases("train"))),32)
