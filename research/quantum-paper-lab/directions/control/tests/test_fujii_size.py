"""Offline statistics/CLI tests plus optional NumPy/SciPy dynamics checks."""
import copy
import csv
import importlib.util
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fujii_size as size


def fixture():
    middle = size.middle_trials()
    trials = []
    for n in size.SIZES:
        current = copy.deepcopy(middle)
        for trial in current:
            trial["n"] = n
            trial["couplings"] = [0.] * (n*(n-1)//2)
            if n != 5:
                trial.pop("source")
        trials.extend(middle if n == 5 else current)
    return {"protocol": size.PROTOCOL, "trials": trials}


def reference_for(data):
    values = {}
    for trial in data["trials"]:
        for row in trial["rows"]:
            for v in size.VS:
                for task in size.TASKS:
                    key = task, row["tau"], v, trial["n"]
                    values.setdefault(key, []).append(row["V%d" % v][task]["total"])
    return {key: (sum(xs)/20, 0.) for key, xs in values.items()}


def write_reference(path, reference):
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["task", "tau", "v", "n", "paper", "sd"])
        for key, pair in sorted(reference.items()):
            writer.writerow([*key, *pair])


class OfflineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = fixture()
        cls.reference = reference_for(cls.data)

    def test_real_middle_archive(self):
        trials = size.middle_trials()
        self.assertEqual(len(trials), 20)
        self.assertEqual(len(trials[0]["rows"]), 8)
        self.assertEqual(trials[0]["rows"][0]["tau"], 1)
        # Actual N5 data, independently recompute mean/sample SD.
        xs = [t["rows"][0]["V1"]["STM"]["total"] for t in trials]
        m = math.fsum(xs)/20
        sd = math.sqrt(math.fsum((x-m)**2 for x in xs)/19)
        metrics, _ = size.compare(self.data, self.reference)
        point = next(r for r in metrics["points"]
                     if (r["task"], r["tau"], r["v"], r["n"]) == ("STM", 1, 1, 5))
        self.assertAlmostEqual(point["local"], m)
        self.assertAlmostEqual(point["local_sd"], sd)
        self.assertAlmostEqual(point["limit"], 3*sd/math.sqrt(20)+.02)
        self.assertAlmostEqual(m, 4.721696759301711, places=3)

    def test_grid_and_curve_grouping(self):
        metrics, rows = size.compare(self.data, self.reference)
        self.assertEqual(len(rows), 576)
        self.assertEqual(len(metrics["curves"]), 96)
        self.assertTrue(all(c["passed"] for c in metrics["curves"]))
        self.assertEqual(len(metrics["pc_without_d0_supplement_only"]), 288)
        self.assertFalse(metrics["paper_reproduced"])

    def test_combined_sd_clipped_and_rmse(self):
        reference = dict(self.reference)
        reference["STM", 1, 1, 2] = (None, None)
        metrics, _ = size.compare(self.data, reference)
        curve = next(c for c in metrics["curves"]
                     if (c["task"], c["tau"], c["v"]) == ("STM", 1, 1))
        self.assertFalse(curve["passed"])
        self.assertEqual(curve["visible"], 5)
        # Large paper SD allows every point, but cannot waive the RMSE cap.
        reference = {k: (p+2 if k[0] == "STM" else p, 100)
                     for k, (p, _) in self.reference.items()}
        metrics, rows = size.compare(self.data, reference)
        self.assertTrue(all(r["within_limit"] for r in rows))
        self.assertFalse(any(c["passed"] for c in metrics["curves"] if c["task"] == "STM"))
        point = rows[0]
        self.assertAlmostEqual(point["limit"],
                               3*math.hypot(100, point["local_sd"])/math.sqrt(20)+.005)

    def test_all_clipped(self):
        metrics, _ = size.compare(self.data, {k: (None, None) for k in self.reference})
        self.assertTrue(all(c["rmse"] is None and not c["passed"] for c in metrics["curves"]))

    def test_archive_rejects_duplicates_missing_nonfinite_and_n5_changes(self):
        for change in ("duplicate", "missing", "nonfinite", "n5"):
            data = copy.deepcopy(self.data)
            if change == "duplicate":
                data["trials"].append(data["trials"][0])
            elif change == "missing":
                data["trials"][0]["rows"].pop()
            elif change == "nonfinite":
                data["trials"][0]["rows"][0]["V1"]["STM"]["total"] = float("nan")
            else:
                next(t for t in data["trials"] if t["n"] == 5)["rows"][0]["V1"]["STM"]["total"] += 1
            with self.subTest(change=change), self.assertRaises(ValueError):
                size.compare(data, self.reference)

    def test_reference_and_cli_offline(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            reference = directory/"reference.csv"
            trials = directory/"trials.json"
            output = directory/"out/metrics.json"
            write_reference(reference, self.reference)
            self.assertEqual(size.load_reference(reference), self.reference)
            trials.write_text(json.dumps(self.data))
            with patch.object(size, "simulate", side_effect=AssertionError("must not simulate")):
                self.assertEqual(size.main(["--reference", str(reference), "--trials", str(trials),
                                            "--output", str(output)]), 0)
            self.assertEqual(len(json.loads(output.read_text())["curves"]), 96)
            with output.with_name("comparison.csv").open() as stream:
                self.assertEqual(len(list(csv.DictReader(stream))), 576)
            reference.write_text(reference.read_text()+reference.read_text().splitlines()[1]+"\n")
            with self.assertRaises(ValueError):
                size.load_reference(reference)

    def test_invalid_reference(self):
        for pair in ((None, 1), (float("nan"), 0), (1, -1)):
            ref = dict(self.reference)
            ref["STM", 1, 1, 2] = pair
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory)/"ref.csv"
                write_reference(path, ref)
                with self.assertRaises(ValueError):
                    size.load_reference(path)

    def test_n5_never_simulated_and_worker_bound(self):
        with self.assertRaises(ValueError):
            size.simulate_instance((5, 0))
        with self.assertRaises(ValueError):
            size.simulate(".", 5)

    def test_cache_reuse_no_simulation(self):
        with tempfile.TemporaryDirectory() as directory:
            for n in size.SIZES:
                current = [t for t in self.data["trials"] if t["n"] == n]
                size.save_json(Path(directory)/("trials-N%d.json" % n),
                               {"protocol": size.PROTOCOL, "trials": current})
            with patch.object(size, "simulate_instance", side_effect=AssertionError("cached")):
                data = size.simulate(directory, 1)
            self.assertEqual(data, self.data)


NUMERIC = all(importlib.util.find_spec(name) is not None for name in ("numpy", "scipy"))


@unittest.skipUnless(NUMERIC, "NumPy/SciPy unavailable; offline tests still run")
class DynamicsTests(unittest.TestCase):
    def test_variable_size_direct_and_shared_nodes(self):
        import numpy as np
        for n in (2, 3, 5, 7):
            matrix, _ = size.hamiltonian(n, np.random.default_rng(4))
            self.assertLess(size.direct_check(matrix, 2, nodes=5), 1e-11)
        matrix, _ = size.hamiltonian(3, np.random.default_rng(5))
        bits = np.array([0, 1, 0, 1, 1, 0])
        shared, _ = size.features(matrix, bits, 0, 4, 50, chunk=2)
        for v in size.VS:
            direct, _ = size.features(matrix, bits, 0, 4, v)
            np.testing.assert_allclose(shared[:, 50//v-1::50//v], direct, atol=1e-12)

    def test_n5_exact_hamiltonian_seed_and_features(self):
        import numpy as np
        from fujii_reservoir_capacity import hamiltonian, features
        seed = np.random.SeedSequence([size.SEED, 3]).spawn(2)[0]
        matrix, couplings = size.hamiltonian(5, np.random.default_rng(seed))
        old, old_couplings = hamiltonian(np.random.default_rng(seed), False)
        np.testing.assert_array_equal(matrix, old)
        self.assertEqual(couplings, old_couplings)
        bits = np.array([0, 1, 1, 0, 1, 0, 0, 1])
        got, _ = size.features(matrix, bits, 2, 2)
        expected, _ = features(old, bits, 2, False, 2, 50)
        np.testing.assert_allclose(got, expected, atol=1e-12)


if __name__ == "__main__":
    unittest.main()
