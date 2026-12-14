"""Replay in a disposable folder, with neither checkpoints nor training code."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parents[1] / 'scripts'))
import ensemble_two_parameter_compare as grid
import ensemble_optomech_compare as opt


class ReplayTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def copy(self, src, *names):
        dest = self.root / src.name
        dest.mkdir()
        for name in names:
            shutil.copyfile(src / name, dest / name)
        return dest

    def test_grid(self):
        src = grid.RESULT
        dest = self.copy(src, 'run.json', 'test-grid.npz')
        with patch.object(grid, 'RESULT', dest), patch.object(grid, 'plot'):
            grid.main(replay=True)
            expected = json.loads((src/'metrics.json').read_text())
            actual = json.loads((dest/'metrics.json').read_text())
            for method in ('paper_ensemble_vs_retraining', 'paper_bayes_vs_cache'):
                for key, value in expected[method].items():
                    self.assertAlmostEqual(actual[method][key], value, places=12)
            (dest/'test-grid.npz').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'Archived input'):
                grid.main(replay=True)
        self.assertEqual((src/'run.json').read_bytes(), (dest/'run.json').read_bytes())

    def test_optomechanics(self):
        src = opt.RESULT
        dest = self.copy(src, 'run.json', 'cnn-results.json', 'labels.json',
                         'paper-fig11.png', 'cnn-predictions.npz')
        self.copy(src.parent/'ensemble-optomech-abc-20261102',
                  'metrics.json', 'run.json', 'predictions.npz')
        with patch.object(opt, 'plot'):
            result = opt.compare(dest, replay=True)
        expected = json.loads((src/'metrics.json').read_text())
        for key in ('cnn', 'abc'):
            self.assertEqual(result[key].keys(), expected[key].keys())
        for a, b in zip(result['points'], expected['points'], strict=True):
            for key in ('cnn_local', 'abc_local', 'abc_common_rmse'):
                self.assertAlmostEqual(a[key], b[key], places=12)
        self.assertEqual((src/'run.json').read_bytes(), (dest/'run.json').read_bytes())
        (dest/'cnn-predictions.npz').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'predictions'):
            opt.compare(dest, replay=True)
