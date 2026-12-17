import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import colmenarez_s4_repeat as s


class Repeat(unittest.TestCase):
    def test_merged_trials(self):
        result, rows = s.analyze(s.HERE/'sampled.json')
        pooled = [r for r in rows if r['sample']=='pooled']
        self.assertEqual(len(pooled), 362)
        self.assertEqual(sum(r['shots']==60_000_000 for r in pooled), 4)
        self.assertEqual([r['errors'] for r in pooled if r['shots']==60_000_000],
                         [17+10+150, 2346+2240+22633, 170+138+899+883, 18+23+86+65])
        self.assertEqual([s.plus.keyof(r) for r in pooled if not r['within']], [('rotated','ME',11,5)])
        self.assertTrue(all(r['journal_within']==r['within'] for r in rows))
        self.assertEqual(result['unreadable'], 88)

    def test_reject_duplicate_chunk(self):
        data = json.loads((s.HERE/'sampled.json').read_text())
        data['chunks'][1] = data['chunks'][0]
        with self.assertRaises(ValueError):
            s.fresh(data, {s.TARGETS[0]:data['chunks'][0]})

    def test_same_bound_for_both_editions(self):
        r = s.compare(s.TARGETS[0], (.01,.0001), [.01,.009], 'fresh', 10**7, 100000)
        self.assertTrue(r['within'])
        self.assertFalse(r['journal_within'])
