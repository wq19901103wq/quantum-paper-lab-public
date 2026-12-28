import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import nonlocal_gates as gates


class NonlocalGatesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = gates.run()
        cls.rows = cls.results['figures']

    def test_all_panels(self):
        self.assertEqual(len(self.rows), 13)
        for field, total in [('inputs', 90), ('elements', 714), ('matchings', 311), ('negatives', 87)]:
            self.assertEqual(sum(r[field] for r in self.rows.values()), total)
        for name, row in self.rows.items():
            self.assertTrue(row['exact'] and row['deferred_shift_exact'], name)
            self.assertEqual(row['max_abs_delta'], 0)
        for name in ('3e33', '4a', '4b', '4c'):
            self.assertEqual(self.rows[name]['ancillas'], 4)

    def test_relative_phase_not_probability(self):
        target = [(0, 0), (1, 1)]
        for values, expected in [([1, -1], False), ([1, 2], False), ([-2, -2], True), ([0, 0], False)]:
            self.assertEqual(gates.compare(dict(zip(target, values)), target)['exact'], expected)
        self.assertFalse(self.rows['3e33']['unsigned_exact'])
        self.assertEqual(self.rows['3e33']['cancelled'], 21)

    def test_extension_and_independent_teleportation(self):
        checks = self.results['comparisons']
        self.assertTrue(all(r['exact'] for r in checks.values()))
        self.assertEqual(checks['independent_qutrit']['ancillas'] - self.rows['2e']['ancillas'], 2)
        for d, row in self.results['local_extension'].items():
            self.assertTrue(row['exact'])
            self.assertEqual(row['scale'], (-2) ** ((d + 1) // 2))
            self.assertEqual(row['ancillas'], 4 * ((d + 1) // 2))

    def test_rail_postselection(self):
        self.assertEqual(sum(r['collision_terms'] > 0 for r in self.rows.values()), 8)
        rows = self.results['cascade_3d']
        self.assertEqual(
            sorted(r['input'] for r in rows if r['one_per_rail']), [[0, 0], [0, 1], [1, 0], [1, 1]]
        )
        self.assertTrue(
            all(r['input'] == r['output'] and r['amplitude'] == 1 for r in rows if r['one_per_rail'])
        )
        self.assertEqual(
            sorted((r['input'], r['output']) for r in rows if not r['one_per_rail']),
            [([0, 1], [0, 0]), ([1, 1], [1, 0])],
        )

    def test_archived_results(self):
        archived = ROOT / 'results/nonlocal-gates-20261228/metrics.json'
        self.assertEqual(json.loads(archived.read_text()), json.loads(json.dumps(self.results)))
