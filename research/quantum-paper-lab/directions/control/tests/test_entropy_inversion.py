from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import entropy_inversion as e


class EntropyInversion(unittest.TestCase):
    def test_spectra(self):
        for p,sp in e.TARGET.items():
            for d in (0.,.125):
                for u in (0.,.3,1.):
                    x,y = e.spectrum(p,sp,d,u)
                    cm,i,j,val = e.matrix(2+d,2-d,x,y)
                    self.assertAlmostEqual(e.entropy(p,max(1.,i),j),sp,places=11)
                    self.assertAlmostEqual(e.en(2+d,2-d,x,y),val,places=11)
                    self.assertGreaterEqual(i,1-1e-10)
                    if u==1:
                        self.assertAlmostEqual(j-i,2*d,places=11)
                    if u==0:
                        self.assertAlmostEqual(i,1.,places=11)

    def test_fixed_fourth_moment(self):
        result = e.certify()
        self.assertGreater(float(result['excess']),3.13e-5)
        self.assertGreater(float(result['peak_excess']),float(result['excess']))
        for r in result['spectra'].values():
            self.assertAlmostEqual(r['sp'],1/6,places=12)
            self.assertAlmostEqual(float(r['en']),r['direct_en'],places=12)
            # Independent symmetric and antisymmetric quadratures.
            q,t = float(r['q']),float(r['p'])
            self.assertAlmostEqual((1.419-q)*(1.419+t),float(r['pt2']),places=12)

    def test_endpoint_tie_is_insufficient(self):
        for p in (3,4):
            sp = e.TARGET[p]
            s = e.equal_s(p,sp,0)
            vals = [e.matrix(s,s,*e.spectrum(p,sp,0,u))[-1] for u in (0.,.25,1.)]
            self.assertAlmostEqual(vals[0],vals[-1],places=12)
            if p==3:
                self.assertLess(np.ptp(vals),1e-12)
            else:
                self.assertGreater(np.ptp(vals),3e-5)

    def test_printed_purity_and_error(self):
        for v in e.purity()['old']:
            self.assertGreater(v['bracket90'],0)
            self.assertLess(abs(v['diff90']),1e-12)
        self.assertLess(e.error(2,1),.05)
        self.assertGreater(e.purity()['relative'],.06)
        self.assertLess(e.width(2,.5),1e-14)
        self.assertGreater(e.width(3,.5),.009)
