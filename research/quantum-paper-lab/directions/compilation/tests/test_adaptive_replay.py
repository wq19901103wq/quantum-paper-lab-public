"""Unit tests for the offline replay script scripts/adaptive_replay.py.

Uses the Python 3.11 standard library only and builds small self-contained
synthetic archives, so the tests do not depend on the 30 MB archived result.
"""

import json
import statistics
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import adaptive_replay as replay

ACTION_NAMES = [
    "RebaseKAKDecomposition", "RebaseCliffordResynthesis",
    "RebaseCliffordSimp", "RebaseZXGraphlikeOptimisation",
    "RebasePauliSimp", "RebaseThreeQubitSquash", "DoNothing",
]
KA, PA = ACTION_NAMES[0], ACTION_NAMES[4]

METHODS = ["ppo_trained_7", "ppo_trained_43", "ppo_trained_19",
           "default_2", "full_peephole", "greedy_depth1"]


def _cmd(op, qubits, params=("0.5",)):
    """One pytket-style native command."""
    return {"args": [["q", [q]] for q in qubits],
            "op": {"params": list(params), "type": op}}


def make_circuit(cid, split, seed, n_qubits, zz, rz, ph):
    """A rebased native input circuit with explicit gate counts."""
    commands = []
    for j in range(rz):
        commands.append(_cmd("Rz", (j % n_qubits,)))
    for j in range(ph):
        commands.append(_cmd("PhasedX", (j % n_qubits,), ("0.5", "0.5")))
    for j in range(zz):
        commands.append(_cmd("ZZPhase", (j % n_qubits, (j + 1) % n_qubits)))
    return {"id": cid, "split": split, "seed": seed, "n_qubits": n_qubits,
            "input_rebase_error": 1e-16, "circuit": {"commands": commands}}


def output_circuit(zz_out):
    return {"commands": [_cmd("ZZPhase", (j % 3, (j + 1) % 3)) for j in range(zz_out)]}


def make_record(cid, split, method, before, after, actions, stop_reason):
    return {"circuit_id": cid, "split": split, "method": method,
            "gates_before": before, "gates_after": after,
            "fraction_removed": replay.fraction(before, after),
            "seconds": 0.0, "max_unitary_error": 1e-15,
            "actions": actions, "stop_reason": stop_reason,
            "output_circuit": output_circuit(after)}


def _summary(records):
    out = []
    groups = {}
    for r in records:
        groups.setdefault((r["split"], r["method"]), []).append(r)
    for (split, method), rows in sorted(groups.items()):
        fr = [r["fraction_removed"] for r in rows if r["fraction_removed"] is not None]
        out.append({"split": split, "method": method, "count": len(rows),
                    "mean_fraction_removed": statistics.mean(fr) if fr else None,
                    "median_fraction_removed": statistics.median(fr) if fr else None,
                    "regressions": sum(r["gates_after"] > r["gates_before"] for r in rows),
                    "median_seconds": 0.0, "total_seconds": 0.0,
                    "max_unitary_error": 0.0, "actions": {}})
    return out


def build_synthetic(directory):
    """Write a small but fully schema-consistent archive into `directory`."""
    circuits = []
    for i in range(2):
        circuits.append(make_circuit(f"train-{i:03d}", "train", i, 3, 2, 2, 2))

    split_after = {}
    for i in range(16):
        nq = 3 + i % 2
        zz = 8 + (i % 3) * 4
        rz = 6 if i < 4 else 24
        cid = f"validation-{i:03d}"
        circuits.append(make_circuit(cid, "validation", 100 + i, nq, zz, rz, 10 + i))
        kf, pf = (0.5, 0.75) if i < 4 else (0.8, 0.4)
        split_after[cid] = (zz, int(round(zz * (1 - kf))), int(round(zz * (1 - pf))))
    test_after = {}
    for i in range(4):
        cid = f"test-{i:03d}"
        circuits.append(make_circuit(cid, "test", 200 + i, 3, 12, 4 if i == 0 else 30, 8))
        kf, pf = (0.4, 0.8) if i == 0 else (0.7, 0.3)
        test_after[cid] = (12, int(round(12 * (1 - kf))), int(round(12 * (1 - pf))))
    ood_after = {}
    for i in range(2):
        cid = f"ood-{i:03d}"
        circuits.append(make_circuit(cid, "ood", 300 + i, 5, 18, 20 + i, 20))
        age, ape = int(round(18 * .4)), int(round(18 * .8))
        ood_after[cid] = (18, age, ape)
    circuits.append({"id": "edge-zero", "split": "edge", "seed": None, "n_qubits": 2,
                     "input_rebase_error": 1e-16, "circuit": {"commands": []}})

    records = []
    for split, table in (("validation", split_after), ("test", test_after),
                         ("ood", ood_after)):
        for cid, (before, k_after, p_after) in table.items():
            for method in METHODS:
                if method in ("ppo_trained_7", "ppo_trained_43"):
                    after, actions, stop = k_after, [KA] * 2, "patience"
                elif method == "ppo_trained_19":
                    after, actions, stop = p_after, [PA] * 2, "patience"
                elif method == "default_2":
                    after, actions, stop = k_after, ["default_2"], "fixed_pass"
                elif method == "full_peephole":
                    after, actions, stop = k_after, ["full_peephole"], "fixed_pass"
                else:  # greedy_depth1
                    after, actions, stop = k_after, [KA], "search_depth"
                records.append(make_record(cid, split, method, before, after, actions, stop))
    for method in METHODS:
        records.append(make_record("edge-zero", "edge", method, 0, 0, [], "zero_gates"))

    metrics = {"scope": "synthetic", "paper_reproduced": False, "config": {},
               "action_names": ACTION_NAMES, "training": [],
               "summary": _summary(records), "records": records}
    directory = Path(directory)
    (directory / "circuits.json").write_text(json.dumps(circuits), encoding="utf-8")
    (directory / "metrics.json").write_text(json.dumps(metrics), encoding="utf-8")
    return directory


class FractionTests(unittest.TestCase):
    def test_zero_denominator_is_null(self):
        self.assertIsNone(replay.fraction(0, 0))
        self.assertIsNone(replay.fraction(0, 5))

    def test_formula(self):
        self.assertEqual(replay.fraction(12, 6), 0.5)
        self.assertEqual(replay.fraction(12, 15), -0.25)


class FeatureTests(unittest.TestCase):
    def test_counts_and_width(self):
        circuit = make_circuit("c", "validation", 1, 4, zz=5, rz=7, ph=3)
        features = replay.circuit_features(circuit)
        self.assertEqual(features["n_qubits"], 4)
        self.assertEqual(features["gates_before"], 5)
        self.assertEqual(features["rz_count"], 7)
        self.assertEqual(features["phasedx_count"], 3)
        self.assertEqual(features["total_gates"], 15)
        self.assertEqual(features["_max_qubit_index"], 3)

    def test_features_refuse_non_native_op(self):
        circuit = make_circuit("c", "test", 0, 2, zz=0, rz=0, ph=0)
        circuit["circuit"]["commands"].append(_cmd("CX", (0, 1)))
        with self.assertRaises(ValueError):
            replay.circuit_features(circuit)

    def test_count_zz_output(self):
        self.assertEqual(replay.count_zz_in_output(output_circuit(6)), 6)
        self.assertEqual(replay.count_zz_in_output({"commands": []}), 0)


class RuleTests(unittest.TestCase):
    def _items(self, rows):
        items = []
        for i, (rz, k, p) in enumerate(rows):
            items.append({"circuit_id": f"validation-{i:03d}", "split": "validation",
                          "features": {"n_qubits": 3, "gates_before": 8, "rz_count": rz,
                                       "phasedx_count": 4, "total_gates": 20},
                          "k": k, "p": p})
        return items

    def test_fit_picks_correct_stump(self):
        # Pauli strictly better when rz_count low; KAK better when high.
        rows = [(4, 0.4, 0.8), (5, 0.5, 0.9), (20, 0.9, 0.2), (21, 0.8, 0.1)]
        rule = replay.fit_rule(self._items(rows))
        self.assertEqual(rule["feature"], "rz_count")
        self.assertEqual(rule["threshold"], 5)
        self.assertEqual(rule["kak_when"], "gt")
        self.assertAlmostEqual(rule["mean"], statistics.mean([0.8, 0.9, 0.9, 0.8]))

    def test_fit_is_deterministic(self):
        items = self._items([(4, 0.4, 0.8), (5, 0.5, 0.9), (20, 0.9, 0.2), (21, 0.8, 0.1)])
        self.assertEqual(replay.fit_rule(items), replay.fit_rule(items))

    def test_fit_rejects_test_leakage(self):
        items = self._items([(4, 0.4, 0.8), (5, 0.5, 0.9)])
        items[1]["split"] = "test"
        with self.assertRaises(RuntimeError):
            replay.fit_rule(items)

    def test_duplicate_id_cannot_hide_a_test_item(self):
        items = self._items([(1, 0.1, 0.2)])
        with self.assertRaises(RuntimeError):
            replay.fit_rule(items + [dict(items[0], split="test")])

    def test_apply_rule(self):
        rule = {"feature": "rz_count", "threshold": 5, "kak_when": "gt"}
        self.assertEqual(replay._decide(rule, {"rz_count": 8}), "KAK")
        self.assertEqual(replay._decide(rule, {"rz_count": 4}), "Pauli")
        rule_le = {"feature": "rz_count", "threshold": 5, "kak_when": "le"}
        self.assertEqual(replay._decide(rule_le, {"rz_count": 5}), "KAK")
        self.assertEqual(replay._decide(rule_le, {"rz_count": 6}), "Pauli")


class SelectionTests(unittest.TestCase):
    def test_evaluate_split(self):
        rule = {"feature": "rz_count", "threshold": 5, "kak_when": "gt"}
        items = [
            {"circuit_id": "v0", "split": "validation",
             "features": {"rz_count": 3}, "k": 0.4, "p": 0.8},
            {"circuit_id": "v1", "split": "validation",
             "features": {"rz_count": 20}, "k": 0.9, "p": 0.2},
        ]
        stats = replay.evaluate_split(items, rule)
        self.assertEqual(stats["n_circuits"], 2)
        # selector picks Pauli for v0 and KAK for v1
        self.assertAlmostEqual(stats["selector"]["mean"], statistics.mean([0.8, 0.9]))
        self.assertAlmostEqual(stats["oracle"]["mean"], 0.85)
        self.assertEqual(stats["selector_vs_kak"], {"win": 1, "loss": 0, "tie": 1})
        self.assertEqual(stats["selector_vs_pauli"], {"win": 1, "loss": 0, "tie": 1})
        self.assertEqual(stats["oracle_agreement"]["matches"], 2)
        self.assertAlmostEqual(stats["recovery"]["gap"], 0.20)
        self.assertAlmostEqual(stats["recovery"]["recovery_fraction"], 1.0)
        self.assertEqual(stats["zero_denominator"], [])

    def test_zero_denominator_reported_and_excluded(self):
        rule = {"feature": "rz_count", "threshold": 5, "kak_when": "gt"}
        items = [
            {"circuit_id": "v0", "split": "validation",
             "features": {"rz_count": 3}, "k": 0.4, "p": 0.8},
            {"circuit_id": "edge-zero", "split": "edge",
             "features": {"rz_count": 0}, "k": None, "p": None},
        ]
        stats = replay.evaluate_split(items, rule)
        self.assertEqual(stats["zero_denominator"], ["edge-zero"])
        self.assertEqual(stats["n_circuits"], 1)
        self.assertAlmostEqual(stats["selector"]["mean"], 0.8)


class RecomputeTests(unittest.TestCase):
    def test_compare_with_archive_recovers_summary(self):
        records = [
            make_record("v0", "validation", "ppo_trained_7", 10, 5, [KA], "patience"),
            make_record("v1", "validation", "ppo_trained_7", 10, 2, [KA], "patience"),
            make_record("v2", "validation", "ppo_trained_7", 10, 8, [KA], "patience"),
        ]
        metrics = {"records": records, "summary": _summary(records)}
        compared = replay.compare_with_archive(metrics)
        self.assertEqual(compared["max_abs_diff_mean"], 0.0)
        self.assertEqual(compared["max_abs_diff_median"], 0.0)
        group = next(g for g in compared["groups"] if g["method"] == "ppo_trained_7")
        self.assertEqual(group["regressions"], 0)
        self.assertAlmostEqual(group["mean"], statistics.mean([0.5, 0.8, 0.2]))


class VerifyTests(unittest.TestCase):
    def _archive(self, records, circuits):
        metrics = {"records": records, "action_names": ACTION_NAMES,
                   "summary": _summary(records)}
        return {"metrics": metrics, "circuits": circuits}

    def test_good_archive_passes(self):
        directory = Path(tempfile.mkdtemp())
        build_synthetic(directory)
        metrics = json.loads((directory / "metrics.json").read_text())
        circuits = json.loads((directory / "circuits.json").read_text())
        result = replay.verify_archive(metrics, circuits)
        self.assertTrue(result["ok"])
        self.assertTrue(result["disjoint_splits"])
        self.assertEqual(result["trained_collapse"]["7"], KA)
        self.assertEqual(result["trained_collapse"]["19"], PA)
        self.assertTrue(result["kak_twins_identical"])

    def test_fraction_mismatch_raises(self):
        circuit = make_circuit("test-000", "test", 0, 3, zz=10, rz=5, ph=5)
        record = make_record("test-000", "test", "default_2", 10, 5, ["default_2"], "fixed_pass")
        record["fraction_removed"] = 0.25  # wrong
        arch = self._archive([record], [circuit])
        with self.assertRaises(RuntimeError):
            replay.verify_archive(arch["metrics"], arch["circuits"])

    def test_donothing_last_rule(self):
        circuit = make_circuit("test-000", "test", 0, 3, zz=10, rz=5, ph=5)
        record = make_record("test-000", "test", "ppo_trained_7", 10, 5,
                             [KA, "DoNothing", KA], "patience")
        record["max_unitary_error"] = 1e-15
        arch = self._archive([record], [circuit])
        with self.assertRaises(RuntimeError):
            replay.verify_archive(arch["metrics"], arch["circuits"])

    def test_search_empty_action_allowed_on_no_change(self):
        circuit = make_circuit("test-000", "test", 0, 3, zz=10, rz=5, ph=5)
        record = make_record("test-000", "test", "greedy_depth1", 10, 10, [], "search_depth")
        arch = self._archive([record], [circuit])
        result = replay.verify_archive(arch["metrics"], arch["circuits"])
        self.assertTrue(result["ok"])


class EndToEndTests(unittest.TestCase):
    def test_analyze_and_write_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = build_synthetic(tmp)
            metrics = json.loads((archive / "metrics.json").read_text())
            circuits = json.loads((archive / "circuits.json").read_text())
            analyzed = replay.analyze(metrics, circuits)
            doc = analyzed["metrics"]
            self.assertFalse(doc["paper_reproduced"])
            self.assertEqual(doc["verification"]["records"], len(metrics["records"]))
            self.assertLess(doc["recompute_vs_archive"]["max_abs_diff_mean"], 1e-12)
            self.assertIn("test", doc["paper"]["local"])
            self.assertIn("validation", doc["selection"]["per_split"])
            self.assertIn("test", doc["selection"]["per_split"])
            self.assertIn("ood", doc["selection"]["per_split"])

            out = Path(tmp) / "out" / "metrics.json"
            csv_path = replay.write_outputs(analyzed, out)
            self.assertTrue(out.exists())
            self.assertTrue(csv_path.exists())
            reloaded = json.loads(out.read_text())
            self.assertEqual(reloaded["verification"]["records"], len(metrics["records"]))
            lines = csv_path.read_text().strip().splitlines()
            self.assertEqual(lines[0].split(",")[:3], ["table", "split", "method"])

    def test_main_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = build_synthetic(tmp)
            out = Path(tmp) / "run" / "metrics.json"
            code = replay.main(["--output", str(out), "--archive", str(archive)])
            self.assertEqual(code, 0)
            self.assertTrue(out.exists())
            self.assertTrue((out.parent / "comparison.csv").exists())


if __name__ == "__main__":
    unittest.main()
