from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
try:
    import numpy as np
    import sivak_speed as speed
except ModuleNotFoundError as error:
    if error.name not in ('numpy', 'scipy', 'pymatching', 'stim'):
        raise
    raise unittest.SkipTest('Install the Stim training dependencies') from error


class TestSpeedRun(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        result = patch.object(speed, 'RESULT', Path(tmp.name))
        self.folder = result.start()/'r2'
        self.addCleanup(result.stop)
        self.path = self.folder/'P30_d3'
        self.path.mkdir(parents=True)
        self.key = 203_900_000

    def repeat(self, cache):
        def init(env, d, p, folder, **kwargs):
            env.d, env.p, env.cache = d, p, cache
            env.path = folder/f'P{p}_d{d}'
        with patch.object(speed.ArityMemory, '__init__', init):
            return speed.Repeat(3, 30, self.folder, self.key)

    def test_training_key_and_completed_run(self):
        with patch.object(speed, 'train') as train:
            speed.run((2, 3))
            self.assertEqual(train.call_args.kwargs, dict(checkpoint=True, key=self.key))
            self.assertEqual(train.call_args.args[1].keywords['key'], self.key)
            done = self.path/'completed.csv'
            speed.write_csv(done, [dict(d=3, P=30, seed=self.key)])
            speed.run((2, 3))
            speed.write_csv(done, [dict(d=3, P=30, seed=speed.base_seed(1, 3))])
            with self.assertRaises(ValueError):
                speed.run((2, 3))
            train.assert_called_once()

    def test_checkpoint_stream_and_snapshot_ignore_old_counts(self):
        with self.assertRaises(ValueError):
            self.repeat({-1: dict(seed=speed.base_seed(1, 3)+29_999)})
        env = self.repeat({-1: dict(seed=self.key+29_999), 0: dict(failures=77)})
        rates = np.array([.003, .005])
        row = env.measure(rates, 0, self.key+25_000)
        self.assertEqual(row, dict(d=3, P=30, epoch=0, seed=self.key+25_000))
        np.testing.assert_array_equal(np.load(self.path/'rates_0.npy'), rates)

    def test_pilot_candidates_and_observations_use_separate_seeds(self):
        env = self.repeat({})
        agent = SimpleNamespace(mu=np.array([.2, .1]), std=.45)
        rewards = np.arange(2*speed.BATCH).reshape(-1, 2)
        with patch.object(env, 'batch_rewards', return_value=rewards) as batch:
            baseline = env.initial_baseline(agent)
        candidates, seed = batch.call_args.args
        z = np.random.default_rng(self.key+30_000).standard_normal(rewards.shape)
        np.testing.assert_array_equal(candidates, agent.mu+agent.std*z)
        self.assertEqual(seed, self.key+31_000)
        np.testing.assert_array_equal(baseline, rewards.mean(0))
        np.testing.assert_array_equal(np.load(self.path/'baseline.npy'), baseline)

    def test_evaluation_uses_this_snapshot_and_replica(self):
        (self.folder/'window').mkdir()
        rates = np.array([.002, .008])
        np.save(self.path/'rates_100.npy', rates)
        seed = self.key+25_100
        with patch.object(speed, 'sampler') as sampler:
            measure = sampler.return_value.measure
            measure.return_value = dict(d=3, P=30, epoch=100, seed=seed, shots=2**17)
            speed.evaluate((2, 3, 100))
            speed.evaluate((2, 3, 100))
            measure.assert_called_once()
            np.testing.assert_array_equal(measure.call_args.args[0], rates)
            self.assertEqual(measure.call_args.args[1:], (100, seed))
            self.assertEqual(measure.call_args.kwargs, dict(shots=2**17))
        self.assertEqual(speed.read(self.folder/'window', 'd3_100').seed, seed)

    def test_late_uses_pilot_snapshot_and_separate_counts(self):
        self.assertTrue(speed.reuse_late(0, 7, 290))
        self.assertTrue(speed.reuse_late(2, 3, 220))
        self.assertFalse(speed.reuse_late(2, 3, 230))
        self.assertFalse(speed.reuse_late(0, 15, 220))
        self.assertEqual(speed.late_shots(15, 230), 2**23)
        root = self.folder.parent
        (root/'r0'/'late').mkdir(parents=True)
        rates = np.array([.002, .008])
        seed = speed.base_seed(0, 15)+40_240
        with patch.object(speed, 'sampler') as sampler, patch.object(speed.np, 'load', return_value=rates) as load:
            measure = sampler.return_value.measure
            measure.return_value = dict(d=15, P=30, epoch=240, seed=seed, shots=2**24)
            speed.evaluate((0, 15, 240), root, late=True)
            speed.evaluate((0, 15, 240), root, late=True)
            load.assert_called_once_with(speed.OUTPUT/'pilot'/'P30_d15'/'rates_240.npy')
            measure.assert_called_once_with(rates, 240, seed, shots=2**24)
