import importlib.util
import math
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/colmenarez_p_slopes.py"
SPEC = importlib.util.spec_from_file_location("colmenarez_p_slopes", SCRIPT)
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)


class Slopes(unittest.TestCase):
    def test_slope_is_log_p_not_distance(self):
        p = [
            {
                "layout": "rotated",
                "scheme": "ME",
                "d": "3",
                "index": str(i),
                "p": str(10 ** (-3 + i)),
                "figure": str((10 ** (-3 + i)) ** 2),
            }
            for i in range(2)
        ]
        l = [
            {
                "layout": "rotated",
                "scheme": "ME",
                "d": "3",
                "index": str(i),
                "local_grid_shots": "10",
                "local_grid_errors": str(i + 1),
            }
            for i in range(2)
        ]
        rows, groups = MOD.analyse(
            "preprint",
            p,
            l,
            {
                (r["layout"], r["scheme"], int(r["d"]), int(r["index"])): float(r["p"])
                for r in p
            },
        )
        row = next(
            r
            for r in rows
            if r["layout"] == "rotated"
            and r["scheme"] == "ME"
            and r["d"] == 3
            and r["index0"] == 0
        )
        self.assertAlmostEqual(row["slope"], 2)
        self.assertTrue(row["low_noise_pair"])
        self.assertEqual(groups["rotated/ME/d3"]["complete_pairs"], 1)

    def test_all_distances_and_repeated_me_markers(self):
        plus = MOD.read(MOD.FILES["preprint"])
        local = MOD.read(MOD.LOCAL)
        grid = {MOD.key(r): float(r["p"]) for r in plus}
        for name, path in MOD.FILES.items():
            rows, groups = MOD.analyse(name, MOD.read(path), local, grid)
            self.assertEqual((len(rows), len(groups)), (420, 30))
            self.assertEqual(sum(r["low_noise_pair"] for r in rows), 30)
            valid = [r for r in rows if r["paired_delta"] is not None]
            self.assertEqual(len(valid), 332)
            self.assertTrue(all(r["slope"] > 0 and r["local_slope"] > 0 for r in valid))
            peak = max(valid, key=lambda r: abs(r["paired_delta"]))
            self.assertEqual(
                (peak["layout"], peak["scheme"], peak["d"], peak["index0"]),
                ("rotated", "ME", 11, 5),
            )
            self.assertAlmostEqual(
                peak["local_slope"],
                math.log(169 / 27) / math.log(peak["p1"] / peak["p0"]),
            )
        with self.assertRaises(ValueError):
            MOD.analyse("preprint", plus + [dict(plus[0], figure="0.99")], local, grid)

    def test_zero_or_missing_breaks_pair(self):
        p = [
            {
                "layout": "rotated",
                "scheme": "ME",
                "d": "3",
                "index": str(i),
                "p": str(i + 1),
                "figure": ("0" if i == 1 else "0.1"),
            }
            for i in range(3)
        ]
        l = [
            {
                "layout": "rotated",
                "scheme": "ME",
                "d": "3",
                "index": str(i),
                "local_grid_shots": "10",
                "local_grid_errors": "1",
            }
            for i in range(3)
        ]
        rows, _ = MOD.analyse(
            "preprint",
            p,
            l,
            {
                (r["layout"], r["scheme"], int(r["d"]), int(r["index"])): float(r["p"])
                for r in p
            },
        )
        group = [
            r
            for r in rows
            if r["layout"] == "rotated" and r["scheme"] == "ME" and r["d"] == 3
        ]
        self.assertEqual([r["slope"] for r in group[:2]], [None, None])


if __name__ == "__main__":
    unittest.main()
