"""Standard-library archive/replay checks; numerical solver runs on host."""
import csv
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import birnbaum_signs as signs


class SignsTests(unittest.TestCase):
    def test_archived_vertices_and_standard(self):
        points, states, _ = signs.archives()
        counts = {(mode, task): sum(p['drive_mode'] == mode and p['task'] == task
                                   for p in points)
                  for mode in ('y', 'z') for task in signs.LIMITS}
        self.assertEqual(counts, {('y', 'log_g'): 101, ('y', 'T'): 88,
                                  ('z', 'log_g'): 121, ('z', 'T'): 166})
        self.assertEqual(sum(k[-1] == 'N4' and k[2] == 'y' for k in states), 101)
        self.assertTrue(all(signs.physical(s) for s in states.values()))
        missing = signs.required(points)-states.keys()
        self.assertEqual(sum(k[:2] == signs.SIGNS[0] for k in missing), 101)
        self.assertTrue(all(k[2] == 'y' and k[-1] == 'N3'
                            for k in missing if k[:2] == signs.SIGNS[0]))
        rows, summary = signs.comparison(points, states)
        black = [s for s in summary if s['drive_mode'] == 'z'
                 and (s['split'], s['trap']) == signs.SIGNS[0]]
        self.assertEqual([s['accepted'] for s in black], [30, 3])
        self.assertEqual(len(rows), 4*476)

    def test_replay_without_numerical_imports(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)/'metrics.json'
            with patch.object(signs, 'solve', side_effect=AssertionError('solver called')):
                report = signs.run(out)
            self.assertEqual(report, json.loads(out.read_text()))
            self.assertGreater(report['missing_states'], 0)
            self.assertFalse(report['paper_reproduced'])
            self.assertTrue((out.parent/'comparison.csv').exists())

    def test_replay_roundtrip_and_duplicate_rejection(self):
        points, archived, _ = signs.archives()
        expected = signs.required(points)-archived.keys()
        k = sorted(expected)[0]
        template = next(iter(archived.values()))
        s = dict(template)
        s.update(zip(signs.KEYS, k))
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'states.csv'
            signs.write_csv(path, signs.FIELDS, [s])
            self.assertEqual(signs.read_states(path, expected), {k: s})
            signs.write_csv(path, signs.FIELDS, [s, s])
            with self.assertRaises(ValueError):
                signs.read_states(path, expected)
            s['g2'] = math.nan
            signs.write_csv(path, signs.FIELDS, [s])
            with self.assertRaises(ValueError):
                signs.read_states(path, expected)

    def test_simulate_only_missing_and_reuse_both_observables(self):
        points, archived, hashes = signs.archives()
        # Two metrics at one polarization/x must share one N3/N4 solve.
        p = next(p for p in points if p['drive_mode'] == 'y' and p['task'] == 'T')
        subset = [p, dict(p, index=-1, task='log_g', paper=0.)]
        archive = {k: v for k, v in archived.items()
                   if k[2:4] == ('y', p['x'])}
        calls = []
        def fake(k):
            calls.append(k)
            s = dict(next(iter(archive.values())))
            s.update(zip(signs.KEYS, k))
            return s
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)/'metrics.json'
            with patch.object(signs, 'archives', return_value=(subset, archive, hashes)):
                with patch.object(signs, 'solve', side_effect=fake):
                    report = signs.run(out, simulate=True, workers=1)
                self.assertEqual(len(calls), 7)
                self.assertEqual(len(set(calls)), 7)
                self.assertNotIn((4.4, -43., 'y', p['x'], 'N4'), calls)
                self.assertEqual(report['missing_states'], 0)
                with patch.object(signs, 'solve', side_effect=AssertionError('rerun')):
                    replay = signs.run(Path(d)/'replay.json',
                                       states_path=Path(d)/'states.csv')
                self.assertEqual(report, replay)

    def test_missing_or_nonphysical_cannot_pass(self):
        p = dict(index=0, drive_mode='y', x=0., task='T', paper=.2)
        values = dict(cutoff=4., dimension=245., n_z=.01,
                      factorial2=.0001, g2=1., transmission=.2,
                      edge=0., residual=0., trace_error=0.,
                      hermiticity=0., min_eigenvalue=0.)
        states = {(4.4, -43., 'y', 0., m): dict(values) for m in ('N3', 'N4')}
        rows, _ = signs.comparison([p], states)
        self.assertTrue(rows[0]['accepted'])
        states[(4.4, -43., 'y', 0., 'N3')]['residual'] = 1e-8
        self.assertFalse(signs.comparison([p], states)[0][0]['accepted'])
        del states[(4.4, -43., 'y', 0., 'N3')]
        self.assertFalse(signs.comparison([p], states)[0][0]['accepted'])


if __name__ == '__main__':
    unittest.main()
