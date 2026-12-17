import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import yan_mlp_d5 as d5


class TestLargeMLPD5(unittest.TestCase):
    def test_paper_readout_and_limits(self):
        expected = (74.206026, 75.839496, 75.839496-.37422*8.934324, 151.765741)
        for key, y in zip(('mean', 'min', 'max', 'MWPM'), expected):
            self.assertAlmostEqual(d5.Y[key], y)
            self.assertGreater(d5.percentage(y), 0)
        self.assertEqual(d5.percentage(166.108845), 1)
        self.assertEqual(d5.percentage(71.366819), 8)
        for key, value in zip(('mean', 'min', 'max', 'MWPM'), (7.516686, 7.251970, 7.804151, 1.369998)):
            self.assertAlmostEqual(d5.percentage(d5.Y[key]), value, places=6)
        for key, value, bound in [('mean', 7.516686, .583205), ('MWPM', 1.369998, .235672)]:
            self.assertAlmostEqual(d5.compare(key, value)['tolerance_pp'], bound, places=6)
            self.assertTrue(d5.compare(key, value+bound-.0001)['within'])
            self.assertFalse(d5.compare(key, value+bound+.0001)['within'])
        self.assertIsNone(d5.compare('max', 1.5)['within'])

    def test_raw_requires_correct_run_signature(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as td:
            folder = Path(td)
            (folder/'run.json').write_text('{"status":"passed","exit_code":0,"signature":{"distance":3}}')
            with self.assertRaisesRegex(ValueError, 'unexpected source'):
                d5.summarize(folder, source=folder)
            (folder/'run.json').write_text('{"status":"running"}')
            with self.assertRaisesRegex(ValueError, 'training incomplete'):
                d5.summarize(folder, source=folder)

    def test_paired_shots_and_baseline(self):
        row = dict(shots=50000, errors=1000, mwpm_errors=679, ler=.02, mwpm_ler=679/50000,
                   paired_neural_only_wrong=600, paired_mwpm_only_wrong=279, paired_both_wrong=400)
        d5.validate_counts(row, d5.DATA['selection']['mwpm_errors'])
        for field in ('shots', 'errors', 'mwpm_errors', 'paired_both_wrong', 'ler'):
            with self.subTest(field=field), self.assertRaises(ValueError):
                d5.validate_counts(dict(row, **{field: row[field]+1}), 679)
        with self.assertRaises(ValueError):
            d5.validate_counts(row, d5.DATA['final']['mwpm_errors'])

    def test_archive_and_selection(self):
        if not (d5.HERE/'records.json').is_file():
            with self.assertRaises(FileNotFoundError):
                d5.summarize(d5.HERE)
            return
        from unittest.mock import patch
        result = d5.summarize(d5.HERE)
        self.assertEqual(result, d5.read(d5.HERE/'metrics.json'))
        self.assertEqual([r['seed'] for r in result['records']], [17, 29, 43])
        self.assertAlmostEqual(result['comparisons'][-1]['local_pct'], 1.358)
        self.assertAlmostEqual(result['independent_mwpm_pct'], 1.468)
        read = d5.read
        for case in ('missing', 'wrong_epoch', 'other_data'):
            records = read(d5.HERE/'records.json')
            if case == 'missing':
                records.pop()
            elif case == 'wrong_epoch':
                records[0]['best_epoch'] += 1
            else:
                records[0]['sets']['final'] = records[0]['sets']['selection']
            with self.subTest(case=case), patch.object(d5, 'read', side_effect=lambda f: (
                    records if f.name == 'records.json' else read(f))), self.assertRaises(ValueError):
                d5.summarize(d5.HERE)

    def test_signature_data_and_architecture(self):
        self.assertEqual(d5.CONFIG['parameters'], 12746753)
        self.assertEqual(d5.CONFIG['architecture']['hidden_dim'], 1024)
        self.assertEqual(d5.CONFIG['train']['d'], 5)
        self.assertEqual(d5.DATA['selection']['mwpm_errors'], 679)
        self.assertEqual(d5.DATA['final']['mwpm_errors'], 734)
        sig = dict(models=['mlp'], seeds=d5.SEEDS, distance=5, ratio=1., train_shots=100000,
                   test_shots=50000, data_seed=20261102, batch_size=16384, microbatch=512,
                   eval_batch=1024, epochs=100, max_epochs=150, threads=1,
                   source_commit=d5.BASE['source'], runner_sha256=d5.BASE['files']['run_author_neural.py'],
                   source_hashes={k: d5.BASE['files'][k] for k in ('__init__.py', 'compression.py', 'data.py', 'models.py', 'train.py')})
        d5.check_signature(sig)
        sig['distance'] = 3
        with self.assertRaises(ValueError):
            d5.check_signature(sig)


if __name__ == '__main__':
    unittest.main()
