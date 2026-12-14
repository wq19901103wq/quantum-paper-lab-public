from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
try:
    import numpy as np
    import sivak_stim as sim
except ModuleNotFoundError as error:
    if error.name not in ('stim', 'numpy'):
        raise
    raise unittest.SkipTest('Install the Stim environment') from error


class TestSteering(unittest.TestCase):
    def test_cumulative_gain(self):
        # The first epoch has zero denominator. Its exploration still counts.
        e = dict(fixed=[10,20], optimal=[10,10], stochastic=[12,13], mean=[10,10])
        self.assertEqual(sim.improvement(e), .5)
        self.assertEqual(sim.improvement(e, 'mean'), 1)
        self.assertEqual(sim.improvement(e, 'fixed'), 0)
        e['stochastic'] = [14,18]
        self.assertAlmostEqual(sim.improvement(e), -.2)
        with self.assertRaises(ValueError):
            sim.improvement(dict(e, optimal=e['fixed']))

    def test_policy_gradient(self):
        rng = np.random.default_rng(2)
        p = sim.Policy()
        z = rng.normal(size=(32,sim.N))
        a = p.mu + p.std*z
        mask = rng.random((8,sim.N)) < .3
        r = -rng.uniform(0,.2,size=(len(a),8))
        beta = .001
        g = p.gradient(z,r,mask,beta)
        def objective(x):
            m,s,b = np.split(x,[sim.N,2*sim.N])
            ratio = np.log(p.std/s) + .5*(z*z-((a-m)/s)**2)
            weights = np.exp(ratio @ mask.T)
            return (((r-p.base)*weights-(r-b)**2).sum(1).mean()+beta*np.log(s).sum())
        fd = [(objective(p.params+h)-objective(p.params-h))/2e-6
              for h in np.eye(len(p.params))*1e-6]
        np.testing.assert_allclose(fd,g,atol=1e-9)

    @unittest.skipUnless(sim.SOURCE.is_dir(), 'Prepare the three upstream modules first')
    def test_memory(self):
        e = sim.Memory(300)
        p = np.linspace(.001,.012,sim.N)
        self.assertEqual(e.build(p),e.noisy(p))
        np.testing.assert_allclose(e.expected(p), sim.odd_probabilities(e.build(p)),atol=1e-12)
        self.assertFalse(e.counts(np.zeros(sim.N), 11).any())
        self.assertEqual(e.groups.sum(),80)
        self.assertEqual(e.mask.sum(),116)
        np.testing.assert_allclose(e.model.get_error(75, np.ones(sim.N)), e.model.irreducible_error)

    def test_reference(self):
        for row in sim.paper_curves().values():
            self.assertTrue(all(len(v)==20 for v in row.values()))
            self.assertTrue(np.all(row['fixed'] > row['optimal']))

    def test_controlled_learning_rates(self):
        rng = np.random.default_rng(3)
        batch = (rng.normal(size=(50,sim.N)), -rng.uniform(0,.2,(50,8)),
                 np.ones((8,sim.N)), .001)
        p, fast, slow = sim.Policy(), sim.Policy(sigma_lr=.03), sim.Policy(mu_lr=.01)
        for a in [p, fast, slow]:
            a.update(*batch)
            np.testing.assert_array_equal(a.base, p.base)
        np.testing.assert_array_equal(fast.mu, p.mu)
        np.testing.assert_array_equal(slow.std, p.std)
        np.testing.assert_allclose(fast.std-.45, 3*(p.std-.45))
        np.testing.assert_allclose(slow.mu*3, p.mu)

    def test_entropy_windows(self):
        ref = sim.REFERENCE.parent
        bins = np.genfromtxt(ref/'diagnostics/s8b_trace.csv', names=True, delimiter=',')
        tail = np.genfromtxt(ref/'s8b_entropy.csv', names=True, delimiter=',')
        for row in tail:
            series = bins[bins['er']==row['er']]
            np.testing.assert_array_equal(series['start_epoch'], np.arange(25,1000,25))
            self.assertEqual(series['columns'].sum(),708)
            last = series[-4:]
            self.assertEqual(last['columns'].sum(), row['columns'])
            h = np.average(last['mean_entropy'], weights=last['columns'])
            self.assertAlmostEqual(h, row['mean_entropy'], delta=1e-6)

    def test_trajectory_requires_every_epoch_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'trajectory.csv'
            epochs = np.arange(sim.EPOCHS)
            data = np.column_stack((epochs, epochs)).astype(float)
            bad_count = data.copy()
            bad_count[-1,1] = np.nan
            for invalid in (data[:-1], data[::-1], bad_count):
                np.savetxt(path, invalid, delimiter=',', header='epoch,stochastic', comments='')
                with self.assertRaisesRegex(ValueError, 'Incomplete trajectory'):
                    sim.trajectory(path)
