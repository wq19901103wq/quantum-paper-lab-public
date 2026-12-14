from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
try:
    import numpy as np
    from scipy.sparse import csr_matrix
    import sivak_locality_speed as local
except ModuleNotFoundError as error:
    if error.name not in ('numpy', 'scipy', 'pymatching', 'stim'):
        raise
    raise unittest.SkipTest('Install the Stim training dependencies') from error


class TestLocalitySpeed(unittest.TestCase):
    def test_signatures_keep_multiplicity_times_and_gate_kind(self):
        mask = np.zeros((3, 18), bool)
        mask[0, [0, 1, 17]] = mask[1, [0, 2, 17]] = mask[2, [3, 4, 5]] = True
        env = SimpleNamespace(d=3, n=18, mask=csr_matrix(mask), counts=[9, 9, 11])
        groups = local.strata(env)
        self.assertEqual(groups['1Q', ((3, 9), (3, 9))], [0])
        self.assertEqual(groups['CZ', ((3, 9), (3, 9))], [17])
        self.assertEqual(groups['1Q', ((3, 9),)], [1, 2])
        self.assertEqual(groups['1Q', ((3, 11),)], [3, 4, 5])

    def test_weights_renormalize_within_distance_before_averaging(self):
        groups = [{'a': [0], 'b': [1], 'only_here': [2, 3, 4]},
                  {'a': [0, 1, 2], 'b': [3]}]
        layers, n, original, target = local.common_weights(groups)
        self.assertEqual(layers, ['a', 'b'])
        np.testing.assert_array_equal(n, [2, 4])
        np.testing.assert_allclose(original, [[.5, .5], [.75, .25]])
        np.testing.assert_allclose(target, [.625, .375])
        with self.assertRaises(ValueError):
            local.common_weights([{'a': [0]}, {'b': [0]}])

    def test_negative_progress_and_fit_of_mixture(self):
        traces = np.array([[4., 2., 1.], [1., 3., 4.]])
        np.testing.assert_allclose(local.speed(traces), [7.5, -5.])
        np.testing.assert_allclose(local.speed(traces.mean(axis=0, keepdims=True)), [0.])

    def test_real_distance_three_gate_channels(self):
        from sivak_stim import SOURCE
        if not SOURCE.is_dir():
            self.skipTest('Missing upstream XZZX modules')
        groups = local.strata(local.Memory(3, 30))
        self.assertEqual(len(groups), 15)
        self.assertEqual(sum(len(v) for (kind, _), v in groups.items() if kind == 'CZ'), 24)
        self.assertEqual(sorted(i for v in groups.values() for i in v), list(range(41)))
