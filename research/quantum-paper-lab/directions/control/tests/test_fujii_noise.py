"""Standard-library tests; all generated files live in the temporary directory."""
import copy
import csv
import importlib.util
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/fujii_noise.py"
spec = importlib.util.spec_from_file_location("fujii_noise", SCRIPT)
noise = importlib.util.module_from_spec(spec)
spec.loader.exec_module(noise)


def point(name, stm, pc=0., sd=0.):
    return dict(point=name, stm=stm, pc=pc, stm_sd=sd, pc_sd=sd)


def fixtures():
    ideal, noisy = {"trials": []}, {"trials": []}
    for index in range(20):
        rows, noisy_rows = [], []
        for tau in noise.TAUS:
            scores = {f"V{v}": {
                "STM": {"total": 2., "delay_zero": 1.},
                "PC": {"total": 1., "delay_zero": .25}} for v in noise.VS}
            rows.append(dict(tau=tau, **copy.deepcopy(scores)))
            noisy_rows.append(dict(tau=tau, **{
                model: {f"{sigma:g}": copy.deepcopy(scores) for sigma in noise.SIGMAS[1:]}
                for model in noise.MODELS}))
        ideal["trials"].append(dict(index=index, rows=rows))
        noisy["trials"].append(dict(index=index, rows=noisy_rows))
    reference = {s: [dict(sigma=s, **point("anonymous", 2., 1.))] for s in noise.SIGMAS}
    return reference, ideal, noisy


class NoiseTests(unittest.TestCase):
    def test_augmenting_path_beats_greedy(self):
        paper = [point("p0", .015), point("p1", 0.)]
        local = [point("l0", 0.), point("l1", .03)]
        pairs = noise.maximum_matching(paper, local)
        self.assertEqual([(i, j) for i, j, _ in pairs], [(0, 1), (1, 0)])

    def test_both_axes_and_unique_use(self):
        self.assertEqual(noise.maximum_matching([point("p", 0.)], [point("q", 0., .006)]), [])
        pairs = noise.maximum_matching([point("a", 0.), point("b", 0.)], [point("q", 0.)])
        self.assertEqual(len(pairs), 1)

    def test_combined_sd_and_boundaries(self):
        limit = 3*math.hypot(.3, .4)/math.sqrt(20)+.02
        pairs = noise.maximum_matching([point("p", 0., sd=.3)], [point("q", limit, sd=.4)])
        self.assertEqual(len(pairs), 1)
        self.assertAlmostEqual(pairs[0][2]["limit_stm"], limit)
        self.assertEqual(noise.maximum_matching([point("p", 0., sd=.3)],
                                               [point("q", limit+1e-8, sd=.4)]), [])

    def test_summary_and_pc_sensitivity(self):
        ref, ideal, noisy = fixtures()
        result, records = noise.compare(ref, ideal, noisy)
        self.assertEqual(len(result["groups"]), 20)
        for group in result["groups"]:
            self.assertEqual(group["paper_count"], 1)
            self.assertEqual(group["simulation_count"], 24)
            self.assertEqual(group["paper_minus_simulation_count"], -23)
            omit = group["model"].endswith("_pc_without_d0")
            self.assertEqual(group["matched_count"], 0 if omit else 1)
            self.assertEqual(len(group["unmatched_simulation"]), 24 if omit else 23)
        self.assertTrue(any(r["status"] == "unmatched_paper" for r in records))
        cloud = noise.clouds(ideal["trials"], omit_zero=True)
        self.assertEqual(cloud[0]["pc"], .75)
        self.assertEqual(cloud[0]["stm"], 2.)

    def test_sample_sd_and_validation(self):
        _, ideal, _ = fixtures()
        ideal["trials"][0]["rows"][0]["V1"]["STM"]["total"] = 22.
        cloud = noise.clouds(ideal["trials"])
        self.assertEqual(cloud[0]["stm"], 3.)
        self.assertAlmostEqual(cloud[0]["stm_sd"], math.sqrt(20))
        ideal["trials"][1]["index"] = 0
        with self.assertRaises(ValueError):
            noise.clouds(ideal["trials"])

    def test_missing_grid_and_nonfinite(self):
        _, ideal, _ = fixtures()
        ideal["trials"][0]["rows"].pop()
        with self.assertRaises(ValueError):
            noise.clouds(ideal["trials"])
        _, ideal, _ = fixtures()
        ideal["trials"][0]["rows"][0]["V1"]["PC"]["total"] = float("nan")
        with self.assertRaises(ValueError):
            noise.clouds(ideal["trials"])

    def test_reference_and_offline_cli_without_site_packages(self):
        ref, ideal, noisy = fixtures()
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as temp:
            root = Path(temp)
            reference = root/"reference.csv"
            with reference.open("w", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=noise.FIELDS)
                writer.writeheader()
                writer.writerows(p for rows in ref.values() for p in rows)
            self.assertEqual(noise.read_reference(reference), ref)
            (root/"ideal.json").write_text(json.dumps(ideal))
            (root/"trials.json").write_text(json.dumps(noisy))
            output = root/"out/metrics.json"
            command = [sys.executable, "-S", str(SCRIPT), "--reference", str(reference),
                       "--ideal", str(root/"ideal.json"), "--trials", str(root/"trials.json"),
                       "--output", str(output)]
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(len(json.loads(output.read_text())["groups"]), 20)
            with (output.parent/"comparison.csv").open() as stream:
                records = list(csv.DictReader(stream))
            matched = [r for r in records if r["status"] == "matched"]
            self.assertEqual(len(matched), 10)
            self.assertTrue(all(float(r["delta_pc"]) == 0. for r in matched))
            with reference.open("a") as stream:
                stream.write("0,anonymous,2,1,0,0\n")
            with self.assertRaises(ValueError):
                noise.read_reference(reference)

    def test_color_count_validation(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as temp:
            path = Path(temp)/"ref.csv"
            path.write_text(",".join(noise.FIELDS)+"\n0,p,1,1,0,0\n")
            with self.assertRaises(ValueError):
                noise.read_reference(path)


if __name__ == "__main__":
    unittest.main()
