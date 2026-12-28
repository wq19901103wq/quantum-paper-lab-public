import csv
import itertools
import json
from pathlib import Path
import sys
import unittest

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import repetition_neural as r
from repetition_report import compare

OUT = ROOT / 'results/repetition-neural-20261229'


class DecoderTests(unittest.TestCase):
    def test_circuit_and_baseline(self):
        for d in (3, 5, 7, 11):
            c = r.memory(d, 0.05).flattened()
            self.assertEqual(c.num_detectors, 6 * (d - 1))
            noisy = [i for i in c if i.name == 'DEPOLARIZE2']
            self.assertEqual(sum(len(i.targets_copy()) for i in noisy) // 2, 10 * (d - 1))
            self.assertEqual(c.num_observables, 1)
            x, y = r.sample(d, 0, 250, 50)
            self.assertFalse(x.any() or y.any())
            self.assertFalse(r.matcher(d, 0.05).decode_batch(x).any())

    def test_split(self):
        x, y = r.sample(5, 0.05, 5000, 500000)
        for extra, sizes in [(False, [3200, 800, 1000]), (True, [4000, 1000, 0])]:
            parts = r.split(y, 500001, extra)
            self.assertEqual(list(map(len, parts)), sizes)
            np.testing.assert_array_equal(sorted(np.concatenate(parts)), np.arange(len(y)))
            for ids in parts:
                self.assertLessEqual(abs(y[ids].sum() - len(ids) * y.mean()), 1)

    def test_tied_scores(self):
        p = np.array([0.2, 0.2, 0.5, 0.5, 0.8])
        for lab in itertools.product([0, 1], repeat=len(p)):
            y = np.array(lab, dtype=bool)
            t = r.threshold(p, y)
            self.assertEqual(sum((p > t) != y), min(sum((p > k) != y) for k in [0, 0.35, 0.65, 1]))
        self.assertEqual(r.threshold(p[:2], np.array([True, False])), 1.0)

    def test_uninformative_accuracy(self):
        y = np.arange(1000) < 8
        scores = r.metrics(y, np.zeros_like(y), np.zeros(len(y)))
        self.assertEqual(
            [scores[k] for k in ['accuracy', 'f1', 'recall', 'balanced', 'auc']], [99.2, 0, 0, 0.5, 0.5]
        )

    def test_scalar_symmetry(self):
        torch.manual_seed(613)
        x = torch.eye(24)
        # Same number of detections but distinct detector locations.
        with torch.inference_mode():
            for model in ('Transformer-bit-nopos', 'Transformer-bit', 'Transformer-nopos'):
                z = r.network(model, 5).eval()(x)
                spread = float(z.max() - z.min())
                if model == 'Transformer-bit-nopos':
                    self.assertLess(spread, 1e-6)
                else:
                    self.assertGreater(spread, 1e-4)


class ArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((OUT / 'metrics.json').read_text())

    def test_all_fits_and_stops(self):
        fits = [m for run in self.data['runs'] for m in run['fit'].values()]
        self.assertEqual(len(fits), 157)
        for fit in fits:
            losses = fit['val_loss']
            self.assertEqual(fit['best_epoch'], 1 + int(np.argmin(losses)))
            self.assertEqual(len(losses), min(100, fit['best_epoch'] + 15))
            self.assertTrue(
                all(i - int(np.argmin(losses[: i + 1])) < 15 for i in range(len(losses) - 1))
            )

    def test_paired_counts_and_drift(self):
        tests = [t for run in self.data['runs'] for t in run.get('drift', [])]
        self.assertEqual(len(tests), 15)
        for run in self.data['runs'] + tests:
            mw = run['scores']['MWPM']
            for model, a in run['scores'].items():
                self.assertEqual(a['tp'] + a['fn'], mw['tp'] + mw['fn'])
                self.assertEqual(a['n'], mw['n'])
                if 'auc' in a:
                    self.assertEqual(
                        a['errors'] - mw['errors'], a['wrong_only_network'] - a['wrong_only_matching']
                    )
        self.assertEqual(
            len({r['test_sha256'] for r in self.data['runs'] if r['family'].startswith('scale')}), 1
        )

    def test_archive_comparison(self):
        rows = list(compare(self.data['runs'], self.data['timing']))
        self.assertEqual(len(rows), 172)
        with (OUT / 'comparison.csv').open() as stream:
            self.assertEqual(
                list(csv.DictReader(stream)), [{k: str(v) for k, v in row.items()} for row in rows]
            )

    def test_regenerate_frozen_matching(self):
        # Stim's bit stream can differ with the SIMD architecture. Compare
        # to archived counts only when the test stream is identical.
        matched = 0
        for run in self.data['runs']:
            if 'drift' not in run:
                continue
            frozen = r.matcher(5, 0.05)
            for trial in run['drift']:
                x, y = r.sample(5, trial['p'], 10000, trial['stim_seed'])
                if r.fingerprint(x, y) != trial['test_sha256']:
                    continue
                matched += 1
                self.assertEqual(
                    r.metrics(y, frozen.decode_batch(x)[:, 0].astype(bool)), trial['scores']['MWPM']
                )
        if not matched:
            self.skipTest('Different Stim sample stream')
        self.assertEqual(matched, 15)

    def test_exact_distribution(self):
        from repetition_exact import distribution

        raw = json.loads((OUT / 'd3_exact.json').read_text())
        x, joint = distribution(0.05)
        self.assertEqual(len(np.unique(x, axis=0)), 4096)
        self.assertAlmostEqual(float(joint.sum()), 1.0)
        mw = r.matcher(3, 0.05).decode_batch(x).ravel().astype(bool)
        self.assertAlmostEqual(float(100 * np.where(mw, joint[0], joint[1]).sum()), raw['mwpm_percent'])
        self.assertLessEqual(raw['bayes_percent'], raw['mwpm_percent'] + 1e-12)
        self.assertEqual(len(raw['fits']), 5)

    def test_batch_probe(self):
        values = json.loads((OUT / 'd5_batch.json').read_text())
        for name in ('MLP', 'MWPM'):
            self.assertEqual(len(values[name]), 200)
            self.assertGreater(min(values[name]), 0)
        self.assertEqual(sum(x < y for x, y in zip(values['MLP'], values['MWPM'])), 3)
