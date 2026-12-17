import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).parents[1] / 'scripts'))
import fern_five_mc as fm
import fern_third as exact


class Test(unittest.TestCase):
    def test_channels(self):
        self.assertAlmostEqual(sum(fm.channel_probs('III', .06)), 1)
        for got, want in zip(fm.channel_probs('IV', .1), (.81, .09, .01, .09)):
            self.assertAlmostEqual(got, want)
        with self.assertRaises(ValueError):
            fm.channel_probs('II', .1)

    def test_uniform_combine(self):
        self.assertEqual(fm.combine([(.25,)*4]*5), (.25,)*4)


class Weighted(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.exe = Path(os.environ.get('FERN_FIVE_BINARY', Path(tmp.name) / 'five'))
        if 'FERN_FIVE_BINARY' not in os.environ:
            fm.build(cls.exe)

    def test_tree_against_syndrome_convolution(self):
        # First 25 mt19937_64(42) uniforms rounded away from CDF boundaries.
        draws = [.75516, .63903, .75215, .13627, .90327, .09407, .57457, .37289,
                 .27387, .39027, .01238, .52371, .68527, .63734, .82655, .94570,
                 .75322, .44892, .04680, .06459, .74760, .14932, .42525, .10005, .14391]
        for table, p0 in [('III', .15), ('IV', .25)]:
            base = exact.fa.channel_probs(table, p0)
            errors = [next(i for i in range(4) if u < sum(base[:i+1])) for u in draws]
            self.assertEqual(set(errors), set(range(4)))
            grid = [p0-.03, p0, p0+.01]
            rows = fm.sample(table, 2, p0, grid, 1, 1, 42, self.exe)
            for p, row in zip(grid, rows):
                prob = exact.fa.channel_probs(table, p)
                weight = math.prod(prob[e]/base[e] for e in errors)
                nodes = [[prob[e ^ k] for k in range(4)] for e in errors]
                while len(nodes) > 1:
                    # Actual errors define zero relative syndrome at every node.
                    nodes = [exact.syndrome_rows(exact.convolve(nodes[i:i+5]))[0]
                             for i in range(0, len(nodes), 5)]
                posterior = [x/sum(nodes[0]) for x in nodes[0]]
                h = -sum(x*math.log2(x) for x in posterior)
                self.assertAlmostEqual(row['sum_w'], weight, places=12)
                self.assertAlmostEqual(row['sum_w2'], weight**2, places=12)
                self.assertAlmostEqual(row['sum_w_h_minus_1'], weight*(h-1), places=12)

    def test_grouped_cli(self):
        for table, level, p0 in [('IV', 3, .10949), ('III', 4, .06299)]:
            grid = [p0-.0001, p0, p0+.0001]
            result = json.loads(subprocess.check_output([
                sys.executable, '-B', fm.__file__, '--binary', str(self.exe),
                '--table', table, '--level', str(level), '--p0', str(p0),
                '--groups', '2', '--trees', '4', '--seed', '7', '--grid', *map(str, grid)]))
            rows = result['rows']
            self.assertEqual([(r['group'], r['p']) for r in rows],
                             [(g, p) for g in range(2) for p in grid])
            pooled = fm.sample(table, level, p0, grid[::-1], 1, 8, 7, self.exe)
            for i, total in enumerate(reversed(pooled)):
                for key in ('sum_w_h_minus_1', 'sum_w', 'sum_w2'):
                    self.assertAlmostEqual(rows[i][key]+rows[i+3][key], total[key], places=12)
            for center in rows[1::3]:
                self.assertEqual((center['sum_w'], center['sum_w2']), (4, 4))
            self.assertNotEqual(rows[1]['sum_w_h_minus_1'], rows[4]['sum_w_h_minus_1'])



class Thresholds(unittest.TestCase):
    def test_bisection(self):
        import fern_five_threshold as t
        grid = [i*.005 for i in range(-4,5)]
        y = [(x-.0003)*(1+x*x) for x in grid]
        self.assertAlmostEqual(t.root(grid,y), .0003, delta=t.WIDTH)
        self.assertIsNone(t.root(grid, [v+.1 for v in y]))
        self.assertIsNone(t.root(grid, list(reversed(y))))

    def test_batch_replay(self):
        import fern_five_threshold as t
        data = json.loads((t.HERE/'batches.json').read_text())
        metrics = t.comparison(data)
        self.assertEqual(metrics, json.loads((t.HERE/'metrics.json').read_text()))
        self.assertEqual(len(metrics['controls']), 5)
        self.assertEqual(len(metrics['comparisons']), 9)
        for result in metrics['comparisons']:
            if result['local_pct'] is not None:
                self.assertLessEqual(result['bracket_hi']-result['bracket_lo'], t.WIDTH)
            if result['passed']:
                self.assertTrue(result['controls_passed'])
                self.assertLessEqual(abs(result['delta_pp']), t.TOL)
                self.assertLessEqual(3*result['jackknife_se_pp'], t.TOL)
        first = data['cells'][0]
        first['seeds'][1] = first['seeds'][0]
        with self.assertRaises(ValueError):
            t.comparison(data)

    def test_sampler_prefix_and_random_stream(self):
        import fern_five_threshold as t
        data = json.loads((t.HERE/'batches.json').read_text())
        with tempfile.TemporaryDirectory() as td:
            exe = Path(td)/'five'
            fm.build(exe)
            for cell in data['cells'][:2]:
                grid = [p/100 for p in cell['grid_data']['grid']]
                draws = fm.sample(cell['table'],cell['level'],grid[4],grid,1,t.TREES,cell['seeds'][0],exe)
                for r, expected in zip(draws,cell['grid_data']['sums'][0],strict=True):
                    for key, value in zip(('sum_w_h_minus_1','sum_w','sum_w2'), expected,strict=True):
                        self.assertAlmostEqual(r[key],value,delta=1e-8)


if __name__ == '__main__':
    unittest.main()
