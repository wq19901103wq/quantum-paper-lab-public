import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import yan_large_compare as yan


def example_history(n=100):
    return [dict(seed=17, epoch=i, step=i*4, errors=900, best_epoch=1, patience=i-1)
            for i in range(1, n+1)]


class TestFigure3a(unittest.TestCase):
    def test_digitization(self):
        self.assertAlmostEqual(yan.percentage(166.108845), 1.4)
        self.assertAlmostEqual(yan.percentage(71.367), 2)
        self.assertAlmostEqual(yan.percentage(yan.Y['mean']), 1.84467, places=4)
        self.assertAlmostEqual(yan.percentage(yan.Y['MWPM']), 1.66, places=4)
        self.assertTrue(yan.compare('MWPM', 1.67)['within'])
        self.assertIsNone(yan.compare('max', 1.9)['within'])

    def test_small_and_partial_excluded(self):
        sig = yan.read(yan.HERE/'signature.json')
        yan.check_signature(sig)
        sig['train']['ratio'] = .5
        with self.assertRaises(ValueError):
            yan.check_signature(sig)
        for seeds in ([], [17], [17, 17, 43]):
            with tempfile.TemporaryDirectory() as d:
                data = Path(d)
                (data/'signature.json').write_bytes((yan.HERE/'signature.json').read_bytes())
                (data/'records.json').write_text(json.dumps([dict(seed=s) for s in seeds]))
                with self.assertRaisesRegex(ValueError, 'three'):
                    yan.summarize(data)

    def test_stopping_and_ties(self):
        self.assertEqual(yan.evaluate_history(example_history(), 17), (1, 900))
        for n in (76, 99, 101):
            with self.assertRaises(ValueError):
                yan.evaluate_history(example_history(n), 17)
        rows = example_history()
        rows[-1].update(errors=899, best_epoch=100, patience=0)
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            yan.evaluate_history(rows, 17)
        for i in range(101, 111):
            rows.append(dict(seed=17, epoch=i, step=i*4, errors=899, best_epoch=100, patience=i-100))
        self.assertEqual(yan.evaluate_history(rows, 17), (100, 899))

    def test_counts(self):
        counts = dict(shots=50000, errors=900, mwpm_errors=835, ler=.018, mwpm_ler=.0167,
                      paired_neural_only_wrong=100, paired_mwpm_only_wrong=35, paired_both_wrong=800)
        yan.validate_counts(counts, 835)
        with self.assertRaises(ValueError):
            yan.validate_counts(counts, 795)

    @unittest.skipUnless((yan.HERE/'records.json').is_file(), 'no completed seeds yet')
    def test_archived_results(self):
        records = yan.read(yan.HERE/'records.json')
        if len(records) < 3:
            with self.assertRaises(ValueError):
                yan.summarize(yan.HERE)
        else:
            self.assertEqual(len(yan.summarize(yan.HERE)['comparisons']), 4)
