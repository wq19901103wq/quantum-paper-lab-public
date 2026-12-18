import json, math, statistics, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_depol_depth as d


class Depth(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = json.loads((d.HERE / "batches.json").read_text())

    def test_replay_one_group(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "dep"
            d.build(exe)
            row = d.draw(exe, 1, 0)
            d.validate(row, 1, 0)
            if sys.platform == "darwin":
                for x, y in zip(row[3:], self.rows[1][3:]):
                    self.assertAlmostEqual(x, y, places=6)

    def test_alias_moments(self):
        for k in range(3):
            atoms = list(d.old.groups(0, d.CENTER + (k - 1) * d.STEP))
            lines = [s.split() for s in d.table(k).splitlines()]
            weights = [0.0] * 1024
            for i, (coin, j, *_) in enumerate(lines):
                q = int(coin) / d.old.COIN
                weights[i] += q / 1024
                weights[int(j)] += (1 - q) / 1024
            self.assertAlmostEqual(math.fsum(weights), 1)
            for index in (1, 2, 3):
                for power in (1, 2):

                    def moment(x):
                        return (x / (1 + x) if index == 1 else x) ** power

                    want = math.fsum(a[0] * moment(a[index]) for a in atoms)
                    got = math.fsum(
                        p * moment(float(line[index + 1]))
                        for p, line in zip(weights, lines)
                    )
                    self.assertAlmostEqual(want, got, places=12)

    def test_guard(self):
        for j, v in [(0, 3), (1, "bad"), (2, 1), (4, 0)]:
            bad = self.rows[0].copy()
            bad[j] = v
            with self.assertRaises(ValueError):
                d.validate(bad, 0, 0)
        with self.assertRaises(ValueError):
            d.stats(self.rows[:-1])
        for y in [(0.9, 0.8, 1.1), (0.1, 0.2, 0.3)]:
            with self.assertRaises(ValueError):
                d.root(y)
        self.assertEqual(d.root((0.9, 1, 1.1)), 0)
        self.assertAlmostEqual(d.root((0.8, 0.9, 1.1)), d.STEP / 2)

    def test_uncertainty(self):
        m = d.stats(self.rows)
        means = [r[3] / r[2] for r in self.rows[1::3]]
        self.assertAlmostEqual(
            m["points"][1]["se"] ** 2,
            statistics.variance(means) / len(means),
            places=14,
        )
        self.assertAlmostEqual(m["local_pct"], 6.37671327593, places=10)
        self.assertAlmostEqual(m["se_pp"], 0.0000205372302, places=11)
        self.assertGreater(m["sensitivity_pp"], d.SE)
        self.assertFalse(m["threshold_passed"])
