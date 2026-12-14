import sys
import unittest
sys.path.insert(0,"src")
from chunks import parents, windows


class ChunkTests(unittest.TestCase):
    def test_boundaries(self):
        self.assertEqual(list(windows("abcdefg",4,1)),["abcd","defg"])
        with self.assertRaises(ValueError):
            list(windows("x",2,2))

    def test_max(self):
        rows = [dict(document_id=d,score=s) for d,s in zip(["a:1","a:2","b:0"],[3,2,1])]
        self.assertEqual([(h["document_id"],h["score"]) for h in parents(rows,2)],[("a",3),("b",1)])
