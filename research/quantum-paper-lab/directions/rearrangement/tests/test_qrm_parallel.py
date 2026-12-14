import importlib.util
from pathlib import Path
import unittest

# Load both the new parallel model and the archived reachable model.
ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("qp", ROOT / "scripts/qrm_parallel.py")
qp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qp)

rspec = importlib.util.spec_from_file_location("qr", ROOT / "scripts/qrm_reachable.py")
qr = importlib.util.module_from_spec(rspec)
rspec.loader.exec_module(qr)


def make_parallel_succ(n, t):
    table = qp.stage_map(n)
    stages = qp.stage_types(n, t)
    return lambda s: [qp.stage_move(s, st, table) for st in stages], stages, table


def make_serial_succ(n):
    acts = qp.build_actions(n)
    return lambda s: [qp.line_move(s, a) for a in acts], acts


def bfs_parallel(s0, n, t):
    """Independent forward breadth-first search for the parallel-stage model."""
    target = qp.target_of(n, t)
    if s0 & target == target:
        return 0
    table = qp.stage_map(n)
    stages = qp.stage_types(n, t)
    seen = {s0}
    frontier = [s0]
    depth = 0
    while frontier:
        depth += 1
        nxt = []
        for s in frontier:
            for st in stages:
                y = qp.stage_move(s, st, table)
                if y == s or y in seen:
                    continue
                if y & target == target:
                    return depth
                seen.add(y)
                nxt.append(y)
        frontier = nxt
    return None


def bfs_serial(s0, n, t):
    """Independent forward BFS for the serial line-action model."""
    target = qp.target_of(n, t)
    if s0 & target == target:
        return 0
    acts = qp.build_actions(n)
    seen = {s0}
    frontier = [s0]
    depth = 0
    while frontier:
        depth += 1
        nxt = []
        for s in frontier:
            for a in acts:
                y = qp.line_move(s, a)
                if y == s or y in seen:
                    continue
                if y & target == target:
                    return depth
                seen.add(y)
                nxt.append(y)
        frontier = nxt
    return None


SMALL = ((2, 1), (3, 1), (3, 2))


class SmallExactBFS(unittest.TestCase):
    """Exhaustive per-state DP vs an independent forward BFS on small boards."""

    def test_parallel_dp_matches_bfs_small(self):
        for n, t in SMALL:
            succ, stages, table = make_parallel_succ(n, t)
            dist = qp.shortest_dist(n, t, succ)
            for s in range(1 << (n * n)):
                self.assertEqual(
                    dist[s], bfs_parallel(s, n, t), "parallel mismatch n=%d t=%d s=%d" % (n, t, s)
                )

    def test_serial_dp_matches_bfs_small(self):
        for n, t in SMALL:
            succ, acts = make_serial_succ(n)
            dist = qp.shortest_dist(n, t, succ)
            for s in range(1 << (n * n)):
                self.assertEqual(
                    dist[s], bfs_serial(s, n, t), "serial mismatch n=%d t=%d s=%d" % (n, t, s)
                )


class QuadrantExactChecks(unittest.TestCase):
    def test_parallel_sample_bfs_matches_dp(self):
        """Independent BFS on a deterministic sample of 4x4 states."""
        _, stages, table = make_parallel_succ(qp.N, qp.T)
        dist = qp.shortest_dist(
            qp.N, qp.T, lambda s: [qp.stage_move(s, st, table) for st in stages]
        )
        # Deterministic pseudo-random strata plus edge cases.
        samples = {0, 65535, qp.TARGET, 1, 0xF000, 0x0F0F, 0x3333}
        samples |= {(i * 7919) % 65536 for i in range(36)}
        for s in samples:
            self.assertEqual(dist[s], bfs_parallel(s, qp.N, qp.T), "4x4 BFS mismatch at %d" % s)

    def test_parallel_reachable_subset_of_serial(self):
        _, stages, table = make_parallel_succ(qp.N, qp.T)
        dist_p = qp.shortest_dist(
            qp.N, qp.T, lambda s: [qp.stage_move(s, st, table) for st in stages]
        )
        dist_s = qp.shortest_dist(qp.N, qp.T, make_serial_succ(qp.N)[0])
        for s in range(65536):
            if dist_p[s] is not None:
                self.assertIsNotNone(dist_s[s], s)
        self.assertLess(
            sum(1 for d in dist_p if d is not None), sum(1 for d in dist_s if d is not None)
        )
        # Every parallel-reachable state lies inside the reported budget.
        for d in dist_p:
            if d is not None:
                self.assertLessEqual(d, qp.PARALLEL_BUDGET)

    def test_stage_move_commutes_and_is_monotone(self):
        table = qp.stage_map(qp.N)
        stages = qp.stage_types(qp.N, qp.T)
        for s in (0, 1, 0x5A5A, 0xFFFF, 12345, 9876):
            for st in stages:
                # Whole-line stage equals applying its line actions in order.
                expect = s
                for a in table[st]:
                    expect = qp.line_move(expect, a)
                self.assertEqual(expect, qp.stage_move(s, st, table))
                for a in table[st]:
                    y = qp.line_move(s, a)
                    self.assertEqual(y.bit_count(), s.bit_count())
                    self.assertTrue(y == s or y > s)

    def test_against_archived_reachable_model(self):
        """Regression against scripts/qrm_reachable.py over all 65,536 states."""
        dist_s = qp.shortest_dist(qp.N, qp.T, make_serial_succ(qp.N)[0])
        good = qr.reachable(qp.N, qp.T)
        for s in range(65536):
            self.assertEqual(bool(good[s]), dist_s[s] is not None, s)
        # Fixed four rounds (parallel stage form) equals the archived sweep x4.
        table = qp.stage_map(qp.N)
        archived_actions = qr.model(qp.N, qp.T)[1]
        for s in range(65536):
            mine = qp.apply_rounds(s, qp.ROUNDS, qp.FIXED_ORDER, table)
            theirs = s
            for _ in range(4):
                theirs = qr.sweep(theirs, archived_actions)
            self.assertEqual(mine, theirs, s)


class OutputContract(unittest.TestCase):
    def test_metrics_deterministic_and_counts(self):
        m1 = qp.compute()
        m2 = qp.compute()
        self.assertEqual(m1, m2)
        c = m1["counts"]
        # Values already published in QRM_REACHABLE_COMPARISON.md.
        self.assertEqual(c["supply"], 64839)
        self.assertEqual(c["fixed_four"], 61090)
        self.assertEqual(c["fixed_full"], 61090)
        self.assertEqual(c["stable_failure"], 4446)
        self.assertEqual(c["supply_stable_failure"], 3749)
        self.assertEqual(c["serial_reachable"], 64685)
        self.assertEqual(c["serial_policy_failure"], 3595)
        self.assertEqual(m1["checked_edges"], 557056)
        self.assertEqual(m1["paper_reproduced"], False)
        self.assertIsNone(m1["paper_success"])
        # Independent-quadrant board probabilities are the 4th powers.
        for k, v in m1["board_probability"].items():
            self.assertAlmostEqual(v, (c[k] / 65536) ** 4)
        h = m1["shortest_parallel_stage_histogram"]
        self.assertEqual(sum(h.values()), 65536)
        self.assertEqual(h["unreachable"], 1731)
        self.assertEqual(m1["diagnostics"]["serial_minus_parallel_gap"], 880)
        # Slot-1 whole-line stages resolve none of the serial/parallel gap.
        self.assertEqual(m1["diagnostics"]["gap_resolved_by_slot1"], 0)

    def test_cli_writes_metrics_and_lf_csv(self):
        import json
        import subprocess
        import sys
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "nested" / "metrics.json"
            r = subprocess.run(
                [sys.executable, "-B", str(ROOT / "scripts/qrm_parallel.py"), "--output", str(out)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r.returncode, 0, r.stderr)
            m = json.loads(out.read_text(encoding="utf-8"))
            self.assertFalse(m["paper_reproduced"])
            csv_text = out.with_name("comparison.csv").read_bytes()
            self.assertNotIn(b"\r\n", csv_text)
            self.assertTrue(csv_text.endswith(b"\n"))
            rows = [line.split(",") for line in csv_text.decode().strip().split("\n")]
            self.assertEqual(rows[0][0], "metric")
            self.assertEqual(len(rows), 7)  # header + six scenarios


if __name__ == "__main__":
    unittest.main()
