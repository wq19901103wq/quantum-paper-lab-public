import csv
import json
from pathlib import Path
import sys
import unittest

import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector, Operator

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import tacchino_perceptron as model
from tacchino_figures import extract


class Perceptron(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref = json.loads((model.OUT/"reference.json").read_text())

    def test_source_guards_and_patterns(self):
        with self.assertRaises(FileNotFoundError):
            extract(model.OUT)
        self.assertEqual(int(self.ref["weight"], 2), 626)
        self.assertEqual([int(x["bits"], 2) for x in self.ref["inputs"]],
                         [0x0270, 0xfdad, 0x0242, 0xfd9d, 0xc048, 0x3dff, 0x9100, 0x8842])
        with self.assertRaises(ValueError):
            model.bits(16, 2)

    def test_figure2_and_3c(self):
        for n, label, masks in [
            (4, 0xc000, [8, 4, 2, 6, 10, 12, 14]),
            (4, 0x3800, [4, 2, 5, 10, 12, 7, 13, 15]),
            (2, 11, [1, 3]), (2, 7, [1, 2, 3])
        ]:
            x = model.bits(label, n)
            self.assertCountEqual(model.hyperedges(x), masks)
            for method in ("HSGS", "SF"):
                qc = QuantumCircuit(n+1)
                qc.h(range(n))
                model.encode(qc, x, method)
                actual = Statevector.from_instruction(qc).data
                sign = (-1)**int(x[0]) if method == "HSGS" else 1
                # A common wire reversal in input and weights would preserve probabilities.
                np.testing.assert_allclose(actual[:2**n], sign*(1-2*x)/np.sqrt(len(x)), atol=1e-12)
                np.testing.assert_allclose(actual[2**n:], 0, atol=1e-12)

    def test_multicontrolled_phase(self):
        correct, other = QuantumCircuit(3), QuantumCircuit(3)
        model.phase(correct, 7)
        other.mcrz(-np.pi, [0, 1], 2)
        np.testing.assert_allclose(Operator(correct).data, np.diag([1]*7+[-1]), atol=1e-12)
        self.assertFalse(Operator(correct).equiv(Operator(other)))
        self.assertAlmostEqual(abs(Operator(other).data[3, 3]-1), np.sqrt(2))

    def test_figure3_matrix(self):
        with (model.OUT/"fig3.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 256)
        self.assertEqual({(int(r["input"]), int(r["weight"])) for r in rows}, set(np.ndindex(16, 16)))
        failures, boundary = 0, 0
        for r in rows:
            i, w = int(r["input"]), int(r["weight"])
            p = (4-2*(i^w).bit_count())**2/16
            for k in ("sf", "hsgs", "classical"):
                self.assertLess(abs(float(r[k])-p), model.TOL)
            self.assertEqual(p==1, i in (w, 15-w))
            self.assertEqual(p==1, float(r["bar"])>.5)
            self.assertAlmostEqual(float(r["bar"]), self.ref["activation"][i][w])
            boundary += p == .25
            failures += abs(p-float(r["bar"])) > .005
        self.assertEqual((boundary, failures), (128, 40))

    def test_figure4_counts(self):
        with (model.OUT/"fig4.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 8)
        self.assertEqual([int(r["paper_ones"]) for r in rows],
                         [6284,6249,4554,6355,131,526,0,1109])
        for row, item in zip(rows, self.ref["inputs"], strict=True):
            self.assertEqual(f'{int(row["paper_ones"])/8192:.4f}', f'{item["qalg"]:.4f}')
            p = (1-(int(item["bits"], 2)^626).bit_count()/8)**2
            self.assertLessEqual(abs(p-item["exact"]), .00005)
            self.assertEqual(row["bits"], item["bits"])
            self.assertLess(abs(p-float(row["hsgs"])), model.TOL)
            self.assertLess(abs(p-float(row["sf"])), model.TOL)
            lo, hi = model.interval(p, 16)
            for value, tol in [(int(row["ones"])/8192, 0), (item["qalg"], .00005)]:
                self.assertTrue(lo-tol <= value <= hi+tol)
                self.assertEqual(value>.5, p>.5)

    def test_sf_raw_vs_complement(self):
        x = model.bits(65535, 4)
        qc = QuantumCircuit(5)
        model.encode(qc, x, "SF")
        self.assertEqual(qc.count_ops()["mcx"], 16)
        self.assertEqual(len(list(model.hyperedges(x))), 0)
        self.assertTrue(Operator(qc).equiv(Operator(QuantumCircuit(5))))
        totals = json.loads((model.OUT/"metrics.json").read_text())["exhaustive"]
        self.assertEqual((totals["sf_raw_max"], totals["sf_raw_mean"]), (16, 8))
        self.assertEqual((totals["sf_complement_max"], totals["sf_complement_mean"]), (8, 6.428955078125))
        self.assertEqual(totals["hsgs_full_max"], 1)

    def test_threshold_both_polarities(self):
        w = model.bits(626, 4)
        for d in range(17):
            x = model.bits(626^((1<<d)-1), 4)
            y = model.ideal(model.circuit(x, w))
            self.assertLess(abs(y-(1-d/8)**2), model.TOL)
            self.assertEqual(y>.5, min(d,16-d) <= 2)
        metrics = json.loads((model.OUT/"metrics.json").read_text())["exhaustive"]
        self.assertEqual(metrics["total"], 65536)
        self.assertEqual(metrics["positive"], 2*(1+16+120))
        self.assertEqual(metrics["wrong"], 0)
