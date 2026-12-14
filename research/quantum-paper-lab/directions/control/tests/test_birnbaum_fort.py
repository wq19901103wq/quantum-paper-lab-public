"""Stdlib tests use synthetic states, never claimed as physical simulation."""
import csv
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1]/'scripts/birnbaum_fort.py'
spec = importlib.util.spec_from_file_location('birnbaum_fort', SCRIPT)
fort = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fort)


def state(x=0):
    r = dict(cutoff=4, dimension=100, n_z=.005, factorial2=.000025,
             g2=1., transmission=.1, edge=1e-10, residual=1e-14,
             trace_error=1e-14, hermiticity=1e-14, min_eigenvalue=-1e-14)
    return dict(x=x, states={label: dict(values=dict(r), error='') for label in fort.MODELS})


class FortTests(unittest.TestCase):
    def test_reference_and_roundtrip_dedup(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            root = Path(tmp)
            reference = root/'reference.csv'
            reference.write_text('task,x,paper\nlog_g,0,0\nT,0,0.1\nlog_g,0,0.01\nT,1,0.1\n', encoding='utf-8')
            with patch.object(fort, 'solve', side_effect=state) as solve:
                metrics = fort.run(reference, root/'metrics.json', workers=1)
            self.assertEqual([c.args[0] for c in solve.call_args_list], [0., 1.])
            self.assertFalse(metrics['paper_reproduced'])
            self.assertEqual(metrics['unique_detunings'], 2)
            with (root/'comparison.csv').open(encoding='utf-8', newline='') as fp:
                rows = list(csv.DictReader(fp))
            self.assertEqual(len(rows), 12)
            self.assertEqual([r['paper'] for r in rows[::3]], ['0.0', '0.1', '0.01', '0.1'])
            self.assertEqual(float(rows[6]['delta']), -.01)
            self.assertEqual(float(rows[1]['g2']), float(rows[1]['factorial2'])/float(rows[1]['n_z'])**2)
            for name in ('metrics.json', 'comparison.csv'):
                self.assertNotIn(b'\r', (root/name).read_bytes())
            self.assertFalse(json.loads((root/'metrics.json').read_text())['paper_reproduced'])

    def test_invalid_reference(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            path = Path(tmp)/'ref.csv'
            for text in ('task,x,paper\nlog_g,nan,0\nT,0,0\n',
                         'task,x,paper\nlog_g,0,0\n',
                         'task,x,paper\nlog_g,0,0\nT,0,-1\n',
                         'task,x,paper\nfoo,0,0\nT,0,0\n',
                         'task,x,paper\nlog_g,0,inf\nT,0,0\n'):
                path.write_text(text)
                with self.assertRaises(ValueError):
                    fort.read_reference(path)

    def test_convergence_failure_and_sensitivity(self):
        points = [dict(index=0, task='log_g', x=0., paper=0.)]
        s = state()
        s['states']['N3']['values']['factorial2'] *= 1.02
        _, rows = fort.compare(points, [s])
        self.assertTrue(rows[1]['within_half_linewidth'])
        self.assertFalse(rows[1]['accepted'])
        self.assertFalse(rows[2]['n3_n4_converged'])
        self.assertFalse(rows[2]['accepted'])
        s['states']['N3'] = dict(values=None, error='GMRES failed')
        _, rows = fort.compare(points, [s])
        self.assertEqual(rows[0]['error'], 'GMRES failed')
        self.assertIsNone(rows[0]['delta'])
        self.assertIsNone(rows[1]['relative_change_g2'])

    def test_physicality_and_limits(self):
        r = state()['states']['N4']['values']
        self.assertTrue(fort.physical(r))
        for key, value in [('residual', 1e-9), ('min_eigenvalue', -2e-9),
                           ('g2', 0), ('edge', 2), ('n_z', float('nan'))]:
            with self.subTest(key=key):
                self.assertFalse(fort.physical(dict(r, **{key: value})))
        self.assertIsNone(fort.relative_change(0, 0))
        p = [dict(index=0, task='log_g', x=0., paper=.0355)]
        _, rows = fort.compare(p, [state()])
        self.assertTrue(rows[1]['accepted'])
        p[0]['paper'] += 1e-8
        self.assertFalse(fort.compare(p, [state()])[1][1]['accepted'])

    def test_numerical_boundary_fixed_models(self):
        calls = []
        def stationary(ops, x, *params, **kwargs):
            calls.append((ops, x, params, kwargs))
            return state()['states']['N4']['values']
        fake = types.SimpleNamespace(CORRECTED=fort.PARAMETERS,
            operators=lambda n, caps: (n, caps), stationary=stationary)
        fort.operators.cache_clear()
        try:
            with patch.dict(sys.modules, birnbaum_blockade=fake):
                fort.solve(.5)
            self.assertEqual([c[0] for c in calls], [(3, None), (4, None), (4, (2, 1))])
            self.assertTrue(all(c[2] == fort.PARAMETERS and c[3] == {'drive_mode': 'z'} for c in calls))
        finally:
            fort.operators.cache_clear()

    def test_parallel_unique_x(self):
        class Pool:
            def __init__(self, max_workers):
                self.workers = max_workers
            def __enter__(self):
                return self
            def __exit__(self, *args):
                pass
            def map(self, fn, xs):
                self_xs.extend(xs)
                return map(state, xs)
        self_xs = []
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            path = Path(tmp)/'ref.csv'
            path.write_text('task,x,paper\nlog_g,1,0\nT,1,0.1\nT,0,0.1\n')
            with patch.object(fort, 'ProcessPoolExecutor', Pool):
                fort.run(path, Path(tmp)/'metrics.json', workers=4)
        self.assertEqual(self_xs, [0., 1.])

    def test_nonfinite_output_rejected(self):
        s = state()
        s['states']['N4']['values']['residual'] = float('nan')
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            with self.assertRaises(ValueError):
                fort.write_outputs(Path(tmp)/'metrics.json',
                    [dict(index=0, task='T', x=0., paper=.1)], [s], 'hash')
            self.assertFalse((Path(tmp)/'metrics.json').exists())


if __name__ == '__main__':
    unittest.main()
