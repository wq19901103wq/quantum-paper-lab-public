import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import yan_mlp_large_compare as mlp


def history():
    rows = []
    for i in range(1, 101):
        lr = 1e-4*i if i <= 5 else 1e-6+4.99e-4*math.cos(math.pi/2*min(1, (4*i-21)/300))**2
        rows.append(dict(epoch=i, model='mlp', seed=17, selection_ler=1-49165/50000,
                         train_loss=.045, selection_loss=.038, lr=lr, best_epoch=1, patience=i-1))
    return rows


class TestLargeMLP(unittest.TestCase):
    def test_diamond_and_log_axis(self):
        for k, pct in zip(('mean', 'min', 'max', 'MWPM'), (1.676666, 1.6620005, 1.703985, 1.66)):
            self.assertAlmostEqual(mlp.percentage(mlp.Y[k]), pct, places=6)
        self.assertTrue(mlp.compare('MWPM', 1.67)['within'])
        self.assertIsNone(mlp.compare('min', 1.74)['within'])
        self.assertFalse(mlp.compare('mean', 2.)['within'])
        self.assertGreater(mlp.compare('mean', 1.87)['tolerance_pp'], .24)

    def test_integer_recovery_schedule_and_stopping(self):
        rows = history()
        self.assertEqual(mlp.evaluate(rows, 17), (1, 835))
        self.assertEqual(mlp.evaluate(rows[:7], 17, complete=False), (1, 835))
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            mlp.evaluate(rows[:99], 17)
        for diff in [dict(selection_ler=.01671), dict(lr=.0004), dict(model='cnn'),
                     dict(epoch=2), dict(best_epoch=2), dict(selection_loss=float('nan'))]:
            with self.subTest(diff=diff), self.assertRaises(ValueError):
                mlp.evaluate([dict(rows[0], **diff)]+rows[1:], 17)

    def test_unfinished_raw_output(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root/'run.json').write_text(json.dumps(dict(status='running')))
            with self.assertRaisesRegex(ValueError, 'incomplete'):
                mlp.summarize(root, root)

    def test_architecture_and_source(self):
        self.assertEqual(mlp.CONFIG['train']['weight_decay'], .0001)
        self.assertEqual(mlp.CONFIG['architecture']['hidden_dim'], 1024)
        self.assertEqual(mlp.CONFIG['parameters'], 12648449)
        with self.assertRaises(ValueError):
            mlp.check_signature(dict(ratio=.5))

    def test_archived_seeds(self):
        if (mlp.HERE/'records.json').exists():
            result = mlp.summarize(mlp.HERE)
            self.assertEqual([r['seed'] for r in result['records']], [17, 29, 43])
            self.assertEqual(result['independent_mwpm_pct'], 1.59)
            self.assertFalse(result['paper_reproduced'])
        else:
            with self.assertRaises(FileNotFoundError):
                mlp.summarize(mlp.HERE)
