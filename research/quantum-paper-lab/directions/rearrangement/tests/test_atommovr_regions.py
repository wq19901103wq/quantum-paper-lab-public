"""Central geometry, conservation, paired cohorts and full archived regression."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import atommovr_regions as regions


class RegionsTest(unittest.TestCase):
    def test_center_boundaries_and_channels(self):
        pool = [0]*800
        # For side 2 only rows/columns 9 and 10 are inside.
        for r, c, k in ((9, 9, 0), (10, 10, 1), (8, 9, 0), (11, 10, 1)):
            pool[(r*20+c)*2+k] = 1
        r = regions.region(pool, 0, 2)
        self.assertEqual(r["supply"], [1, 1])
        self.assertEqual(r["vacant"], 2)
        self.assertEqual(r["external_lower_bound"], [1, 1])
        self.assertEqual(r["outside_supply"], [1, 1])
        self.assertEqual((r["initial_correct"], r["initial_wrong_species"]), (0, 2))
        # A single occupied species fills only half the desired positions.
        pool = [0]*800
        for i in (9*20+9, 9*20+10, 10*20+9, 10*20+10):
            pool[2*i] = 1
        r = regions.region(pool, 0, 2)
        self.assertEqual(r["vacant"], 0)
        self.assertEqual(r["initial_correct"], 2)
        self.assertEqual(r["signed_gap"], [-2, 2])
        self.assertEqual(r["external_lower_bound"], [0, 2])
        with self.assertRaises(ValueError):
            regions.region(pool, 0, 3)

    def test_pair_cohorts(self):
        def item(shot, ok, v, lower):
            return dict(shot=shot, success=ok, vacant=v, external_lower_total=lower,
                        external_lower_bound=[lower, 0], final_vacant=int(not ok),
                        final_wrong_species=0)
        left = [item(i, ok, 1, 1) for i, ok in enumerate((True, True, False, False))]
        right = [item(i, ok, 2, 2) for i, ok in enumerate((True, False, True, False))]
        g = regions.adjacent(left, right)
        self.assertEqual([v["count"] for v in g.values()], [1]*4)
        self.assertEqual(g["recovery"]["shots"], [2])
        self.assertEqual(g["recovery"]["both_nondecreasing"], 1)
        self.assertEqual(g["recovery"]["delta_totals"]["final_deficit_delta"], -1)
        self.assertIsNone(regions.summarize([])["vacant"]["mean"])
        with self.assertRaises(ValueError):
            regions.adjacent(left, right[:-1])

    def test_full_cli(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)/"metrics.json"
            run = subprocess.run([sys.executable, "-B", str(Path(regions.__file__)),
                                  "--output", str(out)], text=True, capture_output=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            metrics = json.loads(out.read_text())
            raw = out.with_name("comparison.csv").read_bytes()
            self.assertNotIn(b"\r", raw)
            rows = list(csv.DictReader(raw.decode().splitlines()))
            self.assertEqual(len(rows), 12)
            self.assertEqual([int(r["local_successes"]) for r in rows[6:]],
                             [999, 998, 876, 628, 328, 95])
            for ai, algorithm in enumerate(metrics["algorithms"]):
                for point in algorithm["points"]:
                    n = point["n_targets"]
                    self.assertEqual(len(point["records"]), 1000)
                    self.assertEqual(point["all"]["count"], 1000)
                    self.assertEqual(point["success"]["count"]+point["failure"]["count"], 1000)
                    for r in point["records"]:
                        self.assertEqual(sum(r["supply"])+r["vacant"], n)
                        self.assertEqual(r["final_correct"]+r["final_vacant"]+
                                         r["final_wrong_species"], n)
                        self.assertEqual(r["global_shortage"], [0, 0])
                        self.assertEqual(r["success"], r["final_correct"] == n)
                        self.assertEqual(r["initial_correct"]+r["initial_wrong_species"]+r["vacant"], n)
                for adjacent in algorithm["adjacent"]:
                    cohorts = adjacent["groups"]
                    self.assertEqual(sum(g["count"] for g in cohorts.values()), 1000)
                    self.assertEqual(sorted(s for g in cohorts.values() for s in g["shots"]),
                                     list(range(1000)))
                if ai == 0:
                    self.assertTrue(all(p["failure"]["count"] == 0 for p in algorithm["points"]))
            baseline = metrics["algorithms"][1]["adjacent"]
            self.assertEqual([a["groups"]["recovery"]["count"] for a in baseline],
                             [1, 2, 79, 109, 60])
            self.assertEqual([a["groups"]["new_failure"]["count"] for a in baseline],
                             [2, 124, 327, 409, 293])


if __name__ == "__main__":
    unittest.main()
