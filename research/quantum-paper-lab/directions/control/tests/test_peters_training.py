import csv
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import peters_training as p


class Training(unittest.TestCase):
    def test_thresholds_and_missing_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'data.csv'
            path.write_text('time/episodes,time/total_timesteps,rollout/ep_rew_mean\n'
                            '99,9999,5\n100,10000,6\n101,10001,7\n150,10100,\n')
            groups, steps = p.bin_log(path)
        self.assertEqual(groups, {('pre', 50): [5], ('pre', 150): [6], ('train', 150): [7]})
        self.assertEqual(len(steps), 3)

    def test_reference(self):
        groups, steps = p.bin_log(p.LOG)
        self.assertEqual((len(groups['pre', 350]), len(groups['train', 350])), (3, 22))
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'metrics.json'
            result = p.compare(p.load_points(p.DIGITIZED), groups, steps, out)
            with out.with_name('comparison.csv').open() as f:
                row = next(r for r in csv.DictReader(f) if r['center'] == '2250')
        self.assertAlmostEqual(float(row['log_mean']), 285.6798314564)
        self.assertAlmostEqual(float(row['log_sem']), 0.64531383419)
        self.assertEqual(result['phase_bins'], dict(pre=4, train=102))
        self.assertEqual((result['matched'], result['records']), (106, 2622))
        self.assertEqual(result['excess_steps'], 1736)
        self.assertEqual(result['last_bin']['first'], 2650)
        self.assertEqual(result['last_ten_bins']['first'], 2250)

    def test_unpaired_reference_fails(self):
        with self.assertRaises(ValueError):
            p.compare({}, *p.bin_log(p.LOG), None)

    def test_sem_is_scored_separately(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = p.compare({('train', 50): (50, 2, 0)}, {('train', 50): [1, 3]},
                               [(10001, 1)], Path(tmp) / 'metrics.json')
        self.assertEqual(result['matched'], 0)
        self.assertAlmostEqual(result['max_sem_delta'], 1)


if __name__ == '__main__':
    unittest.main()
