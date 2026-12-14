import csv
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
try:
    import numpy as np
    import sivak_dispersion as analysis
except ModuleNotFoundError as error:
    if error.name not in ('numpy', 'scipy', 'pymatching', 'stim'):
        raise
    raise unittest.SkipTest('Install the Stim training dependencies') from error


class TestDispersion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.obs = analysis.observations(analysis.ENDPOINTS/'counts.csv')
        cls.paper, _ = analysis.paper_data(analysis.DISTANCES)
        k, n, h, total = cls.obs
        cls.rows = [analysis.components(k[:, j], n[:, j], h[j], total[j], d)
                    for j, d in enumerate(analysis.DISTANCES)]

    def test_four_paired_speeds_and_predicted_spread(self):
        # Independent endpoint formula, without calling the common fitting code.
        k, n, h, total = self.obs
        for j, d in enumerate(analysis.DISTANCES):
            ratio = (1-(1-2*h[j]/total[j])**.1)/(1-(1-2*k[:, j]/n[:, j])**.1)
            x = 1-ratio**(2/(d+1))
            y = 5*(x[:, 0]*x[:, 1]-x[:, -2]*x[:, -1])/(x[:, 1:-1]**2).sum(1)
            values = (y[:4]+y[4:])/2
            r = self.rows[j]
            np.testing.assert_allclose([r[f'r{i}'] for i in range(1, 5)], values)
            self.assertAlmostEqual(r['observed_sd'], values.std(ddof=1))
            self.assertAlmostEqual(r['measurement_sd'], [.05872306, .04744438, .04408790][j])

    def test_common_reference_affects_mean_but_cancels_for_identical_seeds(self):
        k, n, h, total = self.obs
        row = analysis.components(np.repeat(k[:1, 1], 8, axis=0),
                                  np.repeat(n[:1, 1], 8, axis=0), h[1], total[1], 13)
        self.assertEqual(row['spread_ideal_var'], 0.)
        self.assertGreater(row['mean_ideal_var'], 0.)
        self.assertEqual(row['mean_policy_var']*4, row['spread_policy_var'])
        self.assertEqual(row['speed_p'], 1.)
        err = analysis.contrast_errors(self.rows)
        self.assertAlmostEqual(err['combined_se_pp'], np.hypot(err['ideal_se_pp'], err['policy_se_pp']))
        self.assertAlmostEqual(err['ideal_share'], .51447512)

    def test_remove_one_pair_from_one_distance_only(self):
        rows = list(analysis.omissions(self.rows))
        self.assertEqual([(r['omitted_d'], r['omitted_seed']) for r in rows],
                         [(d, i) for d in (13, 15) for i in range(1, 5)])
        for i, row in enumerate(rows):
            other = 'd15' if i < 4 else 'd13'
            self.assertEqual(row[other], self.rows[2 if i < 4 else 1]['mean'])
        np.testing.assert_allclose([r['change_pct'] for r in rows],
                                   [2.68865, -3.22166, -2.03972, -1.89519,
                                    -.10992, -2.22328, -2.67058, .33429], atol=5e-6)

    def test_redistribute_by_sensitivity_and_epoch_with_unequal_budgets(self):
        n = np.arange(4, 20).reshape(2, 4, 2)
        k = n//3
        k[0, :, 0] = 0
        k[1, :, 1] = n[1, :, 1]
        draws = analysis.redistribute(np.random.default_rng(40), k, n, 5000)
        self.assertTrue(((draws >= 0) & (draws <= n)).all())
        self.assertTrue((draws.sum(2) == k.sum(1)).all())
        np.testing.assert_allclose(draws.mean(0), n*k.sum(1, keepdims=True)/n.sum(1, keepdims=True),
                                   atol=.10)

    def test_conditional_complete_windows_and_both_tails(self):
        k, n, h, total = self.obs
        r = analysis.conditional(k[:, 1], n[:, 1], h[1], total[1], 13, self.paper[1])
        self.assertEqual((r['complete'], r['curve_tail'], r['sd_tail']), (49891, 9703, 6727))
        self.assertAlmostEqual(r['observed_sd'], self.rows[1]['observed_sd'])
        self.assertAlmostEqual(r['sd_p'], 6728/49892)
        self.assertAlmostEqual(r['curve_p'], 9704/49892)

    def test_main_window_matches_endpoint_study_before_joint_selection(self):
        with (analysis.ENDPOINTS/'sampling.csv').open() as f:
            ref = next(r for r in csv.DictReader(f) if r['batch'] == 'pooled'
                       and r['method'] == 'caption' and r['noise'] == 'decoder'
                       and r['metric'] == 'd15_over_d13_minus_1')
        rows = {(r['group'], r['window']): r for r in analysis.paired_windows(self.obs, self.paper)}
        primary = rows['primary', 'full']
        self.assertEqual(primary['retained'], int(ref['draws']))
        for key in ('low', 'median', 'high'):
            self.assertAlmostEqual(primary[key+'_pct'], 100*float(ref[key]))
        for group, retained in [('reselected', 9997), ('complete', 7853)]:
            for window in analysis.WINDOWS:
                self.assertEqual(rows[group, window]['retained'], retained)
            self.assertEqual(rows[group, 'full']['opposite_sign'], 0)
        self.assertEqual(rows['reselected', 'omit_220']['opposite_sign'], 2570)
        for label, count in [('omit_220', 41), ('omit_330', 960)]:
            self.assertEqual(rows['reselected', label]['endpoint_already_missing'], count)
            self.assertEqual(rows['complete', label]['endpoint_already_missing'], 0)
        self.assertAlmostEqual(rows['complete', 'omit_330']['shift_low_pp'], -8.08725513)

    def test_incomplete_observed_window_cannot_be_silently_replaced(self):
        with (analysis.ENDPOINTS/'counts.csv').open() as f:
            counts = list(csv.DictReader(f))
        counts[1]['failures'] = '24'
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'counts.csv'
            analysis.write_csv(path, counts)
            with self.assertRaisesRegex(ValueError, 'twelve common centres'):
                analysis.analyze(Path(folder), path)
