"""仅用构造数据；无归档执行、无网络访问。

测试 BBPSSW 单轮公式、轮次/输入模型可辨别的对照、默认充分统计路径与
--source 重算路径，以及 Wilson 区间和异常输入的边界。
"""
import csv
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "bbpssw_netqasm.py"
spec = importlib.util.spec_from_file_location("bbpssw_netqasm", SCRIPT)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def distribute(total, n):
    """把整数总和 T 拆成 n 个 ×1e7 整数，T = Σk，返回 k/1e7 的值列表。"""
    base, rem = divmod(total, n)
    keys = [base + 1] * rem + [base] * (n - rem)
    return [k / 1e7 for k in keys]


def fixture():
    data = []
    for lam, (_, successes, or1_target, or2_target, ok_target) in zip(m.LAMBDAS, m.SUFFICIENT):
        or1_values = distribute(or1_target, 100)
        or2_values = distribute(or2_target, 100)
        ok_values = distribute(ok_target, successes)
        success = [dict(fidelity=ok_values[i], or_fidelity1=or1_values[i],
                        or_fidelity2=or2_values[i]) for i in range(successes)]
        failed = [dict(fidelity=0.5, or_fidelity1=or1_values[i],
                       or_fidelity2=or2_values[i]) for i in range(successes, 100)]
        data.append(dict(conf=dict(nodes=[dict(gate_fidelity=1), dict(gate_fidelity=1)],
                                   links=[dict(fidelity=lam)]),
                         success_f=success, failed_f=failed))
    return data


class BBPSSWNetqasmTests(unittest.TestCase):
    def test_formula_against_rational_bell_recurrence(self):
        for lam in map(Fraction, ("1", ".9", ".8", ".7", ".6", ".5")):
            a = (1 + 3 * lam) / 4
            r = (1 - a) / 3
            expected_p = float(a * a + 2 * a * r + 5 * r * r)
            expected_f = float(a * a + r * r) / expected_p
            p, out = m.bbpssw_theory(float(a))
            self.assertAlmostEqual(p, expected_p, places=14)
            self.assertAlmostEqual(out, expected_f, places=14)
            self.assertAlmostEqual(sum((a, r, r, r)), 1, places=14)
        self.assertEqual(m.bbpssw_theory(1), (1, 1))
        p_half, f_half = m.bbpssw_theory(.5)
        self.assertAlmostEqual(p_half, 5 / 9, places=14)
        self.assertAlmostEqual(f_half, .5, places=14)
        self.assertAlmostEqual(m.bbpssw_theory(.625)[0], .625)
        self.assertAlmostEqual(m.bbpssw_theory(.625)[1], .65)

    def test_single_round_bbpssw_equals_dejmps_for_this_family(self):
        for lam in m.LAMBDAS:
            f = m.werner_fidelity(lam)
            b, d = m.bbpssw_theory(f), m.dejmps_theory(f)
            self.assertAlmostEqual(b[0], d[0], places=14)
            self.assertAlmostEqual(b[1], d[1], places=14)

    def test_round_columns_discriminate(self):
        for lam in m.LAMBDAS:
            f = m.werner_fidelity(lam)
            single = m.bbpssw_theory(f)[1]
            two = m.two_round_werner(f)[1]
            if abs(single - 1) > 1e-12:
                self.assertGreater(two, single + 1e-6)
            else:
                self.assertAlmostEqual(two, single, places=12)
            self.assertAlmostEqual(m.two_round_werner(1)[1], 1, places=12)

    def test_wrong_input_model_discriminates(self):
        self.assertAlmostEqual(m.bbpssw_theory(.925)[1], .9461325966850829, places=13)
        self.assertAlmostEqual(m.bbpssw_theory(.9)[1], .926396, places=4)
        self.assertGreater(abs(m.bbpssw_theory(.9)[1] - m.bbpssw_theory(.925)[1]), .01)
        self.assertGreater(abs(m.bbpssw_theory(.5)[1] - m.bbpssw_theory(.625)[1]), .1)

    def test_wilson_edges(self):
        lo, hi = m.wilson(100, 100)
        self.assertAlmostEqual(lo, .963006501793, places=10)
        self.assertEqual(hi, 1)
        lo, hi = m.wilson(0, 100)
        self.assertAlmostEqual(lo, 0, places=12)
        self.assertAlmostEqual(hi, .036993498207, places=10)
        self.assertEqual(m.wilson(0, 0), (None, None))

    def test_probability_boundaries(self):
        self.assertIsNone(m.probability(True))
        self.assertIsNone(m.probability("0.5"))
        self.assertIsNone(m.probability(float("nan")))
        self.assertIsNone(m.probability(float("inf")))
        self.assertIsNone(m.probability(1.1))
        self.assertIsNone(m.probability(-.1))
        self.assertEqual(m.probability(0), 0.0)
        self.assertEqual(m.probability(1), 1.0)
        self.assertEqual(m.probability(.5), .5)

    def test_default_sufficient_rows(self):
        rows = m.rows_from_sufficient()
        self.assertEqual(len(rows), 6)
        for row, count in zip(rows, m.EXPECTED_SUCCESSES):
            self.assertEqual(row["successes"], count)
            self.assertEqual(row["trials"], 100)
            self.assertEqual(row["failures"], 100 - count)
            self.assertEqual(row["input_values_checked"], 200)
            self.assertTrue(row["input_fidelity_within_tolerance"])
            self.assertTrue(row["output_fidelity_within_tolerance"])
            self.assertTrue(row["theory_probability_in_wilson95"])
        row0, row_last = rows[0], rows[-1]
        self.assertEqual(row0["success_probability"], 1.0)
        self.assertAlmostEqual(row0["successful_output_fidelity"], .999992618, places=9)
        self.assertAlmostEqual(row0["input_mean_or_fidelity1"], .999999387, places=9)
        self.assertAlmostEqual(row_last["success_probability"], .64)
        self.assertAlmostEqual(row_last["successful_output_fidelity"],
                               415998075 / (64 * 1e7), places=9)
        self.assertAlmostEqual(row_last["output_fidelity_theory"], .65, places=12)
        # 第二轮按 Werner 递推应高于单轮，且错误输入模型明显偏离观测。
        self.assertGreater(row_last["two_round_output_fidelity_theory"],
                           row_last["output_fidelity_theory"])
        self.assertAlmostEqual(abs(row_last["wrong_model_output_fidelity"] -
                            row_last["output_fidelity_theory"]), .15)

    def test_source_recomputes_same_rows(self):
        rows = m.rows_from_sufficient()
        recon, configurations, cross = m.compare_source(fixture())
        self.assertEqual(len(recon), 6)
        self.assertEqual(len(configurations), 6)
        for expected, actual in zip(rows, recon):
            for key in ("lambda_depolarizing", "trials", "successes", "failures",
                        "input_fidelity_theory", "success_probability",
                        "successful_output_fidelity", "output_fidelity_theory"):
                self.assertAlmostEqual(expected[key], actual[key], places=9)
            self.assertTrue(actual["input_fidelity_within_tolerance"])
            self.assertTrue(actual["output_fidelity_within_tolerance"])
        for entry in cross:
            self.assertEqual(entry["or1_difference"], 0)
            self.assertEqual(entry["or2_difference"], 0)
            self.assertEqual(entry["ok_difference"], 0)
            self.assertTrue(entry["successes_matches"])

    def test_cli_source_outputs(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as temporary:
            root = Path(temporary)
            source = root / "input.json"
            source.write_text(json.dumps(fixture()), encoding="utf-8")
            completed = subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "--source", str(source),
                 "--outdir", str(root / "out")], check=True, capture_output=True, text=True)
            self.assertFalse(json.loads(completed.stdout)["expected_sha256_matches"])
            self.assertTrue(json.loads(completed.stdout)["sufficient_statistics_matches"])
            metrics = json.loads((root / "out/metrics.json").read_text())
            self.assertFalse(metrics["paper_reproduced"])
            self.assertEqual(metrics["data_source"], "json_recomputed")
            self.assertTrue(metrics["sufficient_statistics_matches"])
            self.assertEqual(len(metrics["comparison"]), 6)
            self.assertEqual(metrics["archive_record_count"], 6)
            with (root / "out/comparison.csv").open(newline="", encoding="utf-8") as handle:
                csv_rows = list(csv.DictReader(handle))
            self.assertEqual(len(csv_rows), 6)
            self.assertEqual(csv_rows[-1]["trials"], "100")
            self.assertEqual(csv_rows[-1]["successes"], "64")
            self.assertEqual(csv_rows[-1]["theory_probability_in_wilson95"], "True")

    def test_cli_default_outputs(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as temporary:
            root = Path(temporary)
            completed = subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "--outdir", str(root / "out")],
                check=True, capture_output=True, text=True)
            self.assertEqual(json.loads(completed.stdout)["data_source"], "sufficient_statistics")
            metrics = json.loads((root / "out/metrics.json").read_text())
            self.assertTrue(metrics["expected_layout_matches"])
            self.assertEqual(metrics["data_source"], "sufficient_statistics")

    def test_missing_success_fidelity_suppresses_mean(self):
        data = fixture()
        del data[-1]["success_f"][0]["fidelity"]
        recon, _, _ = m.compare_source(data)
        row = recon[-1]
        self.assertIsNone(row["successful_output_fidelity"])
        self.assertEqual(row["successful_fidelity_missing_or_invalid"], 1)
        self.assertEqual(row["successful_fidelity_valid_count"], 63)
        self.assertFalse(row["output_fidelity_within_tolerance"])
        # None 条件均值仍可写 JSON（allow_nan=False 只拒绝 NaN/Infinity）。
        metrics = m.assemble_metrics(recon, [], dict(data_source="json_recomputed"))
        json.dumps(metrics, allow_nan=False)

    def test_invalid_input_fidelity_fails_mean_check(self):
        data = fixture()
        data[-1]["failed_f"][0]["or_fidelity2"] = .5
        recon, _, _ = m.compare_source(data)
        row = recon[-1]
        self.assertFalse(row["input_fidelity_within_tolerance"])
        self.assertGreater(row["input_max_abs_difference"], 1e-3)
        self.assertFalse(row["third_party_fidelity_check_passed"])
        self.assertEqual(row["input_values_missing_or_invalid"], 0)

    def test_missing_input_is_not_a_zero(self):
        data = fixture()
        del data[-1]["failed_f"][0]["or_fidelity2"]
        rows, _, check = m.compare_source(data)
        self.assertIsNone(rows[-1]["input_mean_or_fidelity2"])
        self.assertFalse(m.assemble_metrics(rows, crosscheck=check)["checks_passed"])

    def test_selection_and_archive_errors(self):
        data = fixture()
        excluded = json.loads(json.dumps(data[-1]))
        excluded["conf"]["nodes"][1]["gate_fidelity"] = .99
        excluded["success_f"] = None
        data.append(excluded)
        recon, configurations, _ = m.compare_source(data)
        self.assertEqual(len(recon), 6)
        self.assertEqual(len(configurations), 6)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            m.compare_source(fixture() + [fixture()[0]])
        with self.assertRaisesRegex(ValueError, "missing selected"):
            m.compare_source(fixture()[:-1])
        bad = fixture()
        del bad[0]["failed_f"]
        with self.assertRaisesRegex(ValueError, "must be a list"):
            m.compare_source(bad)
        with self.assertRaisesRegex(ValueError, "archive must be a list"):
            m.compare_source({})
        not_obj = fixture()
        not_obj[0] = 3
        with self.assertRaisesRegex(ValueError, "expected object"):
            m.compare_source(not_obj)

    def test_metrics_structure_is_json_safe(self):
        metrics = m.assemble_metrics(m.rows_from_sufficient(), [],
                                     source_extra=dict(data_source="sufficient_statistics"))
        self.assertFalse(metrics["paper_reproduced"])
        self.assertEqual(metrics["single_round_models_identical"], True)
        self.assertEqual(len(metrics["comparison"]), 6)
        self.assertTrue(metrics["expected_layout_matches"])
        json.dumps(metrics, allow_nan=False)


if __name__ == "__main__":
    unittest.main()
