import importlib.util
from pathlib import Path
import unittest

p = Path(__file__).resolve().parents[1] / "scripts/qrm_reachable.py"
spec = importlib.util.spec_from_file_location("q", p)
q = importlib.util.module_from_spec(spec)
spec.loader.exec_module(q)


def oracle(s, n):
    occupied = {i for i in range(n * n) if s >> i & 1}
    result = set()
    for vertical in (False, True):
        for line in range(n):
            for slot in range(1, n):
                ids = [
                    i * n + line if vertical else line * n + i for i in range(slot + 1)
                ]
                if ids[-1] in occupied:
                    continue
                src = occupied.intersection(ids[:-1])
                dst = {i + (n if vertical else 1) for i in src}
                assert not dst.intersection(occupied - src)
                result.add(sum(1 << i for i in (occupied - src) | dst))
    return result - {s}


class Tests(unittest.TestCase):
    def test_small(self):
        for n, t in ((2, 1), (3, 1), (3, 2)):
            target, _ = q.model(n, t)
            good = q.reachable(n, t)
            for s in range(1 << (n * n)):
                seen = {s}
                todo = [s]
                ok = False
                while todo:
                    x = todo.pop()
                    if x & target == target:
                        ok = True
                        break
                    for y in oracle(x, n) - seen:
                        seen.add(y)
                        todo.append(y)
                self.assertEqual(bool(good[s]), ok)

    def test_all_moves(self):
        _, actions = q.model()
        for s in range(65536):
            actual = {q.move(s, a) for a in actions} - {s}
            self.assertEqual(actual, oracle(s, 4))
            for y in actual:
                self.assertEqual(s.bit_count(), y.bit_count())
                self.assertGreater(y, s)

    def test_blocked(self):
        a = (3, 7, 8, 1)
        self.assertEqual(q.move(15, a), 15)
        self.assertEqual(q.move(7, a), 14)
        self.assertEqual(q.move(5, a), 10)


if __name__ == "__main__":
    unittest.main()
