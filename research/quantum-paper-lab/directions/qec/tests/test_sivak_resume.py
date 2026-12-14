from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
try:
    import numpy as np
    import sivak_static as sim
    import sivak_threshold as threshold
    from sivak_stim import SOURCE
except ModuleNotFoundError as error:
    if error.name not in ('numpy', 'scipy', 'pymatching', 'stim'):
        raise
    raise unittest.SkipTest('Install the Stim training dependencies') from error


@unittest.skipUnless(SOURCE.is_dir() and (threshold.PAIRED/'joint.csv').is_file(),
                     'Prepare the upstream modules and arity calibration first')
class TestResume(unittest.TestCase):
    @patch.multiple(sim, EPOCHS=30, BATCH=4, SHOTS=128)
    def test_resume_when_csv_is_ahead_of_adam(self):
        save = np.savez

        def interrupted(path, **state):
            if state['epoch'] == 20:
                raise InterruptedError
            save(path, **state)

        with TemporaryDirectory() as full, TemporaryDirectory() as resumed:
            threshold.run((Path(full), 3, 30))
            job = (Path(resumed), 3, 30)
            a, b = Path(full)/'P30_d3', Path(resumed)/'P30_d3'
            with patch.object(np, 'savez', interrupted), self.assertRaises(InterruptedError):
                threshold.run(job)
            with np.load(b/'state.npz') as state:
                self.assertEqual(state['epoch'], 10)
            self.assertEqual(threshold.read(b, 'training').epoch[-1], 19)
            self.assertEqual(threshold.read(b, 'evaluation').epoch[-1], 20)
            self.assertFalse((b/'completed.csv').exists())

            with patch.object(sim.Policy, 'update', autospec=True, side_effect=sim.Policy.update) as update:
                threshold.run(job)
                self.assertEqual(update.call_count, 20)
            for name in ('training.csv', 'evaluation.csv'):
                self.assertEqual((a/name).read_bytes(), (b/name).read_bytes())
            with np.load(a/'state.npz') as expected, np.load(b/'state.npz') as actual:
                for key in ('epoch', 'params', 'm', 'v'):
                    np.testing.assert_array_equal(expected[key], actual[key])

    @patch.object(sim, 'SHOTS', 128)
    def test_uneven_chunks_keep_candidate_order_and_seeds(self):
        with TemporaryDirectory() as folder:
            env = threshold.ArityMemory(3, 30, Path(folder))
            candidates = np.random.default_rng(4).normal(size=(7, env.model.n_params))
            expected = env.batch_rewards(candidates, 123)
            env.pool, env.workers = SimpleNamespace(map=map), 3
            np.testing.assert_array_equal(env.batch_rewards(candidates, 123), expected)
