import csv
import sys
import unittest
from fractions import Fraction as Q
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import broadband_spectra as bs


class TestBroadbandSpectra(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = bs.evaluate()

    def test_joint_spectra(self):
        counts = self.data["source"]["counts"]
        self.assertEqual([counts[f"{i}_quantum"] for i in (5,6,7)],
                         [[291,291], [398,398], [285,285]])
        for i in (5,6,7):
            self.assertEqual(counts[f"{i}_classical"], [25,25])
        self.assertEqual(self.data["narrower"], [True]*5)
        for e in bs.PUMPS:
            for w in (Q(-16), Q(0), Q(3,4), Q(11)):
                a, b = (1+e)**2+w*w, (1-e)**2+w*w
                self.assertEqual(bs.formula(5,e,w), a/(a+b))
                self.assertEqual(bs.formula(6,e,w), (a*a+b*b)/(a+b)**2)
                self.assertEqual(bs.formula(7,e,w), 1/(2-4*e*Q(".9")/a+Q(3,97)))

    def test_prior_protocol(self):
        ref = bs.cavity.REFERENCE.parent.parent/"broadband-journal-20261219/text.csv"
        with ref.open(encoding="utf-8") as stream:
            old = list(csv.DictReader(stream))
        rows = self.data["comparison"]
        self.assertEqual(len(rows), 24)
        self.assertEqual(sum(r["passed"] for r in rows), 14)
        for r, o in zip(rows, old, strict=True):
            self.assertEqual(r["metric"], {"bandwidth":"width"}.get(o["model"], o["model"]))
            self.assertEqual((r["printed"], r["tolerance"]), (float(o["paper"]), float(o["tolerance"])))
            self.assertAlmostEqual(r["calculated"], float(o["calculated"]), delta=1e-10)
            self.assertEqual(r["passed"], o["within"]=="True")

    def test_band_edges(self):
        self.assertEqual(len(self.data["spectra"]), 15)
        for row in self.data["spectra"]:
            self.assertLess(row["left"], 0)
            self.assertAlmostEqual(row["left"], -row["right"], delta=1e-9)
            for side in ("left","right"):
                self.assertLess(abs(row[side+"_error"]), 1e-9)
                self.assertGreater(row[side+"_inside_margin"], 0)
                self.assertGreater(row[side+"_outside_margin"], 0)
            if row["figure"]==7:
                self.assertNotIn("printed", row)
                continue
            self.assertGreater(Q(row["plus_01_excess"]), 0)
            self.assertEqual(Q(row["upper_half_excess"])<0, (row["figure"],row["pump"])==(6,.4))
        self.assertEqual(bs.formula(5,Q(1),Q("9.85")), Q(40409,79218))

    def test_interval_intersection(self):
        result = self.data["paired"]
        self.assertEqual(result["minimum"], Q(9,104))
        self.assertEqual(len(result["conflicts"]), 4)
        for t in (bs.TOL,result["minimum"]):
            intervals = []
            for e,p,r in zip(bs.PUMPS,bs.PAPER[5],bs.PAPER[6],strict=True):
                v = [((p+x)**2-(r+y)**2)/e for x in (-t,t) for y in (-t,t)]
                intervals.append((min(v),max(v)))
            self.assertEqual(max(a for a,b in intervals) <= min(b for a,b in intervals), t!=bs.TOL)

    def test_exclusions_without_subdivision_code(self):
        # Inspect all endpoints and any internal stationary point in the recorded cover.
        sol = self.data["calibrated"]
        t = sol["low"]
        rows = {f"fig{f}_e{float(e):.1f}":(f,e,p)
                for f in (5,6) for e,p in zip(bs.PUMPS,bs.PAPER[f],strict=True)}
        def g(item,q):
            f,e,_ = item
            return 2*e*q**(f-5)-(1+e*e)*q*q
        start = Q(0)
        for case in sol["exclusions"]:
            l,r = case["left"],case["right"]
            self.assertEqual(l,start)
            self.assertLess(l,r)
            start = r
            a,b = rows[case["lower"]],rows[case["upper"]]
            def diff(q):
                return (b[2]+t)**2*g(a,q)-(a[2]-t)**2*g(b,q)
            c1 = (diff(1)-diff(-1))/2
            c2 = diff(1)-diff(0)-c1
            points = [l,r]
            if c2 and l < -c1/(2*c2) < r:
                points.append(-c1/(2*c2))
            self.assertLess(max(map(diff,points)),0)
        self.assertEqual(start,Q(20,101))
        self.assertGreater(sol["low"],bs.TOL)
        self.assertLess(sol["high"]-sol["low"],Q("1e-6"))

    def test_three_spectrum_proof_and_both_witnesses(self):
        cal, tri = self.data["calibrated"], self.data["three"]
        self.assertLess(cal["low"],tri["lower"])
        self.assertLessEqual(tri["upper"]-tri["lower"],Q("1e-11"))
        self.assertLess(tri["upper"],cal["high"])
        for answer, t in [(cal["solution"],cal["high"]), (tri,tri["upper"])]:
            for f in (5,6):
                for e,p in zip(bs.PUMPS,bs.PAPER[f],strict=True):
                    def excess(w):
                        return bs.formula(f,e,float(w)/(2*answer["scale"]))-answer["threshold"]
                    self.assertGreaterEqual(excess(p-t),-1e-14)
                    self.assertLessEqual(excess(p+t),1e-14)
        self.assertAlmostEqual(max(map(abs,tri["residuals"])),float(tri["upper"]),delta=1e-12)
