from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np
import torch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import peters_kernels as pk
from peters_probe import implementation


class KernelTests(unittest.TestCase):
    def test_seed_ranges(self):
        jobs = list(pk.assignments())
        self.assertEqual(len(jobs),40)
        self.assertEqual(sum(len(seeds) for _,_,seeds in jobs),16000)
        for temp in pk.TEMPS:
            for scenario in pk.SCENARIOS:
                seeds = [i for name,t,r in jobs if t==temp and name.endswith(scenario) for i in r]
                start = 7000000+100000*pk.TEMPS.index(temp)
                self.assertEqual(seeds,list(range(start,start+2000)))

    def test_same_affine_map_and_preserved_weights(self):
        torch.manual_seed(5)
        layer = torch.nn.Linear(64,64)
        saved = [s.clone() for s in layer.parameters()]
        with torch.no_grad():
            x = torch.randn(1,64)
            y = pk.blocked(layer)(x)
            self.assertTrue(torch.equal(y,implementation('tile',layer)(x)))
            self.assertEqual(y.dtype,torch.float32)
            self.assertTrue(torch.allclose(y,layer(x),atol=1e-6,rtol=1e-6))
            self.assertTrue(all(torch.equal(a,b) for a,b in zip(saved,layer.parameters())))
        with self.assertRaises(ValueError):
            pk.blocked(torch.nn.Linear(16,16))

    def test_simulator_only_merge(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            old = {'noise_model':np.array('expected'),'other':np.array([17])}
            for name,temp,_ in pk.assignments():
                tag = f'{name}_T{temp}'
                for field in pk.FIELDS:
                    old[tag+'/'+field]=np.array([99])
                np.savez(root/(tag+'.npz'),pair_episode=[0],pair_velocity=[2.],pair_force=[1.],
                         noise_model='expected')
            merged = pk.merge(old,root)
            self.assertEqual(merged['other'].item(),17)
            self.assertEqual(merged[tag+'/force'].item(),1)
            self.assertEqual(old[tag+'/force'].item(),99)
            np.savez(root/(tag+'.npz'),noise_model='different')
            with self.assertRaises(ValueError):
                pk.merge(old,root)
            (root/(tag+'.npz')).unlink()
            with self.assertRaises(FileNotFoundError):
                pk.merge(old,root)
