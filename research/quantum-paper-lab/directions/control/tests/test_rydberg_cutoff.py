"""Standard-library tests: synthetic data do not establish physical reproduction."""
import copy
import csv
import importlib.util
import json
import math
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys
import types

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/rydberg_cutoff.py'
SPEC = importlib.util.spec_from_file_location('rydberg_cutoff', SCRIPT)
m = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m)


def point(f):
    return dict(basis_fidelity=f, basis_fidelities=[f] * 4, leakage=0.01)


class CutoffTests(unittest.TestCase):
    def setUp(self):
        self.params = dict(duration=0.4, intervals=100, omega_c_max=2.0, omega_t_max=3.0)
        self.pulses = {n: dict(dt_us=0.004, units=['rad/us', 'rad/us', 'rad', 'rad'],
                               controls=[[0., 0., 0., 0.] for _ in range(100)]) for n in m.NAMES}
        self.history = [point(0.5 + i / 1000) for i in range(100)]
        self.archived = dict(exact=point(0.599))

    def test_valid_and_boundaries(self):
        self.pulses[m.NAMES[0]]['controls'][0] = [2., 3., -math.pi, math.pi]
        self.assertEqual(m.validate_pulses(self.pulses, self.params), 0.004)

    def test_bad_pulses(self):
        for field, value in [('dt_us', 0.003), ('units', ['MHz'] * 4), ('controls', [[0.] * 4] * 99)]:
            with self.subTest(field=field):
                pulses = copy.deepcopy(self.pulses)
                pulses[m.NAMES[0]][field] = value
                with self.assertRaises(ValueError):
                    m.validate_pulses(pulses, self.params)
        for row in [[-1., 0., 0., 0.], [0., 4., 0., 0.], [0., 0., 4., 0.],
                    [float('nan'), 0., 0., 0.], [True, 0., 0., 0.], [0.] * 3]:
            pulses = copy.deepcopy(self.pulses)
            pulses[m.NAMES[0]]['controls'][0] = row
            with self.assertRaises(ValueError):
                m.validate_pulses(pulses, self.params)
        self.pulses.pop(m.NAMES[-1])
        with self.assertRaises(ValueError):
            m.validate_pulses(self.pulses, self.params)

    def test_segment_84_and_best(self):
        record = m.summarize('test', point(0.599), self.history, self.archived, 0.004)
        cutoff, best = record['comparison']
        self.assertEqual(cutoff['segment_end'], 84)
        self.assertAlmostEqual(cutoff['time_us'], 0.336)
        self.assertAlmostEqual(cutoff['basis_fidelity'], 0.583)
        self.assertAlmostEqual(cutoff['delta_basis_fidelity'], 0.583 - 0.9991)
        self.assertEqual(best['segment_end'], 100)
        self.assertFalse(best['paper_reproduced'])
        self.history[4] = point(0.9)
        self.history[5] = point(0.9)
        record = m.summarize('test', point(0.599), self.history, self.archived, 0.004)
        self.assertEqual(record['comparison'][1]['segment_end'], 5)

    def test_mean_probability_history_endpoint(self):
        for row in [dict(point(0.5), basis_fidelity=0.6), point(1.1),
                    dict(point(0.5), basis_fidelities=[0.5] * 3)]:
            with self.assertRaises(ValueError):
                m.score(row)
        for history, end, archive, dt in [
                (self.history[:-1], point(0.599), self.archived, 0.004),
                (self.history, point(0.598), self.archived, 0.004),
                (self.history, point(0.599), dict(exact=point(0.598)), 0.004),
                (self.history, point(0.599), self.archived, 0.003)]:
            with self.assertRaises(ValueError):
                m.summarize('test', end, history, archive, dt)
        m.summarize('test', point(0.599), self.history,
                    dict(exact=point(0.599 + 0.5e-8)), 0.004)

    def test_tracked_reference(self):
        reference = m.load_json(m.REFERENCE)
        params, records = m.validate_reference(reference)
        self.assertEqual(set(records), set(m.NAMES))
        self.assertEqual(params['intervals'], 100)
        for row in records.values():
            self.assertGreater(m.score(row['exact']), 0.97)

    def test_replay_adapter(self):
        calls = []
        class Parameters:
            def __init__(self, **params):
                self.dt = params['duration'] / params['intervals']
        class Dynamics:
            def __init__(self, params):
                self.p = params
        def replay(dynamics, controls, **options):
            calls.append((controls, options))
            return point(0.599), self.history
        fake = types.SimpleNamespace(Parameters=Parameters, Dynamics=Dynamics, replay=replay)
        numpy = types.SimpleNamespace(asarray=lambda x, dtype: x)
        with patch.dict(sys.modules, numpy=numpy, rydberg_control=fake):
            m.simulate((m.NAMES[0], self.pulses[m.NAMES[0]], self.params, self.archived, 0.004))
        self.assertEqual(calls[0][1], dict(exact=True, include_superpositions=False))
        self.assertEqual(len(calls[0][0]), 100)

    def test_json_csv_and_nonfinite(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as directory:
            path = Path(directory) / 'metrics.json'
            record = m.summarize('test', point(0.599), self.history, self.archived, 0.004)
            payload = dict(paper_reproduced=False, records=[record] * 8, note='四基态')
            m.write_outputs(path, payload)
            self.assertEqual(m.load_json(path)['note'], '四基态')
            csvpath = path.parent / 'comparison.csv'
            self.assertNotIn(b'\r', csvpath.read_bytes())
            self.assertNotIn(b'\r', path.read_bytes())
            with csvpath.open(encoding='utf-8', newline='') as handle:
                self.assertEqual(len(list(csv.DictReader(handle))), 16)
            with self.assertRaises(ValueError):
                m.write_outputs(path, dict(payload, bad=float('nan')))
            for text in ['{"a":NaN}', '{"a":Infinity}', '{"a":1,"a":2}']:
                path.write_text(text, encoding='utf-8')
                with self.assertRaises(ValueError):
                    m.load_json(path)

    def test_cli_all_eight_with_synthetic_replay(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as directory:
            root = Path(directory)
            pulses, reference, output = root / 'pulses.json', root / 'reference.json', root / 'out/metrics.json'
            pulses.write_text(json.dumps(self.pulses), encoding='utf-8')
            reference.write_text(json.dumps(dict(parameters=self.params,
                records=[dict(name=n, **self.archived) for n in m.NAMES])), encoding='utf-8')
            def replay(job):
                name, pulse, params, archived, dt = job
                return m.summarize(name, point(0.599), self.history, archived, dt)
            with patch.object(m, 'REFERENCE', reference), patch.object(m, 'simulate', replay):
                m.main(['--pulses', str(pulses), '--output', str(output)])
            payload = m.load_json(output)
            self.assertEqual([r['name'] for r in payload['records']], list(m.NAMES))
            self.assertFalse(payload['paper_reproduced'])
            self.assertEqual(len(payload['source']['pulses_sha256']), 64)


if __name__ == '__main__':
    unittest.main()
