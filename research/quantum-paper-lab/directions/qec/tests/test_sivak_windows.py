import csv
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
try:
    import numpy as np
    import sivak_windows as analysis
    from sivak_matched import OUTPUT
except ModuleNotFoundError as error:
    if error.name not in ('numpy', 'scipy', 'pymatching', 'stim'):
        raise
    raise unittest.SkipTest('Install the Stim training dependencies') from error


COUNTS = OUTPUT/'counts.csv'


class TestOverlappingWindows(unittest.TestCase):
    def test_primary_and_all_contiguous_subsets(self):
        rows = analysis.windows(COUNTS)
        self.assertCountEqual([(r['start'], r['end']) for r in rows],
                              [(a, b) for a in range(220, 300, 10) for b in range(a+40, 340, 10)])
        self.assertEqual([r['role'] for r in rows], ['primary']+35*['overlapping_descriptive'])
        self.assertTrue(all(r['centres'] == (r['end']-r['start'])//10+1 for r in rows))
        with (OUTPUT/'fits.csv').open() as stream:
            saved = {(r['method'], r['source']): float(r['d15_over_d13_minus_1'])
                     for r in csv.DictReader(stream) if r['batch'] == 'pooled'
                     and r['window'] == 'selected' and r['source'] in ('reference', 'all')}
        for method, label in analysis.METHODS.items():
            for key, source in [('reference', 'paper'), ('all', 'local')]:
                self.assertAlmostEqual(rows[0][f'{label}_{source}_pct'], 100*saved[method, key])
        np.testing.assert_allclose([r['eq8_local_pct'] for r in rows if r['centres'] == 11],
                                   [-2.97212360, 1.32827541])

    def test_window_cli_uses_local_counts_and_fits_each_run_before_averaging(self):
        with COUNTS.open() as stream:
            rows = list(csv.DictReader(stream))
        # Add observations to one endpoint only. The saved ler is now stale.
        end = next(r for r in rows if (r['d'], r['run'], r['epoch']) == ('13', 'A1', '210'))
        end['shots'] = str(int(end['shots']) + 2**20)
        end['failures'] = str(int(end['failures']) + 42)
        rates = {(int(r['d']), r['run'], int(r['epoch'])):
                 (1-(1-2*int(r['failures'])/int(r['shots']))**.1)/2
                 for r in rows if r['batch'] in ('pooled', 'fixed')}

        def speed(d):
            ideal = rates[d, 'ideal', -1]
            slopes = []
            for run in ('A1', 'A2', 'A3', 'A4', 'B1', 'B2', 'B3', 'B4'):
                gap = [1-(ideal/rates[d, run, t])**(2/(d+1)) for t in range(210, 341, 10)]
                # For contiguous centres the interior products cancel in the numerator.
                slopes.append(5*(gap[0]*gap[1]-gap[-2]*gap[-1])/sum(x*x for x in gap[1:-1]))
            return sum(slopes)/len(slopes)

        with tempfile.TemporaryDirectory() as folder:
            analysis.write_csv(Path(folder)/'counts.csv', rows)
            analysis.main(['--output', folder])
            with (Path(folder)/'windows.csv').open() as stream:
                result = next(csv.DictReader(stream))
            self.assertAlmostEqual(float(result['eq8_local_pct']), 100*(speed(15)/speed(13)-1))
            analysis.main(['--output', folder, '--counts', str(COUNTS)])
            with (Path(folder)/'windows.csv').open() as stream:
                original = next(csv.DictReader(stream))
            self.assertNotEqual(result['eq8_local_pct'], original['eq8_local_pct'])
            self.assertEqual(result['eq8_paper_pct'], original['eq8_paper_pct'])

    def test_per_observation_budgets_and_missing_neighbours(self):
        with COUNTS.open() as stream:
            rows = list(csv.DictReader(stream))
        first = next(r for r in rows if (r['d'], r['run'], r['epoch']) == ('13', 'A1', '210'))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'counts.csv'
            for field in ('failures', 'shots'):
                first[field] = str(2*int(first[field]))
            first['ler'] = 'unused'
            analysis.write_csv(path, rows)
            self.assertEqual(analysis.windows(path), analysis.windows(COUNTS))
            first['failures'] = '24'
            analysis.write_csv(path, rows)
            with self.assertRaisesRegex(ValueError, 'common centres.*220'):
                analysis.windows(path)
            analysis.write_csv(path, rows+[first])
            with self.assertRaisesRegex(ValueError, 'Duplicate'):
                analysis.windows(path)
            rows.remove(first)
            analysis.write_csv(path, rows)
            with self.assertRaisesRegex(ValueError, 'Incomplete'):
                analysis.windows(path)
