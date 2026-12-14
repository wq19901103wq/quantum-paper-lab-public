"""Checks for the Fig. 6 open-chain comparison (scripts/fujii_chain.py).

The reference/comparison/CSV helpers are tested with only the standard library;
the NumPy/SciPy small-scale model tests are skipped when those libraries (or the
SciPy-dependent fujii modules) are unavailable, so this file runs with
``python3 -B`` in an environment that only guarantees the standard library.
"""
import csv
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

try:
    import numpy as np
except ImportError:  # pragma: no cover
    np = None

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import fujii_chain as fc


def full_reference():
    """An 84-combination reference dict with simple numeric values."""
    ref = {}
    for task in fc.TASKS:
        for tau in fc.TAUS:
            for v in fc.VIRTUAL_NODES:
                ref[(task, tau, v)] = {
                    "task": task, "tau": tau, "v": v,
                    "paper": 12.0 if task == "STM" else 2.5,
                    "paper_sd": 1.0 if task == "STM" else 0.2,
                }
    return ref


def local_from_reference(reference, shift=0.1):
    """Synthetic per-instance aggregates: mean = paper + shift, sd = paper_sd."""
    local = {}
    for (task, tau, v), ref in reference.items():
        loc = ref["paper"] + shift
        sd = ref["paper_sd"]
        local.setdefault(task, {}).setdefault(str(v), {})[str(tau)] = {
            "mean": loc, "sd": sd, "per_instance": [loc] * fc.N_INSTANCES}
    return local


def write_reference_csv(path, reference):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh, fieldnames=["task", "tau", "v", "paper", "paper_sd"],
            lineterminator="\n")
        writer.writeheader()
        for key in sorted(reference, key=lambda k: (k[0], k[2], k[1])):
            ref = reference[key]
            writer.writerow({"task": ref["task"], "tau": ref["tau"],
                             "v": ref["v"], "paper": ref["paper"],
                             "paper_sd": ref["paper_sd"]})


class ReferenceValidationTest(unittest.TestCase):
    def test_expected_combinations_count(self):
        expected = fc.expected_combinations()
        self.assertEqual(len(expected), 2 * len(fc.VIRTUAL_NODES) * len(fc.TAUS))
        self.assertEqual(len(expected), 84)

    def test_full_reference_passes(self):
        self.assertTrue(fc.validate_reference(full_reference()))

    def test_missing_combination_raises(self):
        ref = full_reference()
        ref.pop(next(iter(ref)))
        with self.assertRaises(ValueError) as ctx:
            fc.validate_reference(ref)
        self.assertIn("missing", str(ctx.exception))

    def test_extra_combination_raises(self):
        ref = full_reference()
        ref[("STM", 255.0, 99)] = {"task": "STM", "tau": 255.0, "v": 99,
                                   "paper": 1.0, "paper_sd": 0.1}
        with self.assertRaises(ValueError) as ctx:
            fc.validate_reference(ref)
        self.assertIn("unexpected", str(ctx.exception))

    def test_load_reference_round_trip(self):
        ref = full_reference()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "reference.csv"
            write_reference_csv(path, ref)
            loaded = fc.load_reference(path)
        self.assertEqual(set(loaded), set(ref))
        for key, value in loaded.items():
            self.assertEqual(value["task"], ref[key]["task"])
            self.assertAlmostEqual(value["paper"], ref[key]["paper"])
            self.assertAlmostEqual(value["paper_sd"], ref[key]["paper_sd"])
        fc.validate_reference(loaded)

    def test_load_reference_rejects_bad_header(self):
        ref = full_reference()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "reference.csv"
            write_reference_csv(path, ref)
            path.write_text("task,tau,v,paper\n" + path.read_text().split("\n", 1)[1])
            with self.assertRaises(ValueError) as ctx:
                fc.load_reference(path)
            self.assertIn("header", str(ctx.exception))

    def test_load_reference_rejects_nan_and_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "reference.csv"
            path.write_text("task,tau,v,paper,paper_sd\n"
                            "STM,1,1,1.0,NaN\n",
                            encoding="utf-8")
            with self.assertRaises(ValueError) as ctx:
                fc.load_reference(path)
            self.assertIn("non-finite", str(ctx.exception))

            path.write_text("task,tau,v,paper,paper_sd\n"
                            "STM,1,1,1.0,0.1\n"
                            "STM,1,1,1.5,0.2\n",
                            encoding="utf-8")
            with self.assertRaises(ValueError) as ctx:
                fc.load_reference(path)
            self.assertIn("duplicate", str(ctx.exception))


class ComparisonStatisticsTest(unittest.TestCase):
    def test_evaluate_point_formula(self):
        # STM: allowance 0.02; paper_sd=1, local_sd=1, n=20.
        delta, limit, within = fc.evaluate_point(
            11.0, 1.0, 10.0, 1.0, "STM", n_instances=20)
        self.assertAlmostEqual(delta, 1.0)
        expected = 3.0 * math.hypot(1.0, 1.0) / math.sqrt(20) + fc.READING_ALLOWANCE["STM"]
        self.assertAlmostEqual(limit, expected)
        self.assertFalse(within)
        # Identical values -> tiny delta, zero limit still catches exact mean.
        delta, limit, within = fc.evaluate_point(10.0, 0.0, 10.0, 0.0, "PC")
        self.assertAlmostEqual(delta, 0.0)
        self.assertAlmostEqual(limit, fc.READING_ALLOWANCE["PC"])
        self.assertTrue(within)

    def test_clipped_reference_not_zero(self):
        ref = fc.load_reference(ROOT / "results/fujii-chain-20261215/reference.csv")
        self.assertEqual({k for k, v in ref.items() if v["paper"] is None}, fc.CLIPPED)
        self.assertLess(ref["PC", 1, 50]["paper"], 0)
        local = local_from_reference(full_reference())
        rows = fc.build_comparison_rows(local, ref)
        for row in rows:
            self.assertEqual(row["delta"] is None, row["paper"] is None)
            if row["delta"] is not None:
                row.update(delta=0., within_limit=True)
        pc = fc.summarize_curves(rows)["PC"]
        self.assertEqual((pc["points_within"], pc["curves_passed"]), (38, 5))
        self.assertFalse(pc["curves"]["2"]["passed"])
        self.assertFalse(pc["curves"]["64"]["passed"])

    def test_line_rmse(self):
        self.assertAlmostEqual(fc.line_rmse([3.0, -4.0]), 5.0 / math.sqrt(2))
        with self.assertRaises(ValueError):
            fc.line_rmse([])

    def test_aggregate_local_and_build_rows(self):
        ref = full_reference()
        # Fabricate "trials" so the per-instance totals reproduce local_from_reference.
        trials = []
        for index in range(fc.N_INSTANCES):
            rows = []
            for tau in fc.TAUS:
                row = {"tau": tau, "trace_error": 1e-16}
                for v in fc.VIRTUAL_NODES:
                    row["V%d" % v] = {
                        "rank": fc.N_QUBITS * v,
                        "STM": {"total": ref[("STM", tau, v)]["paper"] + 0.1},
                        "PC": {"total": ref[("PC", tau, v)]["paper"] + 0.1},
                    }
                rows.append(row)
            trials.append({"index": index, "couplings": [0.1] * 4, "rows": rows})
        local = fc.aggregate_local(trials)
        expected = local_from_reference(ref, shift=0.1)
        for task in fc.TASKS:
            for v in fc.VIRTUAL_NODES:
                for tau in fc.TAUS:
                    self.assertAlmostEqual(
                        local[task][str(v)][str(tau)]["mean"],
                        expected[task][str(v)][str(tau)]["mean"])
                    self.assertAlmostEqual(
                        local[task][str(v)][str(tau)]["sd"], 0.0)
        rows = fc.build_comparison_rows(local, ref)
        self.assertEqual(len(rows), 84)
        first = rows[0]
        self.assertEqual(first["task"], "STM")
        self.assertEqual(first["v"], 1)
        self.assertAlmostEqual(first["delta"], 0.1)

    def test_summarize_curves_pass_counts(self):
        ref = full_reference()
        local = local_from_reference(ref, shift=0.0)  # within limits
        rows = fc.build_comparison_rows(local, ref)
        summary = fc.summarize_curves(rows)
        for task in fc.TASKS:
            self.assertEqual(summary[task]["total_points"], 42)
            self.assertEqual(summary[task]["points_within"], 42)
            self.assertEqual(summary[task]["curves_passed"], 7)
            self.assertLessEqual(summary[task]["curves"][str(1)]["rmse"],
                                 fc.RMSE_LIMITS[task])
        # A large systematic shift makes every RMSE fail but keeps within_limit
        # driven by the combined-SE term instead of the point rule alone.
        local2 = local_from_reference(ref, shift=20.0)
        rows2 = fc.build_comparison_rows(local2, ref)
        summary2 = fc.summarize_curves(rows2)
        self.assertEqual(summary2["STM"]["curves_passed"], 0)
        self.assertEqual(summary2["PC"]["curves_passed"], 0)


class OutputTest(unittest.TestCase):
    def test_metrics_and_csv_utf8_lf_no_nan(self):
        ref = full_reference()
        local = local_from_reference(ref, shift=0.0)
        rows = fc.build_comparison_rows(local, ref)
        summaries = fc.summarize_curves(rows)
        physical = {"max_trace_error": 1e-16,
                    "index0_full_density_max_abs_error_per_tau":
                        {str(tau): 1e-15 for tau in fc.TAUS}}
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "metrics.json"
            trials = {"base_seed": fc.SEED, "n_instances": fc.N_INSTANCES,
                      "workers": 1, "trials": []}
            # Reconstruct trials from local for a self-contained metrics object.
            trials_list = []
            for index in range(fc.N_INSTANCES):
                rows_list = []
                for tau in fc.TAUS:
                    row = {"tau": tau, "trace_error": 1e-16}
                    for v in fc.VIRTUAL_NODES:
                        row["V%d" % v] = {
                            "rank": fc.N_QUBITS * v,
                            "STM": {"total": local["STM"][str(v)][str(tau)]["mean"]},
                            "PC": {"total": local["PC"][str(v)][str(tau)]["mean"]},
                        }
                    rows_list.append(row)
                trials_list.append({"index": index, "couplings": [0.1] * 4,
                                    "rows": rows_list})
            trials["trials"] = trials_list
            metrics = fc.build_metrics(trials, local, rows, summaries, physical,
                                       ref, Path("reference.csv"))
            csv_path = fc.write_outputs(metrics, rows, out)
            self.assertTrue(out.is_file())
            self.assertTrue(csv_path.is_file())

            text = csv_path.read_text(encoding="utf-8")
            self.assertNotIn("\r\n", text)
            self.assertTrue(text.startswith("task,tau,v,paper,paper_sd,local,"
                                            "local_sd,delta,limit,within_limit\n"))
            with open(csv_path, newline="", encoding="utf-8") as fh:
                reader = csv.DictReader(fh)
                lines = list(reader)
            self.assertEqual(len(lines), 84)
            for line in lines:
                for name in ("paper", "local", "delta", "limit"):
                    self.assertTrue(math.isfinite(float(line[name])))
                self.assertIn(line["within_limit"], ("True", "False"))
            loaded = json.loads(out.read_text(encoding="utf-8"))
            self.assertFalse(loaded["paper_reproduced"])
            self.assertEqual(loaded["reference"]["rows_loaded"], 84)
            self.assertNotIn("NaN", out.read_text(encoding="utf-8"))


@unittest.skipUnless(np is not None, "NumPy not installed")
class NumpyModelTest(unittest.TestCase):
    def setUp(self):
        try:
            from fujii_reservoir_capacity import direct_check, targets  # noqa: F401
        except Exception as exc:  # pragma: no cover
            self.skipTest("SciPy-dependent fujii modules unavailable: %s" % exc)

    def test_chain_hamiltonian_four_edges_in_range(self):
        matrix, couplings = fc.chain_hamiltonian(np.random.default_rng(42))
        self.assertEqual(len(couplings), 4)
        self.assertTrue(all(-0.5 <= c <= 0.5 for c in couplings))
        self.assertEqual(matrix.shape, (32, 32))
        np.testing.assert_allclose(matrix, matrix.conj().T, rtol=0, atol=1e-12)

    def test_chain_hamiltonian_matches_manual(self):
        rng = np.random.default_rng(5)
        matrix, couplings = fc.chain_hamiltonian(rng)
        rng2 = np.random.default_rng(5)
        expected_couplings = [rng2.uniform(-0.5, 0.5) for _ in range(4)]
        np.testing.assert_allclose(couplings, expected_couplings)
        basis = np.arange(32)
        p_zero = ((basis[:, None] & (1 << np.arange(4, -1, -1))) == 0).astype(float)
        diag = 0.5 * (2.0 * p_zero - 1.0).sum(axis=1)
        expected = np.diag(diag).copy()
        for (i, j), coupling in zip(fc.EDGES, expected_couplings):
            mask = (1 << (4 - i)) | (1 << (4 - j))
            expected[basis, basis ^ mask] += coupling
        np.testing.assert_allclose(matrix, expected, rtol=0, atol=1e-12)

    def test_chain_direct_verification(self):
        from fujii_reservoir_capacity import direct_check
        matrix, _ = fc.chain_hamiltonian(np.random.default_rng(7))
        for tau in fc.TAUS:
            error = direct_check(matrix, False, tau, fc.N_SUBSTEPS_FEATURES)
            self.assertLess(error, 1e-11)

    def test_targets_output_shape(self):
        from fujii_reservoir_capacity import targets
        bits = np.random.default_rng(3).integers(2, size=fc.TOTAL, dtype=np.int64)
        output = targets(bits, fc.DELAYS)
        self.assertEqual(output.shape, (fc.TEST + fc.TRAIN, 2 * 501))

    def test_scores_on_fixed_readings(self):
        from fujii_middle import scores
        from fujii_reservoir_capacity import targets
        rng = np.random.default_rng(9)
        bits = rng.integers(2, size=fc.TOTAL, dtype=np.int64)
        output = targets(bits, fc.DELAYS)
        # A single constant reading gives zero test R² after centring; the
        # background at d=500 is subtracted, so the total is a small negative.
        readings = rng.normal(size=(len(output), fc.N_QUBITS))
        value = scores(readings, output)
        self.assertIn("rank", value)
        self.assertIn("total", value["STM"])
        self.assertIn("total", value["PC"])


if __name__ == "__main__":
    unittest.main()
