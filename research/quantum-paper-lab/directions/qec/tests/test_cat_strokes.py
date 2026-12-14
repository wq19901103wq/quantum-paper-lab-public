"""Independent physical and geometric checks, plus the complete archived figure."""
import csv
import io
import itertools
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import cat_strokes as cs
from cat_capacity import single_rate


def direct_rate(p, f):
    # Independent physical Pauli enumeration: syndrome X_i xor X_0,
    # logical bit X_0 and logical phase parity(Z), no cat_flags formula.
    masses = {}
    for errors in itertools.product(range(4),repeat=p):
        xs = [e & 1 for e in errors]
        zs = [e >> 1 for e in errors]
        syndrome = tuple(x ^ xs[0] for x in xs[1:])
        logical = (xs[0],sum(zs)%2)
        probability = math.prod(f if e==0 else (1-f)/3 for e in errors)
        masses.setdefault(syndrome,{}).setdefault(logical,0)
        masses[syndrome][logical] += probability
    conditional = 0
    for group in masses.values():
        total = math.fsum(group.values())
        conditional -= math.fsum(v*math.log2(v/total) for v in group.values() if v)
    return (1-conditional)/p


class StrokesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics,cls.rows=cs.calculate()

    def test_physical_formula_independent(self):
        for p in range(1,6):
            for f in (.8097,.8108,.93):
                self.assertAlmostEqual(single_rate(p,f),direct_rate(p,f),places=13)

    def test_integer_anchors_and_placeholder(self):
        self.assertEqual(self.metrics['anchor_summary']['count'],206)
        self.assertEqual(self.metrics['anchor_summary']['matches'],206)
        self.assertAlmostEqual(601-(-54+1)*1744/5,19087.4)
        self.assertNotEqual(self.metrics['placeholder']['inverse_integer_rate'],1e-54)
        self.assertEqual(cs.anchors(1)[0],(891,19087))
        self.assertEqual(cs.anchors(1)[1],(917,1466))

    def test_distance_independent_dense_bound(self):
        # Dense samples are an independent upper bound on the exact projection.
        for p in (1,2,7):
            curves=cs.pchip(cs.anchors(p))
            for x,y in ((917,1501),(1102,2333),(652,2085)):
                exact,_=cs.distance(x,y,curves)
                dense=min(math.hypot(x-x0-h*t/200,y-sum(a*(t/200)**i for i,a in enumerate(c)))
                          for x0,h,c in curves for t in range(201))
                self.assertLessEqual(exact,dense+1e-7)
                self.assertGreaterEqual(exact,0)
        self.assertAlmostEqual(cs.polyline_distance(2,3,[(0,0),(4,0)]),3)

    def test_complete_comparison(self):
        self.assertEqual(len(self.rows),1259)
        self.assertEqual([sum(r['method']==f'cat_{p}' for r in self.rows) for p in range(1,8)],
                         [100,262,108,289,111,285,104])
        self.assertEqual(self.metrics['overall']['continuous']['outside'],245)
        self.assertEqual(self.metrics['by_first_segment']['True']['continuous']['count'],209)
        for row in self.rows:
            for rule in cs.RULES:
                self.assertEqual(row[rule+'_passed'],row[rule+'_distance_ps']<=2)

    def test_parametric_projection_independent(self):
        curves=cs.chordal([(0,0),(2,2),(4,0)])
        for point in ((1,2),(3,1),(5,0)):
            actual=cs.parametric_distance(point,curves)
            dense=min(math.hypot(*(sum(c[i]*(t/1000)**i for i in range(4))-v
                                   for c,v in zip(segment,point)))
                      for segment in curves for t in range(1001))
            self.assertLessEqual(actual,dense+1e-8)
            self.assertLess(dense-actual,1e-4)
        self.assertAlmostEqual(cs.parametric_distance((2,3),cs.chordal([(0,0),(4,0)])),3)

    def test_cli_deterministic_rectangular_lf(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            target=Path(tmp)/'new'/'metrics.json'
            command=[sys.executable,'-B',str(Path(cs.__file__)),'--output',str(target)]
            subprocess.run(command,check=True)
            first=(target.read_bytes(),target.with_name('comparison.csv').read_bytes())
            subprocess.run(command,check=True)
            self.assertEqual(first,(target.read_bytes(),target.with_name('comparison.csv').read_bytes()))
            self.assertNotIn(b'\r',first[1])
            parsed=list(csv.reader(io.StringIO(first[1].decode())))
            self.assertEqual(len(parsed),1260)
            self.assertTrue(all(len(row)==len(parsed[0]) for row in parsed))
            self.assertEqual(json.loads(first[0])['tolerance_ps'],2)


if __name__=='__main__':
    unittest.main()
