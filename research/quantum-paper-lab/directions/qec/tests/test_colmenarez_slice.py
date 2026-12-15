"""Offline tests: reused old counts are explicitly marked, never new sampling."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import colmenarez_slice as slice_
import colmenarez_plus as plus


def fixture():
    old = json.loads((plus.DEFAULT_SOURCE / "sampled.json").read_text())
    data = copy.deepcopy(old)
    data["points"] = [r for r in data["points"] if r["index"] == 5]
    data.update(seed_base=slice_.SEED_BASE, workers=4, shots=150000000,
                fixture_only=True)
    for r in data["points"]:
        r["seed"] = slice_.SEED_BASE + slice_.ORDINAL[plus.keyof(r)]
    return data


class SliceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR"))
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.data = fixture()
        self.sampled = self.root / "sampled.json"
        self.save()

    def save(self):
        self.sampled.write_text(json.dumps(self.data))

    def test_analysis_counts_and_preserved_old_decisions(self):
        metrics, rows = slice_.analyze(self.sampled, plus.DEFAULT_SOURCE)
        self.assertFalse(metrics["paper_reproduced"])
        self.assertTrue(metrics["fixture_only"])
        self.assertEqual(len(rows), 90)
        self.assertEqual(metrics["summary"]["new"]["shots"], 150000000)
        self.assertEqual(metrics["summary"]["combined"]["shots"], 300000000)
        self.assertEqual({(r["scheme"], r["d"]) for r in metrics["old_outside_points"]},
                         {("ME", 11), ("UE", 3)})
        for r in rows:
            if r["sample"] == "combined":
                self.assertEqual(r["shots"], 10000000)
                self.assertAlmostEqual(r["pL"], r["errors"] / r["shots"])
                if "figure" in r:
                    self.assertEqual(r["limit"], plus.tolerance(r["figure"], r["half_bar"], 10000000))
        self.assertEqual(len({plus.keyof(r) for r in rows}), 30)

    def test_all_grid_reuses_first_thirty_once(self):
        initial = json.loads((slice_.DEFAULT_SOURCE/"sampled.json").read_text())
        full = slice_.DEFAULT_SOURCE/"full"/"sampled.json"
        metrics, rows = slice_.analyze(full, plus.DEFAULT_SOURCE, plus.GRID)
        self.assertFalse(metrics["fixture_only"])
        new = {plus.keyof(r): r for r in rows if r["sample"] == "new"}
        self.assertEqual(set(new), plus.GRID)
        self.assertEqual(len(rows), 1350)
        self.assertEqual(metrics["summary"]["new"]["shots"], 1410000000)
        self.assertEqual(metrics["summary"]["combined"]["shots"], 2820000000)
        self.assertEqual(metrics["summary"]["new"]["readable"], 362)
        self.assertEqual(sum(p["paired"] for p in metrics["summary"]["new"]["panels"]), 234)
        for r in initial["points"]:
            x = new[plus.keyof(r)]
            self.assertEqual(r, {k:x[k] for k in r})

    def test_full_mode_refuses_synthetic_sample(self):
        fake_fig = types.SimpleNamespace(inspect=lambda c, i: None)
        with patch.dict(sys.modules, stim=types.SimpleNamespace(), colmenarez_fig5=fake_fig), \
             patch.object(plus, "load_circuits", return_value={}):
            with self.assertRaisesRegex(ValueError, "actual matching"):
                slice_.run_sampling(Path("unused"), 4, self.sampled)

    def test_invalid_inputs(self):
        def duplicate(d): d["points"].append(copy.deepcopy(d["points"][0]))
        def missing(d): d["points"].pop()
        changes = [
            duplicate, missing,
            lambda d: d.update(archive_sha256="wrong"),
            lambda d: d.update(seed_base=plus.SEED_BASE),
            lambda d: d.update(shots=1),
            lambda d: d.update(batch=1),
            lambda d: d.update(workers=0),
            lambda d: d["points"][0].update(index=4),
            lambda d: d["points"][0].update(p=0.01),
            lambda d: d["points"][0].update(p=None),
            lambda d: d["points"][0].update(seed=slice_.SEED_BASE),
            lambda d: d["points"][0].update(shots=1000000),
            lambda d: d["points"][0].update(errors=-1),
            lambda d: d["points"][0].update(errors=True),
            lambda d: d["points"][0].update(pL=float("nan")),
            lambda d: d["points"][0].update(pL=0.5),
            lambda d: d["points"][0].update(cx=-1),
        ]
        for change in changes:
            with self.subTest(change=change):
                data = copy.deepcopy(self.data)
                change(data)
                with self.assertRaises(ValueError):
                    slice_.validate(data, data["points"], slice_.SEED_BASE, slice_.GRID)

    def test_old_input_validation_and_missing_reference(self):
        old_dir = self.root/"old"
        old_dir.mkdir()
        old = json.loads((plus.DEFAULT_SOURCE/"sampled.json").read_text())
        old["points"][0]["seed"] += 1
        (old_dir/"sampled.json").write_text(json.dumps(old))
        with self.assertRaises(ValueError):
            slice_.analyze(self.sampled, old_dir)
        with patch.object(plus, "load_reference", return_value={}):
            metrics, rows = slice_.analyze(self.sampled, plus.DEFAULT_SOURCE)
        self.assertEqual(metrics["summary"]["new"]["readable"], 0)
        self.assertTrue(all("figure" not in r and "outside" not in r for r in rows))

    def test_cli_deterministic_and_no_overwrite(self):
        output = self.root/"out"/"metrics.json"
        command = [sys.executable, "-B", str(plus.ROOT/"scripts/colmenarez_slice.py"),
                   "--sampled", str(self.sampled), "--output", str(output)]
        subprocess.run(command, check=True, capture_output=True)
        first = (output.read_bytes(), output.with_name("comparison.csv").read_bytes())
        subprocess.run(command, check=True, capture_output=True)
        self.assertEqual(first, (output.read_bytes(), output.with_name("comparison.csv").read_bytes()))
        existing = output.parent/"sampled.json"
        existing.write_text("do not overwrite")
        with self.assertRaises(FileExistsError):
            slice_.main(["--sample", "--output", str(output)])
        self.assertEqual(existing.read_text(), "do not overwrite")
        with self.assertRaises(SystemExit):
            slice_.main(["--workers", "0", "--output", str(output)])

    def test_sampling_jobs_global_ordinals_and_defaults(self):
        jobs_seen = []
        class Pool:
            def __init__(self, workers):
                self.workers = workers
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def map(self, fn, jobs):
                jobs_seen.extend(jobs)
                return [dict(next(r for r in self_data["points"] if plus.keyof(r) == k))
                        for k, text, seed in jobs]
        self_data = self.data
        items = {k: "mock circuit" for k in plus.GRID}
        fake_stim = types.SimpleNamespace(Circuit=lambda text: text)
        fake_fig = types.SimpleNamespace(inspect=lambda c, i: None)
        with patch.dict(sys.modules, stim=fake_stim, colmenarez_fig5=fake_fig), \
             patch.object(plus, "load_circuits", return_value=items), \
             patch("concurrent.futures.ProcessPoolExecutor", Pool):
            data = slice_.run_sampling(Path("unused"), 4)
        self.assertEqual(len(jobs_seen), 30)
        self.assertEqual(data["shots"], 150000000)
        self.assertTrue(all(k[-1] == 5 and seed == slice_.SEED_BASE + slice_.ORDINAL[k]
                            for k, text, seed in jobs_seen))
        self.assertEqual(data["workers"], 4)
        self.assertNotIn("fixture_only", data)


if __name__ == "__main__":
    unittest.main()
