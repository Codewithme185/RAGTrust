import sys
import unittest
sys.path.insert(0,"src")
from verify import verify
from unittest.mock import patch


class CitationTests(unittest.TestCase):
    def test_missing(self):
        self.assertEqual([x["reason"] for x in verify("Absent. Wrong [123456789123].")],["Missing citation","Unknown document"])

    def test_binding(self):
        with patch("verify.judge",return_value=dict(label="supported")):
            rows = verify("Some evidence. [4983]\nSomething else.")
            self.assertEqual([r["exists"] for r in rows],[True,False])
