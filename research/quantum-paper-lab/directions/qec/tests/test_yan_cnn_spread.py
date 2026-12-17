import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import yan_cnn_spread as s


class TestSharedShots(unittest.TestCase):
    def test_identical_errors(self):
        counts = [49000]+[0]*14+[1000]
        self.assertEqual(s.statistics(counts), dict(mean_pct=2., range_pp=0., vs_mwpm_pp=0.))

    def test_joint_counts(self):
        for split in s.SPLITS:
            counts = s.y.read(s.y.HERE/'spread.json')['joint_counts'][split]
            records = s.y.read(s.y.HERE/'records.json')
            s.validate(counts, records, split)
            counts[0] -= 1
            with self.assertRaisesRegex(ValueError, 'incomplete'):
                s.validate(counts, records, split)
            counts[8] += 1
            with self.assertRaisesRegex(ValueError, 'marginals'):
                s.validate(counts, records, split)

    def test_epoch_bounds_and_resampling(self):
        archived = s.y.read(s.y.HERE/'spread.json')
        result = s.diagnostic(archived['joint_counts'])
        self.assertEqual(result['epochs'], archived['epochs'])
        self.assertTrue(all(r['ties'] == 1 and r['errors']/500 > result['paper_upper_incl_reading_pct']
                            for r in result['epochs']))
        for split, common in [('selection', 734), ('final', 724)]:
            self.assertEqual(result[split]['all_cnn_wrong'], common)
            self.assertEqual(result[split], archived[split])
            self.assertGreater(result[split]['vs_mwpm_pp']['p025'], 0)
