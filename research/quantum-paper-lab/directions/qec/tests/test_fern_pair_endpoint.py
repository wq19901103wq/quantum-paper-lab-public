import json
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import fern_pair_endpoint as ep


class EndpointTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ep.HERE/'endpoint.json').read_text())

    def test_all_new_roots_by_binomial_sum(self):
        # Evaluate all weights separately in log space, including lengths above 1024.
        rows = self.data['changed']
        self.assertEqual([r['x'] for r in rows], [i/10000 for i in range(1,50)])
        for row in rows:
            x, z, m = row['x'], row['union'], row['single_m']
            self.assertIn(m, range(220,1501))
            self.assertGreater(z, row['strict'])
            odds = math.log((1-z)/z)
            def term(k):
                lp = math.log(math.comb(m,k))+k*math.log(z)+(m-k)*math.log1p(-z)
                a = (2*k-m)*odds
                return math.exp(lp)*(max(a,0)+math.log1p(math.exp(-abs(a))))/math.log(2)
            h = math.fsum(term(k) for k in range(m+1))
            p = (1-(1-2*x)**m)/2
            self.assertAlmostEqual(h+ep.hashing.h(p), 1., delta=1e-10)

    def test_switch_and_first_point(self):
        for x, length in [(.0001,1500), (.0049,222), (.005,None), (.1077,None)]:
            strict = ep.optimum(x)[0]
            z, m = ep.fallback(x,strict)
            self.assertEqual(m,length)
            if length is None:
                self.assertEqual(z,strict)
            if x==.0001:
                self.assertAlmostEqual(z,.485654363112,places=11)
                self.assertAlmostEqual(strict,.483787975814,places=11)

    def test_rounding_does_not_identify_length(self):
        for version,name,first in [('v3','vertices.json',1434),('v2','vertices-v2.json',1399)]:
            data = json.loads((ep.HERE/name).read_text())
            self.assertEqual(ep.possible_lengths(version,data), list(range(first,1501)))

    def test_unchanged_primary_and_smoothing(self):
        self.assertTrue(self.data['post_hoc'])
        self.assertFalse(self.data['paper_reproduced'])
        raw = json.loads((ep.HERE/'metrics.json').read_text())
        base = {(r['panel'],r['inner'],r['index']): r for r in raw['comparisons']}
        self.assertEqual(sum(r['within'] for r in base.values()),235)
        groups = self.data['groups']
        self.assertEqual(len(groups),8)
        for g in groups:
            self.assertEqual(g['count'],g['union']['within'])
            if g['panel']=='inds':
                self.assertEqual(g['union'],g['strict'])
            if g['version']=='v3':
                for r in g['offsets_eps']:
                    orig = base[g['panel'],g['inner'],r['index']]
                    for a,b in zip(r['strict'],[orig['smooth_dx_eps'],orig['smooth_dz_eps']]):
                        self.assertAlmostEqual(a,b,delta=1e-8)
