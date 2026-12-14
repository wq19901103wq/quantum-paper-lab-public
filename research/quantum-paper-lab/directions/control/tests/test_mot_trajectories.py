"""Tests for scripts/mot_trajectories.py (stdlib only, no numpy)."""
import csv
import json
import struct
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import mot_trajectories as mt


def make_npy(dtype, shape, payload):
    """Build a minimal NPY 1.0 buffer with numpy-style padded metadata."""
    if not shape:
        shape_text = "()"
    elif len(shape) == 1:
        shape_text = "(%d,)" % shape[0]
    else:
        shape_text = "(" + ", ".join(str(s) for s in shape) + ")"
    header = "{'descr': %r, 'fortran_order': False, 'shape': %s, }" % (dtype, shape_text)
    pad = (64 - (10 + len(header)) % 64) % 64
    header = header + " " * pad
    return (b"\x93NUMPY\x01\x00" + struct.pack("<H", len(header))
            + header.encode("ascii") + payload)


def pack_f8(values):
    return struct.pack("<%dd" % len(values), *values)


def pack_i8(values):
    return struct.pack("<%dq" % len(values), *values)


def pack_u(vals, width):
    out = bytearray()
    for text in vals:
        for char in text:
            out += struct.pack("<I", ord(char))
        out += b"\x00" * (4 * (width - len(text)))
    return bytes(out)


def synthetic_traces(n_episodes, offset_jump_step=15, set_mhz_mid=-50.0):
    """Build paired episodes, both conditions, 25 steps x 8 columns."""
    traces = []
    for condition in range(2):
        episodes = []
        for seed in range(n_episodes):
            rows = []
            for step in range(25):
                step1 = step + 1
                set_mhz = -16.0 if step1 < 24 else set_mhz_mid
                offset = 4.0 if (condition == 0 or step1 < offset_jump_step) else 9.0
                actual = set_mhz + offset
                n_atoms = (seed + 1) * 0.1
                # Temperature only depends on the actual detuning (memoryless).
                temp = 0.12 if actual == -12.0 else 0.13
                reward = n_atoms / temp / 25 if step1 == 25 else 0.0
                rows.append([float(step1), 0.5, set_mhz, offset, actual,
                             n_atoms, temp, reward])
            episodes.append(rows)
        traces.append(episodes)
    return traces


def write_synthetic_npz(path, traces, n_episodes):
    with zipfile.ZipFile(path, "w") as archive:
        flat = [value for condition in traces for episode in condition
                for row in episode for value in row]
        archive.writestr("traces.npy", make_npy("<f8", (2, n_episodes, 25, 8),
                                                 pack_f8(flat)))
        archive.writestr("seeds.npy", make_npy("<i8", (n_episodes,),
                                               pack_i8(list(range(n_episodes)))))
        archive.writestr("conditions.npy", make_npy("<U10", (2,),
                                                    pack_u(["no_shift", "with_shift"], 10)))
        archive.writestr("columns.npy", make_npy("<U10", (8,),
                                                 pack_u(mt.EXPECTED_COLUMNS, 10)))


def write_paper_csv(path):
    with open(path, "w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["step", "no_shift", "with_shift", "initial_optimum", "shifted_optimum"])
        for step in range(1, 26):
            value = 2.639 if step < 24 else 8.2
            writer.writerow([step, f"{value:.3f}", f"{value:.3f}", 2.600, 2.900])


class NpyParsingTest(unittest.TestCase):
    def test_f8_roundtrip(self):
        raw = make_npy("<f8", (2, 3), pack_f8([1., 2., 3., 4., 5., 6.]))
        dtype, shape, payload = mt.parse_npy(raw)
        self.assertEqual((dtype, shape), ("<f8", (2, 3)))
        self.assertEqual(mt.read_array(payload, dtype, shape), [[1., 2., 3.], [4., 5., 6.]])

    def test_i8_roundtrip(self):
        raw = make_npy("<i8", (3,), pack_i8([0, 1, 2]))
        dtype, shape, payload = mt.parse_npy(raw)
        self.assertEqual(mt.read_array(payload, dtype, shape), [0, 1, 2])

    def test_unicode_roundtrip(self):
        raw = make_npy("<U4", (2,), pack_u(["no", "yes"], 4))
        dtype, shape, payload = mt.parse_npy(raw)
        self.assertEqual(mt.read_array(payload, dtype, shape), ["no", "yes"])

    def test_npz_loader(self):
        n = 5
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "trajectories.npz"
            write_synthetic_npz(path, synthetic_traces(n), n)
            stored = mt.load_npz(path)
            self.assertEqual(len(stored["traces"]), 2)
            self.assertEqual(len(stored["traces"][0]), n)
            self.assertEqual(stored["conditions"], ["no_shift", "with_shift"])
            self.assertEqual(stored["columns"], mt.EXPECTED_COLUMNS)
            self.assertEqual(stored["seeds"], list(range(n)))


class StatisticsTest(unittest.TestCase):
    def test_quantile(self):
        self.assertEqual(mt.quantile([0, 1, 2, 3], .5), 1.5)
        self.assertEqual(mt.quantile([7], .9), 7.0)
        self.assertEqual(mt.quantile([1, 2, 3, 4], .25), 1.75)

    def test_first_step_at_or_above(self):
        self.assertEqual(mt.first_step_at_or_above([1., 2., 3.], 2.5), 3)
        self.assertIsNone(mt.first_step_at_or_above([1., 2., 3.], 9.))

    def test_paired_bootstrap_constant(self):
        red = [[[2.5] * 25 for _ in range(20)], [[3.0] * 25 for _ in range(20)]]
        boot = mt.paired_bootstrap(red, resamples=40, seed=1, alpha=.95)
        self.assertEqual(boot["observed"][0], [2.5] * 25)
        self.assertEqual(boot["observed"][1], [3.0] * 25)
        self.assertEqual(boot["halfwidth"], [0.0, 0.0])
        self.assertEqual(boot["difference_halfwidth"], 0.0)
        self.assertAlmostEqual(boot["diff_step16"]["value"], .5)

    def test_transition_counts(self):
        red = [[[2.0] * 15 + [6.5] * 10], [[2.0] * 20 + [6.5] * 5]]
        counts = mt.transition_counts(red)
        self.assertEqual(counts["no_shift"], {"16": 1})
        self.assertEqual(counts["with_shift"], {"21": 1})

    def test_check_existing_comparison(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "comparison.csv"
            with open(path, "w", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(["condition", "step", "local_mean_Gamma"])
                for cond in ("no_shift", "with_shift"):
                    for step in range(1, 26):
                        value = 1.0 + step / 100 + (0.1 if cond == "with_shift" else 0.0)
                        writer.writerow([cond, step, f"{value:.6f}"])
            recomputed = {
                cond: [1.0 + (step + 1) / 100 + (0.1 if cond == "with_shift" else 0.0)
                       for step in range(25)]
                for cond in ("no_shift", "with_shift")}
            result = mt.check_existing_comparison(recomputed, path)
            self.assertTrue(result["matches_below"])
            self.assertEqual(result["checked_steps"], 50)

    def test_incorrect_offset_step(self):
        with self.assertRaises(ValueError):
            mt.verify_pairing(synthetic_traces(4, offset_jump_step=16), list(range(4)),
                              list(mt.CONDITIONS), mt.EXPECTED_COLUMNS)

    def test_verify_pairing_rejects_bad_seeds(self):
        traces = synthetic_traces(4)
        with self.assertRaises(ValueError):
            mt.verify_pairing(traces, [0, 1, 2], ["no_shift", "with_shift"],
                              mt.EXPECTED_COLUMNS)


class EndToEndTest(unittest.TestCase):
    def test_main_writes_metrics_and_comparison(self):
        n_episodes = 12
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            npz = directory / "trajectories.npz"
            paper = directory / "paper-curves.csv"
            write_synthetic_npz(npz, synthetic_traces(n_episodes), n_episodes)
            write_paper_csv(paper)
            output = directory / "metrics.json"
            exit_code = mt.main([str(npz), str(paper), "--output", str(output)])
            self.assertEqual(exit_code, 0)
            metrics = json.loads(output.read_text())
            comparison = directory / "comparison.csv"
            self.assertTrue(comparison.is_file())
            self.assertEqual(metrics["episodes_per_condition"], n_episodes)
            self.assertTrue(metrics["pairing_checks"]["seeds_consecutive_from_zero"])
            self.assertTrue(metrics["pairing_checks"]["first_14_steps_identical_all_columns"])
            self.assertTrue(metrics["pairing_checks"]["first_15_steps_identical_command_columns"])
            self.assertEqual(metrics["transition"]["local_counts"],
                             {"no_shift": {"24": n_episodes}, "with_shift": {"24": n_episodes}})
            with comparison.open() as stream:
                self.assertEqual(len(list(csv.reader(stream))), 2 * 25 + 1)
            self.assertEqual(metrics["transition"]["paper_first_step"],
                             {"no_shift": 24, "with_shift": 24})


if __name__ == "__main__":
    unittest.main()
