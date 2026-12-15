import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import peters_update as update


class PetersUpdateTests(unittest.TestCase):
    def test_equal_seed_weight_not_pooled(self):
        self.assertEqual(update.seed_mean([[1, np.nan],[3,5]]), 2.5)

    def test_opposing_force_and_minimum_support(self):
        v = np.tile([.15, -.15], 150)
        f = -3*np.sign(v)
        self.assertAlmostEqual(update.kernel(v, f, [.15])[0], 3)
        self.assertTrue(np.isnan(update.kernel(v[:-1], f[:-1], [.15])[0]))
        self.assertTrue(np.isnan(update.kernel(v, f, [.25])[0]))

    def test_masks_and_keys(self):
        ref = {'a':np.array([np.nan, 1.]), 'b':np.array('noise')}
        self.assertEqual(update.compare_bundle(ref, ref), [])
        self.assertEqual(update.compare_bundle(ref, dict(ref, a=np.array([1.,np.nan]))), ['a'])
        with self.assertRaises(ValueError):
            update.compare_bundle(ref, {})

    def test_cutoff_is_not_a_peak(self):
        with self.assertRaises(ValueError):
            update.summarize_curve(None, None, np.array([1,2,np.nan]))

    def test_episode_ids(self):
        with self.assertRaises(ValueError):
            update.reward_summary({'episode_seeds': np.arange(1000)})
