import csv
import importlib.util
import json
import math
import os
from pathlib import Path
import struct
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location('ramsey', Path(__file__).resolve().parents[1]/'scripts/robust_ramsey.py')
r = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(r)


class RamseyTests(unittest.TestCase):
    def test_npy_and_rejections(self):
        header = repr(dict(descr='<f8',fortran_order=False,shape=(2,))).encode()+b'\n'
        data = b'\x93NUMPY'+bytes((1,0))+struct.pack('<H',len(header))+header+struct.pack('<dd',1.,2.)
        self.assertEqual(r.read_npy(data,(2,)),(1.,2.))
        for bad,shape in ((data,(1,)),(data[:-1],(2,)),(b'x'+data[1:],(2,))):
            with self.assertRaises(ValueError):
                r.read_npy(bad,shape)

    def test_independent_two_pulse_matrix(self):
        # Direct U Z(beta) U applied to |0>; maximize its sinusoid from four phases.
        for q in ((.2,.3,.4,.5),(.8,-.2,.1,.3),(1.,0.,0.,0.)):
            norm=math.sqrt(sum(v*v for v in q))
            c0,cx,cy,cz=(v/norm for v in q)
            u=((c0-1j*cz,-1j*cx-cy),(-1j*cx+cy,c0+1j*cz))
            values=[]
            for beta in (0,math.pi/2,math.pi,3*math.pi/2):
                amplitude=u[1][0]*complex(math.cos(-beta/2),math.sin(-beta/2))*u[0][0]+u[1][1]*complex(math.cos(beta/2),math.sin(beta/2))*u[1][0]
                values.append(abs(amplitude)**2)
            maximum=(values[0]+values[2])/2+math.hypot((values[0]-values[2])/2,(values[1]-values[3])/2)
            self.assertAlmostEqual(maximum,r.transfer(cx*cx+cy*cy),places=14)

    def test_box_propagation(self):
        for c0,cz in ((.7,.05),(.9,-.1),(.01,.02)):
            _,lo,hi=r.inferred(c0,cz)
            for i in range(21):
                for j in range(21):
                    a=c0+r.TOL*(i/10-1)
                    b=cz+r.TOL*(j/10-1)
                    p=r.transfer(1-a*a-b*b)
                    self.assertLessEqual(lo-1e-14,p)
                    self.assertLessEqual(p,hi+1e-14)
        self.assertEqual(r.inferred(2**-.5,0)[2],1.)

    def test_connected_strict_threshold(self):
        region=r.zero_region([-3,-2,-1,0,1,2,3],[1,.99,.995,1,1,.99,1])
        self.assertEqual(region['grid_inside_mhz'],[0,1])
        self.assertEqual(region['brackets_mhz'],[[-1,0],[1,2]])
        self.assertAlmostEqual(region['linear_mhz'][0],-1)
        self.assertAlmostEqual(region['linear_mhz'][1],1.5)
        self.assertIsNone(r.zero_region([-1,0,1],[1,.995,1]))

    def test_full_outputs(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            out=Path(tmp)/'nested/metrics.json'
            metrics=r.calculate(out)
            first=out.read_bytes()
            csvpath=out.parent/'comparison.csv'
            first_csv=csvpath.read_bytes()
            r.calculate(out)
            self.assertEqual(first,out.read_bytes())
            self.assertEqual(first_csv,csvpath.read_bytes())
            self.assertNotIn(b'\r',first_csv)
            with csvpath.open(newline='') as stream:
                rows=list(csv.reader(stream))
            self.assertEqual(len(rows),1606)
            self.assertTrue(all(len(row)==11 for row in rows))
            self.assertEqual(json.loads(first)['threshold'],.995)
            self.assertEqual(metrics['upper_neural_cross_max_error'],0)
            self.assertLess(metrics['normalization_max_error'],2e-14)
            # Hand conversion of independent SVG strip edges.
            for i,(a,b) in enumerate(r.BARS):
                lower=(a-151.552)/2.65325
                upper=(b-151.552)/2.65325
                self.assertAlmostEqual(r.PAPER[i],(lower+upper)/2)
                self.assertAlmostEqual(r.HALF[i],(upper-lower)/2)
            self.assertFalse(metrics['both_endpoints_within'])
            self.assertAlmostEqual(metrics['neural_zero_region']['linear_mhz'][0],-13.2917717434,places=8)
            self.assertEqual([metrics['upper_inference'][s]['within'] for s in ('neural','3','4','5')],[30,56,42,36])


if __name__=='__main__':
    unittest.main()
