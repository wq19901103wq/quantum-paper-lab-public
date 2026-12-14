"""Standard-library aggregation tests and optional small dependency integration."""
import importlib.util
import json
import math
import os
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "yan_bp.py"
spec = importlib.util.spec_from_file_location("yan_bp", SCRIPT)
bp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bp)


def repeats():
    result = []
    for seed in (17, 29, 43):
        c = bp.new_counts()
        bp.count_shot(c, True, False, True, False, False, False, True)
        bp.count_shot(c, False, True, False, False, True, False, True)
        bp.count_shot(c, True, True, False, False, True, False, False)
        bp.count_shot(c, False, False, False, False, True, True, False)
        result.append(dict(seed=seed, **c))
    return result


class SummaryTests(unittest.TestCase):
    def test_counts_and_summary(self):
        records = repeats()
        result = bp.summarize(3, records)
        self.assertEqual(records[0]["nonconverged_bp_errors"], 1)
        self.assertEqual(records[0]["converged_osd_errors"], 2)
        self.assertEqual(result["paired"]["bp_minus_osd_pp"], 0)
        self.assertEqual(result["paired"]["prediction_disagreement"], 6)
        self.assertEqual(result["paired"]["both"], 3)
        for row in result["comparison"]:
            self.assertEqual(row["mean_pct"], 50)
            self.assertEqual(row["sample_sd_pp"], 0)
            self.assertAlmostEqual(row["tolerance_pp"], .005 + 300 * math.sqrt(.25 / 12))
            self.assertAlmostEqual(row["delta_pp"], 50 - row["paper_pct"])
        self.assertEqual(result["comparison"][0]["residual_nonzero_pct"], 25)

    def test_boundary_probabilities(self):
        for error in (False, True):
            records = []
            for seed in (1, 2, 3):
                c = bp.new_counts()
                bp.count_shot(c, error, error, False, False, True, True, False)
                records.append(dict(seed=seed, **c))
            self.assertEqual(bp.summarize(5, records)["comparison"][0]["tolerance_pp"], .005)

    def test_invalid_budgets(self):
        for records in ([], repeats()[:2], [repeats()[0]] * 3):
            with self.assertRaises(ValueError):
                bp.summarize(3, records)
        records = repeats()
        records[0]["shots"] = 0
        with self.assertRaises(ValueError):
            bp.summarize(3, records)

    def test_serialization_and_no_overwrite(self):
        payload = dict(paper_reproduced=False, distances=[bp.summarize(3, repeats())])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "metrics.json"
            bp.write_outputs(path, payload)
            self.assertFalse(json.loads(path.read_text())["paper_reproduced"])
            for p in (path, path.with_name("comparison.csv")):
                self.assertNotIn(b"\r", p.read_bytes())
            with self.assertRaises(FileExistsError):
                bp.write_outputs(path, payload)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                bp.write_outputs(Path(tmp) / "metrics.json", dict(value=float("nan")))
            self.assertFalse((Path(tmp) / "metrics.json").exists())

    def test_zero_syndrome_never_reads_stale_state(self):
        class FakeNumpy:
            uint8 = int
            any = staticmethod(any)
            zeros = staticmethod(lambda n, dtype: [0] * n)
        class StaleDecoder:
            def __getattribute__(self, name):
                raise AssertionError("Zero syndrome must not read decoder state")
        a, b, converged, zero = bp.decode_one(StaleDecoder(), [0, 0], 3, FakeNumpy)
        self.assertEqual(a, [0, 0, 0])
        self.assertEqual(b, a)
        self.assertIsNot(a, b)
        self.assertTrue(converged and zero)

    def test_nonzero_uses_one_decode_and_copies_both_states(self):
        class FakeNumpy:
            uint8 = int
            any = staticmethod(any)
            asarray = staticmethod(lambda value, dtype: value)
        class Decoder:
            def __init__(self, converged):
                self.calls = 0
                self.converge = converged
                self.bp_decoding = [1, 0]
                self.final = [0, 1]
            def decode(self, syndrome):
                self.calls += 1
                return self.final
        for converged in (True, False):
            decoder = Decoder(converged)
            a, b, actual, zero = bp.decode_one(decoder, [1], 2, FakeNumpy)
            self.assertEqual(decoder.calls, 1)
            self.assertEqual(actual, converged)
            self.assertFalse(zero)
            decoder.bp_decoding[0] = 0
            decoder.final[1] = 0
            self.assertEqual(a, [1, 0])
            self.assertEqual(b, [0, 1])


@unittest.skipUnless(os.environ.get("YAN_BP_DEPENDENCY_TESTS") == "1",
                     "Set YAN_BP_DEPENDENCY_TESTS=1 in integration environment")
class DependencyTests(unittest.TestCase):
    def test_small_dem_and_real_decoder(self):
        import numpy as np
        import stim
        from ldpc import BpOsdDecoder
        from ldpc.ckt_noise.dem_matrices import detector_error_model_to_check_matrices
        self.assertEqual(bp.importlib.metadata.version("stim"), "1.16.0")
        self.assertEqual(bp.importlib.metadata.version("ldpc"), "2.4.1")
        circuit = stim.Circuit.generated("surface_code:rotated_memory_z", distance=3, rounds=3,
                                        after_clifford_depolarization=.005,
                                        after_reset_flip_probability=.005,
                                        before_round_data_depolarization=.005,
                                        before_measure_flip_probability=.005)
        m = detector_error_model_to_check_matrices(
            circuit.detector_error_model(decompose_errors=False),
            allow_undecomposed_hyperedges=True)
        h = m.check_matrix
        decoder = BpOsdDecoder(h, error_channel=m.priors.tolist(), max_iter=6,
                              bp_method="product_sum", schedule="parallel",
                              osd_method="osd_cs", osd_order=2)
        syndrome = np.asarray(h[:, 0].toarray()).ravel().astype(np.uint8) % 2
        a, b, converged, _ = bp.decode_one(decoder, syndrome, h.shape[1], np)
        self.assertEqual(a.shape, (h.shape[1],))
        self.assertFalse(np.any((h @ b) % 2 != syndrome))
        if converged:
            self.assertFalse(np.any((h @ a) % 2 != syndrome))
        a, b, converged, zero = bp.decode_one(decoder, np.zeros(h.shape[0], dtype=np.uint8),
                                             h.shape[1], np)
        self.assertFalse(np.any(a) or np.any(b))
        counts = bp.run_repeat(circuit, m, 3, 17, shots=32)
        self.assertEqual(counts["shots"], 32)
        self.assertEqual(counts["converged"] + counts["nonconverged"], 32)
        self.assertEqual(sum(counts[k] for k in ("bp_only", "osd_only", "both", "neither")), 32)


if __name__ == "__main__":
    unittest.main()
