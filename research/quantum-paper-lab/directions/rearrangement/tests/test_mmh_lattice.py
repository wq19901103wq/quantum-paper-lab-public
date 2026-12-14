import importlib.util
import itertools
import unittest
from decimal import Decimal
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    'mmh_lattice', Path(__file__).resolve().parents[1]/'scripts/mmh_lattice.py')
m = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m)


class LatticeTests(unittest.TestCase):
    def test_integer_frames(self):
        self.assertEqual([m.frames(q) for q in (0,1,2,4,16,17)], [0,8,12,16,32,33])

    def test_exhaustive_small_matchings(self):
        atoms = [(0,0),(0,1),(1,0),(2,2)]
        for targets in itertools.combinations([(0,0),(0,2),(1,1),(2,0),(3,1)],3):
            q,assignment = m.bottleneck(atoms,list(targets))
            brute = min(max((atoms[v][0]-x)**2+(atoms[v][1]-y)**2
                            for v,(x,y) in zip(p,targets))
                        for p in itertools.permutations(range(4),3))
            self.assertEqual(q,brute)
            self.assertEqual(len(set(assignment)),3)
        self.assertEqual(m.bottleneck([(0,0),(2,0)],[(1,0),(3,0)])[0],1)
        self.assertIsNone(m.matching([(0,0),(2,0)],[(1,0),(3,0)],0))
        with self.assertRaises(ValueError):
            m.bottleneck([],[(0,0)])

    def test_all_printed_witnesses(self):
        for w,h,method,d,t in m.TABLE:
            result = m.feasibility(d,t)
            self.assertTrue(result['feasible'])
            qs = result['q_witness']
            self.assertEqual(len(qs),20)
            for q in qs:
                self.assertTrue(any(a*a+b*b==q for a in range(w) for b in range(w)))
            mean = sum(Decimal(16*q).sqrt() for q in qs)/20
            time = Decimal(sum(m.frames(q) for q in qs))/20
            self.assertTrue(Decimal(d)-Decimal('.005') <= mean < Decimal(d)+Decimal('.005'))
            self.assertTrue(Decimal(t)-Decimal('.05') <= time < Decimal(t)+Decimal('.05'))
            self.assertEqual(time,Decimal(t))


if __name__ == '__main__':
    unittest.main()
