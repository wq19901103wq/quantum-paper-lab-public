import cmath
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import cpf_reservoir as bath


class ReservoirTest(unittest.TestCase):
    def test_explicit_modes(self):
        # Compare with a step-by-step update of every complex bath amplitude.
        h, period, bands = .125, 64, 1
        n, g, decay = 24, 2., .5
        p = bath.Pulse(2,h,bath.kernel(period,bands,n),tail=1)
        row, out, _ = p.branch(g,decay)
        theta = [2*math.pi*j/period for j in range(-period,period+1)]
        phase = [cmath.exp(-1j*x) for x in theta]
        q = [math.sqrt(h/period)*cmath.exp(-.5j*x)*
             (math.sin(x/2)/(x/2) if x else 1) for x in theta]

        def modes(v):
            return [z.conjugate()*sum(t*u.conjugate()**i for i,t in enumerate(v))
                    for z,u in zip(q,phase)]
        field = modes(p.f)
        self.assertAlmostEqual(sum(abs(z)**2 for z in field),1.,places=12)
        c = b = loss = 0.
        for _ in range(n):
            drive = sum(z*y for z,y in zip(q,field)).real
            d = 2/h+decay
            cm = (2*c-drive-2*g*b/d)/(2+sum(abs(z)**2 for z in q)/2+h*g*g/d)
            bm = (2*b/h+g*cm)/d
            field = [u*y+z*cm for u,y,z in zip(phase,field,q)]
            c,b = 2*cm-c,2*bm-b
            loss += 2*h*decay*bm**2
        self.assertLess(max(abs(y-u**n*v) for y,u,v in zip(field,phase,modes(out))),1e-10)
        for k,v in dict(cavity=c*c,atom=b*b,Ps=loss,integrated=loss).items():
            self.assertAlmostEqual(row[k],v,places=10)

    def test_balance_and_refinement(self):
        losses = []
        for steps in (8,16,32):
            p = bath.Pulse(12,1/steps,bath.kernel(64*steps,128//steps,16*steps),tail=4)
            for g in (0,3):
                row, _, _ = p.branch(g,.5)
                self.assertLess(abs(row['residual']),1e-10)
                self.assertEqual(row['overlap']>0,g!=0)
                if g:
                    losses.append(row['Ps'])
                else:
                    self.assertLess(abs(row['Ps']),1e-10)
        self.assertLess(abs(losses[2]-losses[1]),.4*abs(losses[1]-losses[0]))

    def test_gate(self):
        self.assertEqual([x['phase'] for x in bath.truth_table()],[-1,1,1,1])
        self.assertLess(max(x['max_dev'] for x in bath.truth_table()),1e-12)

    def test_continuum_bounds(self):
        bounds = bath.continuum_bounds()
        self.assertGreater(bounds['mass_in_band_min'], .9576)
        self.assertGreater(bounds['Pe'], .009)
        upper = [v+.0006 for v in (.98709694,.99099896,.99419818,.99599978,.99869565)]
        self.assertEqual([bounds['F'][t] > v for t,v in zip(bath.TIMES,upper)],
                         [True]*4+[False])
        for g, y in enumerate((.11759518,.05409326,.03080673,.01981418,.0138133), 2):
            self.assertGreater(bounds['Ps'][g], y+.004)
        # Independent time-domain solutions must obey the integral bounds.
        import csv
        with (bath.RESULTS/'photonic-cpf-20261214/branches.csv').open() as f:
            rows = bath.table(csv.DictReader(f))
        for a in (.5,1.):
            for t in bath.TIMES:
                self.assertGreater(float(rows[a,t,3,1]['F']), bounds['F'][t])
            for g in range(2,7):
                self.assertGreater(float(rows[a,120,g,1]['Ps']), bounds['Ps'][g])
            self.assertGreater(float(rows[a,*bath.LAB]['Ps'])/4, bounds['Pe'])
