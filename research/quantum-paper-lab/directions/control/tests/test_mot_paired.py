"""Check fixed-seed equality and paired reward differences independently of the LUT files."""
import json
from pathlib import Path
import unittest

import numpy as np
from scipy.stats import ttest_rel


class PairedTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1]/'results'
        folder = root/'mot-paired-20261221'
        self.data = np.genfromtxt(folder/'paired.csv', delimiter=',', names=True)
        self.result = json.loads((folder/'metrics.json').read_text())
        with np.load(root/'mot-fig4b-20261211/trajectories.npz') as archive:
            self.x = archive['traces']

    def test_source(self):
        np.testing.assert_array_equal(self.data['seed'], np.arange(200))
        for i, field in enumerate(('no_shift','shift')):
            np.testing.assert_array_equal(self.x[i,:,-1,7], self.data[field])
        self.assertEqual(self.result['max_replay_error'], 0.)
        np.testing.assert_array_equal(self.x[0,:,:15,1], self.x[1,:,:15,1])

    def test_paired_contrasts(self):
        for label, u, v in (('feedback','shift','blind'), ('delay_shift','late_shift','shift'),
                            ('delay_no_shift','late_no_shift','no_shift'), ('shift_cost','shift','no_shift')):
            a, b = self.data[u], self.data[v]
            ref = self.result['effects'][label]
            self.assertAlmostEqual(a.mean()-b.mean(), ref['delta'])
            np.testing.assert_allclose(ttest_rel(a, b).confidence_interval(), ref['ci95'])
            self.assertEqual(int(sum(a>b)), ref['higher'])
