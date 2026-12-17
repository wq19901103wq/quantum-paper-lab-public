import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import fern_entropy as f


class PosteriorTests(unittest.TestCase):
    def test_alias_recovers_mass_and_exact_second_level(self):
        for p in f.NOISE:
            atoms = f.law(p)
            self.assertAlmostEqual(math.fsum(w for w,_ in atoms),1,places=12)
            h = math.fsum(w*f.five.shannon(row) for w,row in atoms)
            self.assertAlmostEqual(h,f.five.entropy('five','III',2,p),places=12)
            prob = [0.]*len(atoms)
            for i,line in enumerate(f.alias_table(p).splitlines()):
                threshold,alias,*row = line.split()
                self.assertEqual(tuple(map(float,row)),atoms[i][1])
                self.assertAlmostEqual(sum(atoms[i][1]),1,places=14)
                coin = int(threshold)/2**53
                self.assertTrue(0<=coin<=1)
                prob[i] += coin/len(atoms)
                prob[int(alias)] += (1-coin)/len(atoms)
            self.assertLess(math.fsum(abs(a-b) for (a,_),b in zip(atoms,prob)),1e-12)

    def test_first_two_levels_and_physical_input(self):
        for p,expected in zip(f.NOISE,[(.987831394,.981559204,.967401763),
                                       (.998894050,1.000171113,1.000561359),
                                       (1.009949407,1.018792082,1.033752032)]):
            for k,target in enumerate(expected):
                self.assertAlmostEqual(f.five.entropy('five','III',k,p),target,delta=6e-10)

    @unittest.skipUnless(shutil.which('c++'),'C++17 compiler unavailable')
    def test_stabilizer_products_and_tree_counts(self):
        with tempfile.TemporaryDirectory() as work:
            exe = Path(work)/'sample'
            f.build(exe)
            rows = [[(67-i)/100,(10+i)/100,.17,.06] for i in range(5)]
            for shifts in [(0,)*5,(3,0,1,2,1),(2,1,3,1,0)]:
                translated = [[row[i^s] for i in range(4)] for s,row in zip(shifts,rows)]
                ref = f.joint(translated)[0]
                data = ' '.join(str(x) for row in translated for x in row)
                raw = subprocess.check_output([exe,'--block'],text=True,input=data)
                for x,y in zip(map(float,raw.split()),ref,strict=True):
                    self.assertAlmostEqual(x,y/sum(ref),places=13)
            sample = f.draw(exe,f.NOISE[1],124,2)
            self.assertEqual(sample,f.draw(exe,f.NOISE[1],124,2))
            self.assertEqual([r[1] for r in sample],[50]*6+[10,2])

    def test_moments_and_incomplete_data(self):
        n,h,se = f.estimate([(3,2,1.,1.),(3,2,3.,5.)])
        self.assertEqual((n,h),(4,1.))
        self.assertAlmostEqual(se,math.sqrt(1/6))
        with self.assertRaises(ValueError):
            f.estimate([(3,2,2.,.1)])
        with tempfile.TemporaryDirectory() as folder, self.assertRaises(ValueError):
            f.collect(Path(folder))
        with self.assertRaises(ValueError):
            f.calculate([])


    def test_archive_integrity_and_level_three(self):
        items = json.loads((f.HERE/'batches.json').read_text())
        result = f.calculate(items)
        self.assertEqual(len(result['comparison']),33)
        self.assertEqual(result,json.loads((f.HERE/'metrics.json').read_text()))
        self.assertFalse(result['paper_reproduced'])
        # Independent cyclic orbit summation for level three.
        for i,ref in enumerate((.940730355,1.000685007,1.060712625)):
            row = result['comparison'][11*i+3]
            self.assertEqual(row['samples'],25*65536)
            self.assertLess(abs(row['local_bits']-ref),5*row['se_bits'])
            self.assertEqual(result['comparison'][11*i+9]['samples'],5*65536)
            self.assertEqual(result['comparison'][11*i+10]['samples'],65536)
        with self.assertRaises(ValueError):
            f.validate(items[:-1])
        with self.assertRaises(ValueError):
            f.validate([items[1]]+items[1:])
        with self.assertRaises(ValueError):
            f.check(dict(items[0],signature='changed'),0,0)
        items[0]['moments'][0][1] += 1
        with self.assertRaises(ValueError):
            f.check(items[0],0,0)


if __name__ == '__main__':
    unittest.main()
