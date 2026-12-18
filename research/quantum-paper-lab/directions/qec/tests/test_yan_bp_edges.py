import json, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import yan_bp_edges as y


class EdgeTests(unittest.TestCase):
    def test_independent_replay(self):
        records = [json.loads((y.HERE / f"d{d}.json").read_text()) for d in (3, 5)]
        result = y.compare(records)
        self.assertEqual(result["shots"], 300000)
        for row in result["comparison"]:
            parts = next(r["repeats"] for r in records if r["d"] == row["d"])
            kind = "osd" if row["algorithm"] == "BP+OSD" else "bp"
            errors = sum(r[kind + "_errors"] for r in parts)
            self.assertAlmostEqual(row["mean_pct"], errors / 1500.0)
            self.assertFalse(row["within_descriptive_tolerance"])
            if kind == "osd":
                self.assertEqual(row["residual_nonzero_pct"], 0.0)
        records[0]["repeats"][1]["seed"] = 12
        with self.assertRaises(ValueError):
            y.compare(records)

    def test_shared_parent(self):
        import numpy as np
        from types import SimpleNamespace
        from scipy.sparse import csc_matrix

        # Two edge flips share one hyperedge, so their marginal priors
        # include XOR cancellation. Independence holds only between parents.
        a = csc_matrix([[1, 1, 0], [1, 0, 1]])
        m = SimpleNamespace(
            hyperedge_to_edge_matrix=a,
            check_matrix=a,
            observables_matrix=csc_matrix([[0, 1, 1]]),
            edge_check_matrix=csc_matrix(np.eye(2, dtype=int)),
            edge_observables_matrix=csc_matrix([[1, 1]]),
            priors=np.array([0.1, 0.2, 0.3]),
        )
        np.testing.assert_allclose(y.marginal(m).priors, [0.26, 0.34])
        m.observables_matrix = csc_matrix([[1, 1, 1]])
        with self.assertRaises(ValueError):
            y.marginal(m)
