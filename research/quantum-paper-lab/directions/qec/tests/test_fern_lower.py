import itertools
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import fern_lower as f


class LowerTests(unittest.TestCase):
    def test_probability_and_alias(self):
        for col, k in itertools.product(range(3), repeat=2):
            atoms = list(f.groups(col, f.PAPER[col]+(k-1)*f.STEP))
            self.assertEqual(len(atoms), 792)
            actual = [0.]*1024
            for i, line in enumerate(f.table(col,k).splitlines()):
                cut, alias, *r = line.split()
                q = int(cut)/f.COIN
                actual[i] += q/1024
                actual[int(alias)] += (1-q)/1024
                if i<792:
                    self.assertEqual(tuple(map(float,r)), atoms[i][1:])
            self.assertLess(math.fsum(abs(x[0]-y) for x,y in zip(atoms,actual)), 3e-13)
            self.assertEqual(sum(actual[792:]), 0.)
            # Probability of exactly seven instances of class 0.
            self.assertAlmostEqual(actual[0], f.categories(col,(f.PAPER[col]+(k-1)*f.STEP)/100)[0][0]**7)

    @unittest.skipUnless(shutil.which('c++'), 'requires C++17')
    def test_actual_and_complementary_phase_strings(self):
        with tempfile.TemporaryDirectory() as td:
            exe = Path(td)/'lower'
            f.build(exe)
            for c in range(3):
                p = f.PAPER[c]/100
                # Independently accumulate physical five-site errors, then
                # enumerate all 128 choices of the inner logical X errors.
                cats = [[[0.,0.] for _ in range(2)] for _ in range(3)]
                probs = f.fw.channel_probs(c,p)
                for word in itertools.product(range(4),repeat=5):
                    n = sum(x in (1,2) for x in word)
                    z = sum(x in (2,3) for x in word)%2
                    cats[min(n,5-n)][z][int(n>2)] += math.prod(probs[x] for x in word)
                atoms = list(f.groups(c, f.PAPER[c]))
                cases = list(itertools.combinations_with_replacement(range(6),7))
                selected = list(range(0,len(cases),37))+[len(cases)-1]
                request = ''.join(' '.join(map(str,(u,*atoms[j][1:])))+'\n'
                                  for j in selected for u in (0.,.999999999))
                lines = subprocess.check_output([exe,'--posterior'],text=True,input=request).splitlines()
                self.assertEqual(len(lines),2*len(selected))
                for i,j in enumerate(selected):
                    ref = [0.]*4
                    for z in (0,1):
                        for xs in itertools.product(range(2), repeat=7):
                            mass = math.prod(cats[a//2][(a%2)^z][x] for a,x in zip(cases[j],xs))
                            ref[(3*z)^(sum(xs)%2)] += mass
                    for idx,u in enumerate((0.,.999999999)):
                        flip = int(u<ref[1]/(ref[0]+ref[1]))
                        row = list(map(float,lines[i*2+idx].split()))
                        for t in range(4):
                            self.assertAlmostEqual(row[t],ref[t^flip]/sum(ref),places=12)
            item = f.batch(exe,2,1,4242,1)
            self.assertEqual(item, f.batch(exe,2,1,4242,1))

    def test_bracket_and_error(self):
        self.assertAlmostEqual(f.root([.4,.8,1.2]),.5*f.STEP)
        self.assertAlmostEqual(f.root([.8,1.2,1.6]),-.5*f.STEP)
        self.assertIsNone(f.root([.1,.2,.3]))
        self.assertIsNone(f.root([.7,1.2,1.1]))
        rows = [[[16,16*h,16*h*h] for _ in range(32)] for h in (.8,1.,1.2)]
        r,_ = f.estimate(0, rows)
        self.assertEqual(r['se_pp'],0)
        self.assertAlmostEqual(r['fidelity'],.80869741)
        self.assertTrue(r['passed'])
        with self.assertRaises(ValueError):
            f.compare([])

    def test_archive(self):
        data = json.loads((f.HERE/'batches.json').read_text())
        metrics = f.compare(data)
        self.assertEqual(metrics,json.loads((f.HERE/'metrics.json').read_text()))
        self.assertFalse(metrics['comparisons'][2]['passed'])
        data[-1] = data[0]
        with self.assertRaises(ValueError):
            f.compare(data)
