"""Standard-library tests for scripts/cmda_drift.py.

These cover the pure-Python machinery: drift schedule generation, per-block
circuit noise scaling (including the multiply-by-1 identity), the df=9 t
statistics, seeds and CSV/JSON output.  Stim / NumPy / PyMatching are only
imported lazily by the heavy path, so the whole file runs with the standard
library alone.
"""
import csv
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import cmda_drift as cd

ROOT = Path(__file__).resolve().parents[1]
CIRCUIT_REAL = ROOT / "results" / "adaptive-rl-stationary-20261102" / "circuit.stim"


def bessel_i0(x):
    """I_0(x) via its power series (standard library only)."""
    total = 0.0
    term = 1.0
    k = 0
    while True:
        total += term
        k += 1
        term *= (x / 2.0) ** 2 / (k * k)
        if term < 1e-15 * total:
            break
    return total


class GradualTests(unittest.TestCase):
    def test_phase_zero_and_full_period_return_multiplier_one(self):
        self.assertAlmostEqual(cd.gradual_multiplier(20, 0.6), 1.0, places=12)
        self.assertAlmostEqual(cd.gradual_multiplier(20 + 150, 0.6), 1.0, places=9)
        self.assertAlmostEqual(cd.gradual_multiplier(20, 1.5), 1.0, places=12)

    def test_two_full_periods_across_scored_blocks(self):
        # phase(320-1) should be just under 4*pi, i.e. exactly two periods.
        p1 = cd.gradual_phase(20, 20, cd.gradual_period_blocks(300))
        p2 = cd.gradual_phase(319, 20, cd.gradual_period_blocks(300))
        self.assertAlmostEqual(p1, 0.0, places=12)
        self.assertLess(p2, 4.0 * math.pi)
        self.assertGreater(p2, 4.0 * math.pi * 0.995)

    def test_amplitude_bounds(self):
        # sin is near +1 at ~quarter period (block 57) and near -1 at 3/4.
        hi = cd.gradual_multiplier(20 + 37, 0.6)
        lo = cd.gradual_multiplier(20 + 112, 0.6)
        self.assertAlmostEqual(hi, 2.0 ** 0.6, delta=0.01)
        self.assertAlmostEqual(lo, 2.0 ** -0.6, delta=0.01)
        self.assertAlmostEqual(cd.gradual_multiplier(20 + 37, 1.5),
                               2.0 ** 1.5, delta=0.01)

    def test_scored_mean_matches_bessel_moment(self):
        # Over exactly two periods sampled at block starts, the arithmetic mean
        # of 2^(A sin) equals I_0(A ln 2) (Fourier zero mode).
        for a in (0.6, 1.5):
            vals = [cd.gradual_multiplier(b, a) for b in range(20, 320)]
            mean = sum(vals) / len(vals)
            self.assertAlmostEqual(mean, bessel_i0(a * math.log(2.0)), delta=1e-8)


class SuddenScheduleTests(unittest.TestCase):
    def setUp(self):
        self.qubits = (1, 2, 3, 5, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 25)
        self.sched = cd.build_sudden_schedule(7, 320, self.qubits)

    def test_length_and_warmup_nominal(self):
        self.assertEqual(len(self.sched), 320)
        self.assertEqual(set(self.sched[i] for i in range(20)), {(0, ())})

    def test_first_scored_mode_not_nominal(self):
        mode, hot = self.sched[20]
        self.assertIn(mode, (1, 2, 3))
        if mode == 3:
            self.assertEqual(len(set(hot)), 2)
        else:
            self.assertEqual(hot, ())

    def test_segment_lengths_and_modes(self):
        segs = cd.sudden_segments(self.sched)
        self.assertGreaterEqual(len(segs), 2)
        for idx, (start, end, mode, hot) in enumerate(segs):
            length = end - start
            self.assertGreaterEqual(length, 1)
            self.assertLessEqual(length, 40)
            # Every fully-drawn segment requests uniform(20..40) blocks; only
            # the final segment may be truncated by the block budget.
            if start >= 20 and idx < len(segs) - 1:
                self.assertGreaterEqual(length, 20)
            if mode == 3:
                self.assertEqual(len(hot), 2)
                self.assertEqual(len(set(hot)), 2)
                for q in hot:
                    self.assertIn(q, self.qubits)
            else:
                self.assertEqual(hot, ())
        # each segment mode differs from the previous segment
        for (p_start, p_end, pm, ph), (start, end, m, h) in zip(segs, segs[1:]):
            self.assertEqual(p_end, start)
            self.assertNotEqual(m, pm)

    def test_deterministic_and_shared_between_conditions(self):
        again = cd.build_sudden_schedule(7, 320, self.qubits)
        self.assertEqual(self.sched, again)
        mod = cd.build_sudden_schedule(7, 320, self.qubits)
        sev = cd.build_sudden_schedule(7, 320, self.qubits)
        self.assertEqual(mod, sev)

    def test_nominal_can_recur_after_warmup(self):
        modes = {mode for seed in range(10)
                 for mode, _ in cd.build_sudden_schedule(seed, 320, self.qubits)[20:]}
        self.assertEqual(modes, {0, 1, 2, 3})

    def test_schedule_record_compact(self):
        rec = cd._sudden_schedule_record(self.sched)
        self.assertEqual(rec[0]["mode"], 0)
        self.assertEqual(rec[0]["start"], 0)
        self.assertEqual(rec[-1]["end"], 320)
        # rebuild the schedule from the record and compare
        rebuilt = []
        for seg in rec:
            rebuilt.extend([(seg["mode"], tuple(seg["hot"]))] * (seg["end"] - seg["start"]))
        self.assertEqual(rebuilt, self.sched)

    def test_hot_zone_blocks_cover_qubits_from_stream(self):
        hot_entries = [h for m, h in self.sched if m == 3]
        self.assertTrue(hot_entries)
        for h in hot_entries:
            self.assertEqual(len(set(h)), 2)


class HeterogeneousScheduleTests(unittest.TestCase):
    def setUp(self):
        self.qubits = tuple(range(1, 26))
        self.sched = cd.build_hetero_schedule(0, 500, self.qubits,
                                              sigma=0.5, corr_windows=2000.0)

    def test_multipliers_positive(self):
        for block in self.sched:
            for q, m in block:
                self.assertGreater(m, 0.0)
                self.assertIn(q, self.qubits)

    def test_stationary_log_moments(self):
        logs = [math.log(m) for block in self.sched for _q, m in block]
        mean = sum(logs) / len(logs)
        var = sum((x - mean) ** 2 for x in logs) / (len(logs) - 1)
        self.assertAlmostEqual(mean, 0.0, delta=0.02)
        self.assertAlmostEqual(math.sqrt(var), 0.5, delta=0.02)

    def test_lag1_autocorrelation(self):
        phi = cd.ou_lag1_phi(2000.0)
        self.assertAlmostEqual(phi, math.exp(-0.05), places=12)
        xs = []
        ys = []
        # build (x_b, x_{b+1}) pairs qubit-wise
        for rank, q in enumerate(self.qubits):
            series = [block[rank][1] for block in self.sched]
            xs.extend(series[:-1])
            ys.extend(series[1:])
        mxs = sum(xs) / len(xs)
        mys = sum(ys) / len(ys)
        sxy = sum((x - mxs) * (y - mys) for x, y in zip(xs, ys))
        sxx = sum((x - mxs) ** 2 for x in xs)
        syy = sum((y - mys) ** 2 for y in ys)
        r = sxy / math.sqrt(sxx * syy)
        self.assertAlmostEqual(r, phi, delta=0.03)

    def test_deterministic(self):
        again = cd.build_hetero_schedule(0, 500, self.qubits,
                                         sigma=0.5, corr_windows=2000.0)
        self.assertEqual(self.sched, again)


class SeedTests(unittest.TestCase):
    def test_block_seed_distinct_and_deterministic(self):
        self.assertEqual(cd.block_seed(0, 0), cd.block_seed(0, 0))
        self.assertNotEqual(cd.block_seed(0, 0), cd.block_seed(0, 1))
        self.assertNotEqual(cd.block_seed(0, 0), cd.block_seed(1, 0))
        self.assertGreaterEqual(cd.block_seed(3, 12), 0)
        self.assertLess(cd.block_seed(3, 12), 1 << 64)
        # fast-differing sequence
        self.assertEqual(len({cd.block_seed(0, i) for i in range(20)}), 20)

    def test_parse_seeds(self):
        self.assertEqual(cd.parse_seeds("0-9"), list(range(10)))
        self.assertEqual(cd.parse_seeds("1,3,5"), [1, 3, 5])
        self.assertEqual(cd.parse_seeds("0,2-4,7"), [0, 2, 3, 4, 7])
        with self.assertRaises(ValueError):
            cd.parse_seeds("")


class ScaleCircuitTests(unittest.TestCase):
    MINI = (
        "QUBIT_COORDS(0, 0) 1\n"
        "QUBIT_COORDS(1, 0) 2\n"
        "QUBIT_COORDS(0, 1) 3\n"
        "DEPOLARIZE1(0.004) 1 2 3\n"
        "H 2 3\n"
        "DEPOLARIZE1(0.004) 2 3\n"
        "CX 1 2 4 3\n"
        "DEPOLARIZE2(0.004) 1 2 4 3\n"
        "X_ERROR(0.004) 1 2\n"
    )

    def test_nominal_identity(self):
        self.assertEqual(cd.scale_circuit(self.MINI, cd.nominal_modifier),
                         self.MINI)

    def test_gradual_constant_multiplier(self):
        out = cd.scale_circuit(self.MINI, cd.gradual_modifier(2.0))
        self.assertIn("DEPOLARIZE1(0.008) 1 2 3", out)
        self.assertIn("DEPOLARIZE2(0.008) 1 2 4 3", out)
        self.assertIn("X_ERROR(0.008) 1 2", out)
        self.assertIn("H 2 3", out)
        self.assertEqual(len(out.splitlines()), len(self.MINI.splitlines()))

    def test_gate_mode_scopes_h_after_depol1_and_depol2(self):
        out = cd.scale_circuit(self.MINI, cd.gate_modifier(1.75))
        lines = set(out.splitlines())
        self.assertIn("DEPOLARIZE1(0.004) 1 2 3", lines)  # not after H
        self.assertIn("DEPOLARIZE1(0.007) 2 3", lines)    # after H
        self.assertIn("DEPOLARIZE2(0.007) 1 2 4 3", lines)
        self.assertIn("X_ERROR(0.004) 1 2", lines)        # untouched

    def test_measurement_reset_mode_scopes_x_error(self):
        out = cd.scale_circuit(self.MINI, cd.measurement_reset_modifier(6.0))
        lines = set(out.splitlines())
        self.assertIn("X_ERROR(0.024) 1 2", lines)
        self.assertIn("DEPOLARIZE1(0.004) 1 2 3", lines)
        self.assertIn("DEPOLARIZE2(0.004) 1 2 4 3", lines)

    def test_per_qubit_splits_and_two_body_mean(self):
        mod = cd.per_qubit_modifier({1: 5.0, 2: 1.0, 3: 1.0, 4: 1.0})
        out = cd.scale_circuit(self.MINI, mod)
        lines = set(out.splitlines())
        self.assertIn("DEPOLARIZE1(0.02) 1", lines)
        self.assertIn("DEPOLARIZE1(0.004) 2", lines)
        self.assertIn("DEPOLARIZE1(0.004) 3", lines)
        # DEPOLARIZE2 pair (1,2) -> mean(5,1)=3 -> 0.012; (4,3) -> 0.004
        self.assertIn("DEPOLARIZE2(0.012) 1 2", lines)
        self.assertIn("DEPOLARIZE2(0.004) 4 3", lines)
        self.assertIn("X_ERROR(0.02) 1", lines)
        self.assertIn("X_ERROR(0.004) 2", lines)

    def test_per_qubit_all_one_is_identity(self):
        mod = cd.per_qubit_modifier({q: 1.0 for q in (1, 2, 3, 4)})
        self.assertEqual(cd.scale_circuit(self.MINI, mod), self.MINI)

    @unittest.skipUnless(CIRCUIT_REAL.exists(), "archived circuit not present")
    def test_real_circuit_nominal_identity_and_qubits(self):
        text = CIRCUIT_REAL.read_text()
        self.assertEqual(cd.scale_circuit(text, cd.nominal_modifier), text)
        self.assertEqual(cd.physical_qubits(text),
                         (1, 2, 3, 5, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 25))

    @unittest.skipUnless(CIRCUIT_REAL.exists(), "archived circuit not present")
    def test_real_circuit_gradual_and_gate_scaling(self):
        text = CIRCUIT_REAL.read_text()
        g = cd.scale_circuit(text, cd.gradual_modifier(1.5))
        self.assertIn("DEPOLARIZE2(0.006) 2 3 16 17 11 12 15 14 10 9 19 18", g)
        gate = cd.scale_circuit(text, cd.gate_modifier(1.75))
        self.assertIn("DEPOLARIZE2(0.007) 2 3 16 17 11 12 15 14 10 9 19 18", gate)
        # data-qubit DEPOLARIZE1 (round start) must stay nominal in gate mode
        self.assertIn("DEPOLARIZE1(0.004) 1 3 5 8 10 12 15 17 19", gate)


class StatsTests(unittest.TestCase):
    def test_summarize_rates_basic(self):
        s = cd.summarize_rates([1.2] * 10, paper_mean_percent=1.1,
                               paper_half_percent=0.2,
                               scored_windows_per_seed=30000,
                               errors_per_seed=[360] * 10)
        self.assertAlmostEqual(s["mean_percent"], 1.2, places=12)
        self.assertEqual(s["total_errors"], 3600)
        self.assertEqual(s["scored_windows"], 300000)
        self.assertEqual(s["t95_halfwidth_percent"], 0.0)
        self.assertAlmostEqual(s["difference_pp"], 0.1, places=12)
        self.assertAlmostEqual(s["criterion_pp"], 0.2 + 0.0 + 0.005, places=12)
        self.assertTrue(s["criterion_met"])

    def test_summarize_rates_halfwidth_matches_df9(self):
        import statistics
        rates = [1.0, 1.2, 0.9, 1.4, 1.1, 1.3, 0.8, 1.5, 1.0, 1.2]
        s = cd.summarize_rates(rates, paper_mean_percent=1.14,
                               paper_half_percent=0.03,
                               errors_per_seed=[0] * len(rates))
        sd = statistics.stdev(rates)
        self.assertAlmostEqual(s["t95_halfwidth_percent"],
                               cd.T97_DF9 * sd / math.sqrt(len(rates)), places=12)
        self.assertEqual(s["n_seeds"], 10)

    def test_criterion_boundary(self):
        # |diff| exactly equal to the threshold counts as met.
        s = cd.summarize_rates([1.0], paper_mean_percent=1.2,
                               paper_half_percent=0.1,
                               scored_windows_per_seed=30000,
                               errors_per_seed=[300])
        self.assertAlmostEqual(s["difference_pp"], -0.2, places=12)
        self.assertAlmostEqual(s["criterion_pp"], 0.105, places=12)
        self.assertFalse(s["criterion_met"])

    def test_no_nan(self):
        s = cd.summarize_rates([1.1, 1.2, 1.3, 1.0, 1.15, 1.05, 1.2, 1.1, 0.95, 1.25],
                               paper_mean_percent=1.2, paper_half_percent=0.1,
                               errors_per_seed=[330, 360, 390, 300, 345, 315, 360, 330, 285, 375])
        cd._assert_finite(s)


class OutputTests(unittest.TestCase):
    def _sample_metrics(self):
        docs = {}
        for i, cond in enumerate(cd.ALL_CONDITIONS):
            rates = [1.1 + 0.05 * ((i + s) % 5) for s in range(10)]
            errs = [int(round(r * 300)) for r in rates]
            docs[cond] = {
                "paper": {"mean_percent": cd.PAPER[cond]["mean_percent"],
                          "t95_halfwidth_percent": cd.PAPER[cond]["halfwidth_percent"]},
                "records": [{"seed": s, "logical_errors": e, "rate_percent": r,
                             "block_errors": [e // 300] * 300}
                            for s, (r, e) in enumerate(zip(rates, errs))],
                "summary": cd.summarize_rates(
                    rates, cd.PAPER[cond]["mean_percent"],
                    cd.PAPER[cond]["halfwidth_percent"],
                    scored_windows_per_seed=30000, errors_per_seed=errs),
            }
        return {
            "paper": "doi:10.34218/ijcet_17_05_007",
            "paper_reproduced": False,
            "conditions": docs,
            "summary": {"criteria_met": {c: d["summary"]["criterion_met"]
                                         for c, d in docs.items()}},
        }

    def test_json_and_csv_written(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "metrics.json"
            cd.write_output(self._sample_metrics(), out)
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertFalse(data["paper_reproduced"])
            self.assertEqual(set(data["conditions"]), set(cd.ALL_CONDITIONS))
            rows = list(csv.reader(
                out.with_name("comparison.csv").read_text(encoding="utf-8").splitlines()))
            self.assertEqual(rows[0][0], "condition")
            self.assertEqual(len(rows) - 1, len(cd.ALL_CONDITIONS))
            # LF endings and UTF-8: no CR in file
            raw = out.with_name("comparison.csv").read_bytes()
            self.assertNotIn(b"\r", raw)
            # JSON must be valid, no literal NaN tokens
            self.assertNotIn(b"NaN", out.read_bytes())


if __name__ == "__main__":
    unittest.main()
