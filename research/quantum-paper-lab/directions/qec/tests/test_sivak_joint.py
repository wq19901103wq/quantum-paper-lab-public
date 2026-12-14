from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
try:
    import numpy as np
    from scipy.stats import binom
    import stim
    import sivak_bound as bound
    import sivak_floor as floor
    from sivak_joint import pattern, setup
    from sivak_stim import SOURCE
except ModuleNotFoundError as error:
    if error.name not in ('numpy', 'scipy', 'pymatching', 'stim'):
        raise
    raise unittest.SkipTest('Install the Stim training dependencies') from error


class TestJoint(unittest.TestCase):
    def test_repeated_targets_checked_individually(self):
        class Circuit:
            def noisy(self, rates):
                return self

            def detector_error_model(self):
                return stim.DetectorErrorModel('error(0.2) D0\nerror(0.1) D0')

        items = floor.mechanisms(Circuit(), None, True)
        self.assertEqual([p for _, p in items], [.2, .1])
        with patch.object(floor, 'mechanisms', side_effect=[items, items[::-1]]):
            with self.assertRaises(ValueError):
                floor.check_order(None, None, None)

    def test_binomial_interval_and_tail(self):
        lo, hi = np.array([0., .001]), np.array([.004, .01])
        maximum, _ = bound.weights(500, lo, hi)
        self.assertAlmostEqual(maximum[1, 0], binom.pmf(1, 500, .002))
        _, upper, tail = bound.envelope((599, 240), [], (lo, hi), (lo, hi))
        np.testing.assert_allclose(upper, tail)
        np.testing.assert_allclose(np.diag(tail), binom.sf(bound.MAX_FAULTS, 839, hi))

    @unittest.skipUnless(SOURCE.is_dir(), 'Prepare upstream circuit and noise modules')
    def test_dem_axes_and_signatures(self):
        env, _, _, _ = setup(3)
        c = env.noisy(pattern(env, 2))
        groups = bound.signatures(c)
        self.assertEqual([len(group) for group in groups], [599, 240])
        for decompose in (False, True):
            for flatten in (False, True):
                dem = c.detector_error_model(decompose_errors=decompose, flatten_loops=flatten).flattened()
                counts, _ = bound.multiplicities(groups, dem, .001, .002)
                numerator = sum(n*bound.parity(.001, .002, i, j) for (i,j), n in counts.items())
                total = sum(op.args_copy()[0] for op in dem if op.type == 'error')
                self.assertLessEqual(numerator, total+1e-12)
                self.assertEqual(sum(counts.values()), 1003)

    @unittest.skipUnless(SOURCE.is_dir(), 'Prepare upstream circuit and noise modules')
    def test_controlled_channels_leave_background_fixed(self):
        env, extra, _, _ = setup(3, True)
        base = .1*pattern(env, 10)
        self.assertEqual(env.noisy(base), env.si1000(env.ideal, .001))

        def channels(c):
            for op in c.flattened():
                if op.name in ('DEPOLARIZE1', 'DEPOLARIZE2', 'M', 'X_ERROR') and op.gate_args_copy():
                    for t in op.targets_copy():
                        yield op.name, t.value, op.gate_args_copy()[0]

        before = list(channels(env.noisy(base)))
        after = list(channels(env.noisy(base+extra)))
        self.assertEqual(len(before), len(after))
        changed = [(op, q, y-x) for (op, q, x), (_, _, y) in zip(before, after) if x != y]
        controlled = list(channels(env.noisy(extra[:-1])))
        self.assertEqual([a[:2] for a in changed], [a[:2] for a in controlled])
        np.testing.assert_allclose([x[2] for x in changed], [x[2] for x in controlled])
        floor.check_order(env, base, base+extra)
