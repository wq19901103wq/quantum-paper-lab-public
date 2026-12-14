"""独立回放全归档及小几何穷举，不依赖调度器的验证函数。"""
import contextlib
import io
import itertools
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import ppm_square as P


def independent_replay(case, steps):
    positions = {f'{r},{c}': (r, c) for r, c in case['source_sites']}
    original_ids = set(positions)
    par = total = 0
    for batch in steps:
        moves = {m['atom']: (tuple(m['start']), tuple(m['target'])) for m in batch['moves']}
        assert len(moves) == len(batch['moves']) and moves
        axis = 1 if batch['kind'] == 'row' else 0
        for atom, (start, end) in moves.items():
            assert positions[atom] == start and start != end
            assert start[1-axis] == end[1-axis] == batch['line']
            assert all(0 <= x < case['side'] for x in start+end)
        duration = max(abs(t[axis]-s[axis]) for s, t in moves.values())
        assert duration == batch['max_displacement']
        line = {a:p for a,p in positions.items() if p[1-axis] == batch['line']}
        # 单位速度到达即停；整数为折点，半整数额外检查交换/穿越。
        for tick in range(2*duration+1):
            occupied = set()
            for atom, pos in line.items():
                coordinate = 2*pos[axis]
                if atom in moves:
                    s, t = moves[atom]
                    diff = t[axis]-s[axis]
                    coordinate += (1 if diff > 0 else -1)*min(tick,2*abs(diff))
                assert coordinate not in occupied
                occupied.add(coordinate)
        for atom, (s, t) in moves.items():
            positions[atom] = t
            total += abs(t[axis]-s[axis])
        assert len(set(positions.values())) == len(original_ids)
        assert set(positions) == original_ids
        par += duration
    target = set(map(tuple, case['target_sites']))
    assert target <= set(positions.values())
    assert len(set(positions.values())-target) == len(original_ids)-len(target)
    return len(steps), par, total


class SquareTests(unittest.TestCase):
    def test_archive_independent_replay(self):
        rows = P.load_cases()
        old_counts = {}
        new_counts = {}
        for x in rows:
            c, old = x['case'], x['record']
            L = c['L']
            old_counts.setdefault(L, {})[old['status']] = old_counts.setdefault(L, {}).get(old['status'], 0)+1
            s = P.SquareScheduler(c)
            status = s.build()
            new_counts[status] = new_counts.get(status, 0)+1
            if len(c['source_sites']) < L*L:
                self.assertEqual(status, 'unreachable_insufficient_atoms')
                continue
            self.assertEqual(status, 'assembled')
            observed = independent_replay(c, s.steps)
            m = s.metrics()
            self.assertEqual(observed, (m['steps'], m['parallel_displacement'], m['total_displacement']))
        self.assertEqual(new_counts, {'assembled':499, 'unreachable_insufficient_atoms':1})
        self.assertEqual(old_counts[4], {'assembled':35,'deadlock':64,'insufficient_atoms':1})
        for L in (8,16,24,32):
            self.assertEqual(old_counts[L], {'deadlock':100})

    def test_exhaustive_small_board(self):
        for mask in range(16):
            sites = [(r,c) for r,c in itertools.product(range(2), repeat=2)
                     if mask & (1 << (2*r+c))]
            case = dict(L=1, side=2, source_sites=sites, target_sites=[(0,0)])
            s = P.SquareScheduler(case)
            status = s.build()
            if not sites:
                self.assertEqual(status,'unreachable_insufficient_atoms')
            else:
                self.assertEqual(status,'assembled')
                independent_replay(case,s.steps)

    def test_independent_checker_rejects_crossing(self):
        c = dict(side=4, source_sites=[(0,0),(0,2)], target_sites=[(0,1)])
        batch = dict(kind='row', line=0, max_displacement=2, moves=[
            dict(atom='0,0',start=(0,0),target=(0,2)),
            dict(atom='0,2',start=(0,2),target=(0,0))])
        with self.assertRaises(AssertionError):
            independent_replay(c,[batch])

    def test_output_deterministic_and_lf(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as td:
            out = Path(td)/'nested/metrics.json'
            with contextlib.redirect_stdout(io.StringIO()):
                P.main(['--output',str(out)])
                first = out.read_bytes(), out.with_name('comparison.csv').read_bytes()
                P.main(['--output',str(out)])
            self.assertEqual(first,(out.read_bytes(),out.with_name('comparison.csv').read_bytes()))
            self.assertNotIn(b'\r',first[1])
            m = json.loads(first[0])
            self.assertFalse(m['paper_reproduced'])
            self.assertEqual(len(m['records']),500)
            self.assertEqual(m['summary'][0]['steps_paper_fit'],7.92)
            self.assertAlmostEqual(m['summary'][-1]['parallel_displacement_paper_fit'],563.7012121668776)


if __name__ == '__main__':
    unittest.main()
