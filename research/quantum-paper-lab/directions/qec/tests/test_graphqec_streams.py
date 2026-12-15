"""Ensure cross-version matches use both input arrays, not just seed labels."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import graphqec_streams as st

FOLDER = st.band.ROOT / 'graphqec-locked-20261215'


class StreamTests(unittest.TestCase):
    def test_digest_matches_earlier_run(self):
        for tag, name, version in [('115', 'locked', '1.15.0'), ('116', 'table1', '1.16.0')]:
            records = st.band.read(FOLDER / ('stim'+tag+'.json'))
            st.inputs(records, version)
            self.assertEqual(records[3], st.band.read(st.band.BAND/name/'inputs.json'))

    def test_invalid_streams(self):
        records = st.band.read(FOLDER / 'stim115.json')
        for change in (lambda rows: rows.pop(), lambda rows: rows[1].update(stim='0'),
                       lambda rows: rows[0]['ranks'][1].update(seed=424242),
                       lambda rows: rows[0]['ranks'][1].update(syndrome='1f')):
            data = copy.deepcopy(records)
            change(data)
            with self.assertRaises(ValueError):
                st.inputs(data, '1.15.0')

    def test_pairing(self):
        rows = st.match(FOLDER)
        self.assertEqual([r['p'] for r in rows], list(st.RATES))
        for r in rows:
            self.assertEqual(r['locked_to_other'], [(0, 3), (1, 2), (2, 1), (3, 0)])
            self.assertLessEqual(r['same_histogram'], r['matched'])


if __name__ == '__main__':
    unittest.main()
