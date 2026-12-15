import csv, json, math, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import dejmps_chsh as m


def near(t, x, y, d=m.TOL):
    t.assertLessEqual(abs(x - y), d)


class DeutschCHSH(unittest.TestCase):
    def test_reference_archive(self):
        base = ROOT / "results/dejmps-20261214"
        with (base / "figure1.csv").open() as f:
            grid = list(csv.DictReader(f))
        self.assertEqual(len(grid), 121)
        with (base / "figure2.csv").open() as f:
            final = list(csv.DictReader(f))
        for a, end in zip(m.GRID, final, strict=True):
            r = m.apply_u(m.TO_PHI, m.coherent(a))
            frac = 1.0
            for k, point in zip(
                range(11), (q for q in grid if float(q["initial"]) == a), strict=True
            ):
                self.assertEqual(int(point["round"]), k)
                if k:
                    r, p, *_ = m.purify(r, r)
                    frac *= p / 2
                    near(self, p, float(point["acceptance"]))
                for v, key in zip(
                    m.bell_pops(r), ("simulation", "B", "C", "D"), strict=True
                ):
                    near(self, v, float(point[key]))
                near(self, frac, float(point["fraction"]))
            near(self, a, float(end["initial"]))
            near(self, frac * 1024, float(end["simulation"]))

    def test_states(self):
        near(self, m.fef(m.ketbra(m.PHI))[0], 1.0)
        near(self, m.fef(m.scale(m.I4, 0.25))[0], 0.25)
        near(self, m.fef(m.ketbra([1 + 0j, 0j, 0j, 0j]))[0], 0.5)
        near(self, m.max_chsh(m.ketbra(m.PHI)), 2 * math.sqrt(2))
        near(self, m.max_chsh(m.ketbra([1 + 0j, 0j, 0j, 0j])), 2.0)

    def test_isotropic_coherent(self):
        for a in m.GRID:
            iso, coh = m.werner(a), m.coherent(a)
            fi, wi, gi, _ = m.fef(iso)
            fc, wc, gc, _ = m.fef(coh)
            chi, chc = m.max_chsh(iso), m.max_chsh(coh)
            f = 2 * math.sqrt(2) * (4 * a - 1) / 3
            near(self, fi, a)
            near(self, fc, a)
            near(self, wi, fi)
            near(self, wc, fc)
            near(self, chi, f)
            near(self, chc, f)
            near(self, gi, 0)
            near(self, gc, 0)
            pops = m.bell_pops(coh)
            near(self, max(abs(x - 0.25) for x in pops), 0)
            near(self, max(pops), 0.25)
            al = m.apply_u(m.TO_PHI, coh)
            near(
                self,
                max(abs(al[i][j] - iso[i][j]) for i in range(4) for j in range(4)),
                0,
            )
        near(self, m.max_chsh(m.werner(m.A_STAR)), 2.0)
        self.assertGreater(m.fef(m.werner(m.A_STAR))[0], 0.5 + m.TOL)
        near(self, m.fef(m.werner(0.5))[0], 0.5)
        self.assertGreater(m.max_chsh(m.werner(0.8)), 2.0 + m.TOL)

    def test_eq7_eq10_direction(self):
        for a in (0.55, 0.75, 1.0):
            p = [a, (1 - a) / 3, (1 - a) / 3, (1 - a) / 3]
            for _ in range(m.ROUNDS):
                q, n = m.eq7_step(p)
                near(self, 2 * q[0] - 1, (2 * p[0] - 1) * (1 - 2 * p[1]) / n)
                self.assertGreater(q[0], 0.5)
                self.assertGreaterEqual(q[0], p[0] - 1e-14)
                p = q
        w = m.trajectory(m.werner(0.75), 0.75)
        for k in ("eq7_pop", "eq7_prob", "eq10", "branch_sum"):
            near(self, w[k], 0)
        self.assertTrue(w["monotone"] and w["sign_preserved"])
        near(self, w["F"], 1.0)
        near(self, m.trajectory(m.werner(0.5), 0.5)["pops"][0], 0.5)
        near(self, m.trajectory(m.werner(0.55), 0.55)["F"], 0.9998350402400206)

    def test_corrected_uncorrected(self):
        a = 0.75
        w = m.trajectory(m.werner(a), a)
        cc = m.trajectory(m.apply_u(m.TO_PHI, m.coherent(a)), a)
        cu = m.trajectory(m.coherent(a))
        near(
            self,
            max(
                abs(cc["rho"][i][j] - w["rho"][i][j])
                for i in range(4)
                for j in range(4)
            ),
            0,
        )
        near(self, cu["F"], 0.25)
        near(self, cu["CHSH"], 0)
        near(self, cu["fraction"], 2.0**-20)
        near(self, max(abs(x - 0.25) for x in cu["pops"]), 0)
        b0, b1 = cc["branches"]
        near(self, m.trace(b0).real, 0.5)
        near(self, m.trace(b1).real, 0.5)
        near(self, m.trajectory(m.coherent(1.0))["branch_diff_first"], 0.5)

    def test_archived(self):
        folder = ROOT / "results" / "dejmps-chsh-20261216"
        d = json.loads((folder / "metrics.json").read_text())
        self.assertTrue(d["checks"]["passed"])
        self.assertEqual(len(d["records"]), 11)
        self.assertEqual(
            (
                d["summary"]["grid_both_count"],
                d["summary"]["grid_chsh_violated_count"],
                d["summary"]["grid_eq11_boundary_count"],
            ),
            (5, 5, 1),
        )
        self.assertFalse(d["summary"]["paper_reproduced_unchanged"])
        self.assertEqual(d["records"][0]["category"], "eq11_boundary")
        self.assertFalse(d["records"][0]["eq11"])
        b = d["chsh_boundary"]
        self.assertEqual(b["category"], "chsh_boundary")
        self.assertTrue(b["eq11"] and b["chsh_hold"])
        near(self, d["witness"]["werner"]["F"], 0.75)
        near(self, d["witness"]["coherent"]["F"], 0.75)
        self.assertLessEqual(d["witness"]["coherent"]["bell_max"], 0.5)
        br = d["witness"]["branch_rho_after_10_corrected"]
        near(self, br["rho00"]["real"][0][0], 0.5)
        near(self, br["rho11"]["real"][0][0], 0.5)
        rows = (folder / "comparison.csv").read_text().strip().splitlines()
        self.assertEqual(len(rows), 13)
        self.assertTrue(rows[0].startswith("A,category"))
        self.assertIn("chsh_boundary", rows[-1])
        for r in d["records"]:
            near(self, r["corr10"]["F"], r["w10"]["F"])
            if r["A"] < 1.0:
                near(self, r["uncorr10"]["fraction"], 2.0**-20)


if __name__ == "__main__":
    unittest.main()
