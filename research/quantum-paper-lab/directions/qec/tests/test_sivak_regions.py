"""Check translated neighbourhoods with the training mask and a forward Stim DEM."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
try:
    import numpy as np
    import stim
    from sivak_regions import _neighbourhoods, mapping, matched_region, strict_pairs
    from sivak_scaling import detector_gates
    from sivak_stim import SOURCE, dependencies, odd_probabilities
except ModuleNotFoundError as error:
    if error.name not in ('stim', 'numpy'):
        raise
    raise unittest.SkipTest('Install the Stim environment') from error


class TestRegions(unittest.TestCase):
    def test_same_mask_does_not_imply_same_reward(self):
        def region(reset='R', operations='Y 0', measure='M'):
            c = stim.Circuit(f'{reset} 0\nTICK\n{operations}\nTICK\n{measure} 0\n'
                             'DETECTOR(0,0,0) rec[-1]')
            return _neighbourhoods(c, {}, [0], 0)

        _, signature, mask = region()
        for _, altered, other in (region('RX', 'Y 0', 'MX'), region('RX', 'H 0'),
                                  region(operations='TICK\nY 0'),
                                  region(operations='Y 0\nTICK\nY 0')):
            self.assertEqual(mask, other)
            self.assertNotEqual(signature, altered)

    @unittest.skipUnless(SOURCE.is_dir(), 'Prepare the three upstream modules first')
    def test_neighbouring_updates(self):
        depth, _, inputs = matched_region()
        self.assertEqual(inputs, 745)
        self.assertEqual([int((depth >= k).sum()) for k in range(1, 5)], [467, 139, 3, 0])

    @unittest.skipUnless(SOURCE.is_dir(), 'Prepare the three upstream modules first')
    def test_full_neighbourhoods(self):
        channels, rewards = strict_pairs()
        ids = mapping()
        self.assertEqual(len(set(ids)), 961)
        self.assertTrue(np.all((ids >= 0) & (ids < 1289)))
        self.assertEqual(channels.shape, (467, 2))
        self.assertEqual(rewards.shape, (100, 2))
        for pairs in (channels, rewards):
            for column in pairs.T:
                self.assertEqual(len(set(column)), len(column))
        np.testing.assert_array_equal(ids[channels[:, 0]], channels[:, 1])
        self.assertNotIn(0, channels[:, 0])  # Corner has two rewards versus four.

        circuit, noise, _ = dependencies()
        p = np.random.default_rng(7).uniform(.0001, .002, 1289)

        def evaluate(d, rates, gates, groups):
            ideal = circuit.surface_code_XZZX(d, 10, 'X')
            locations = {}
            mask = np.zeros((d*d-1, len(rates)), dtype=bool)
            group = np.empty(ideal.num_detectors, dtype=int)
            for i, xy, affected in detector_gates(d, ideal, noise):
                group[i] = locations.setdefault(xy, len(locations))
                mask[group[i], affected] = True
            used = mask[:, gates]
            np.testing.assert_array_equal(np.flatnonzero(used.any(axis=1)), sorted(groups))
            prob = odd_probabilities(noise.add_learnable_noise(d, ideal, rates))
            return used[groups], np.concatenate([prob[group == i] for i in groups])

        a, x = evaluate(13, p[ids], channels[:, 0], rewards[:, 0])
        b, y = evaluate(15, p, channels[:, 1], rewards[:, 1])
        np.testing.assert_array_equal(a, b)
        self.assertEqual(len(x), 1000)
        np.testing.assert_allclose(x, y, atol=1e-14, rtol=0)
