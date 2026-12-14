import unittest
import sys
sys.path.insert(0,"src")
import pandas as pd
from analyze import paired, CONTRASTS


class StatsTests(unittest.TestCase):
    def test_equal(self):
        frame = pd.DataFrame({m:[0,1,0] for pair in CONTRASTS for m in pair})
        result = paired(frame)
        self.assertTrue((result.holm==1).all())
        self.assertTrue((result.delta==0).all())
