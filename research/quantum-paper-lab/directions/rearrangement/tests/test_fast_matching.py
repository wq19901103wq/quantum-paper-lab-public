import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import fast_matching as fm


class AssignmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.solve = staticmethod(fm.build(cls.temp.name))

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_against_all_edges(self):
        rng = np.random.default_rng(16)
        for n,m in ((3,5),(7,9),(11,15)):
            for _ in range(12):
                mask = rng.random((m,m)) < .83
                cols, cost, radius, u, v = fm.assignment(self.solve,n,mask,1)
                js = np.flatnonzero(mask)
                dense = ((fm.grid(n,63)[:,None]-fm.grid(m,50)[js])**2).sum(axis=2)
                self.assertEqual(cost.sum(),dense[linear_sum_assignment(dense)].sum())
                self.assertTrue(np.all(u[:,None]+v[js]<=dense))
                self.assertGreater(radius,1)
                self.assertTrue(np.all(mask.ravel()[cols]))

    def test_tied_columns_and_insufficient_supply(self):
        mask = np.eye(3,dtype=bool)
        mask[1,1] = False
        self.assertEqual(fm.assignment(self.solve,1,mask)[0].item(),0)
        with self.assertRaises(ValueError):
            fm.assignment(self.solve,3,mask)

    def test_full_scale(self):
        first = fm.run(self.solve,0)
        self.assertEqual(first['primal'], first['dual'])
        self.assertEqual(first['primal'],7127300)
        self.assertEqual(first,fm.run(self.solve,0))

    def test_means_and_reference(self):
        x = fm.summarize([dict(mean=.5112,maximum=1.82)]*2)
        self.assertEqual(x['maximum']['caption_delta'],0.)
        self.assertFalse(x['maximum']['half_last_digit_pass'])
        self.assertTrue(x['mean']['half_last_digit_pass'])
