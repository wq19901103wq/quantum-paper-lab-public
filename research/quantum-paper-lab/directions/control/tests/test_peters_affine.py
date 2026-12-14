#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Independent unit tests for scripts/peters_affine.py (pure standard library).

The tests build synthetic .npz archives themselves and exercise the reader,
the survivor-count pooling, the 5^5 full enumeration, the finite-sample
resampling and the leave-one-out helpers without touching the real results
directories. One optional test also runs the full script if the real inputs
are present (marked skipUnless).
"""

import io
import itertools
import json
import random
import struct
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import peters_affine as pa  # noqa: E402

N_TIMES = pa.N_TIMES
SEEDS = pa.SEEDS


# ------------------------------------------------------------------ synthetic npz
def _npy_bytes(descr, shape, payload):
    header = {"descr": descr, "fortran_order": False, "shape": tuple(shape)}
    s = str(header)
    hlen = len(s) + 1  # reserve one byte for the trailing newline
    # pad with spaces so the whole .npy prefix (10 + hlen) is a multiple of 8
    while (10 + hlen) % 8 != 0:
        s += " "
        hlen += 1
    hdr = s + "\n"
    assert len(hdr) == hlen
    return b"\x93NUMPY" + b"\x01\x00" + struct.pack("<H", hlen) + hdr.encode("latin-1") + payload


def make_npz(path, curve_n, curve_means):
    """Write an npz with curve_n (i8 scalar) and curve_mean (f8 length 100)."""
    assert len(curve_means) == 100
    mean_buf = struct.pack("<100d", *[float(v) for v in curve_means])
    with zipfile.ZipFile(str(path), "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("curve_n.npy", _npy_bytes("<i8", (), struct.pack("<q", int(curve_n))))
        z.writestr("curve_mean.npy", _npy_bytes("<f8", (100,), mean_buf))


def constant(v):
    return [float(v)] * N_TIMES


class TestNpzReader(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "s.npz"
            make_npz(p, 77, constant(12.5))
            n, mean = pa.load_curve(p)
            self.assertEqual(n, 77)
            self.assertEqual(mean, constant(12.5))

    def test_read_rejects_bad_magic(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad.npz"
            with zipfile.ZipFile(str(p), "w") as z:
                z.writestr("curve_n.npy", b"NOTANPYFILE")
            with self.assertRaises(ValueError):
                pa.load_curve(p)


class TestPooled(unittest.TestCase):
    def test_weighted(self):
        records = [(100, constant(10.0)), (300, constant(30.0))]
        total, mean = pa.pooled(records)
        self.assertEqual(total, 400)
        self.assertEqual(mean, constant(25.0))  # (100*10 + 300*30)/400

    def test_zero_total_raises(self):
        with self.assertRaises(ValueError):
            pa.pooled([(0, constant(1.0))])


class TestQuantile(unittest.TestCase):
    def test_linear_interpolation(self):
        self.assertEqual(pa.quantile([0.0, 10.0], 0.25), 2.5)
        self.assertEqual(pa.quantile([1.0, 2.0, 3.0], 0.5), 2.0)


class TestDrawDelta(unittest.TestCase):
    def test_paired_identical_data_gives_zero(self):
        author = []
        trained = []
        for seed in [0, 1]:
            n = 200 + seed
            author.append((n, constant(20.0 + seed)))
            trained.append((n, constant(20.0 + seed)))  # same means and counts
        for draw in [(0, 0), (0, 1), (1, 0), (1, 1)]:
            d = pa.draw_delta(draw, author, trained)
            self.assertTrue(all(abs(x) < 1e-12 for x in d))

    def test_seed_weighted_contribution(self):
        author = [(100, constant(10.0)), (100, constant(20.0))]
        trained = [(100, constant(12.0)), (100, constant(20.0))]
        # draw (0,0): both pools come from seed 0 -> delta = 12-10 = 2
        d = pa.draw_delta((0, 0), author, trained)
        self.assertAlmostEqual(d[0], 2.0, places=12)
        # draw (1,1) -> delta = 0
        d = pa.draw_delta((1, 1), author, trained)
        self.assertAlmostEqual(d[0], 0.0, places=12)
        # draw (0,1) -> each side uses the weighted mean of both seeds
        # author (10+20)/2 = 15, trained (12+20)/2 = 16 -> delta = 1
        d = pa.draw_delta((0, 1), author, trained)
        self.assertAlmostEqual(d[0], 1.0, places=12)


class TestEnumerationAndSampling(unittest.TestCase):
    def setUp(self):
        # 5 seeds, author and trained identical -> delta = 0 everywhere
        self.author = []
        self.trained = []
        for i in range(5):
            n = 500 + i
            v = 10.0 + i
            self.author.append((n, constant(v)))
            self.trained.append((n, constant(v)))
        self.delta = [0.0] * N_TIMES
        self.spacings = [1e-14] * N_TIMES

    def test_full_enumeration_size(self):
        draws = list(itertools.product(range(5), repeat=5))
        self.assertEqual(len(draws), 3125)

    def test_identical_sets_give_zero_critical(self):
        draws = list(itertools.product(range(5), repeat=5))
        deltas = [pa.draw_delta(d, self.author, self.trained) for d in draws]
        _m, sd, maxstd = pa.col_stats(deltas, self.delta, self.spacings)
        self.assertTrue(all(s == 0.0 for s in sd))
        self.assertTrue(all(x == 0.0 for x in maxstd))
        self.assertEqual(pa.quantile(sorted(maxstd), 0.95), 0.0)
        tol, passed = pa.bands(sd, 0.0, self.spacings, self.delta)
        self.assertTrue(all(passed))

    def test_finite_sample_deterministic(self):
        def one_sample():
            rng = random.Random(pa.BOOTSTRAP_SEED)
            draws = [tuple(rng.randrange(5) for _ in range(5)) for _ in range(pa.DRAW_COUNT)]
            deltas = [pa.draw_delta(d, self.author, self.trained) for d in draws]
            _m, sd, maxstd = pa.col_stats(deltas, self.delta, self.spacings)
            crit = pa.quantile(sorted(maxstd), 0.95)
            return crit, sd

        self.assertEqual(one_sample(), one_sample())

    def test_loo_removes_one_seed(self):
        # make trained seed 2 differ from author by +5 at all times
        trained = [self.trained[i] for i in range(5)]
        trained[2] = (trained[2][0], constant(10.0 + 2 + 5.0))
        keep = [j for j in range(5) if j != 2]
        _ta, a_loo = pa.pooled([self.author[j] for j in keep])
        _tb, b_loo = pa.pooled([trained[j] for j in keep])
        d_loo = [b_loo[t] - a_loo[t] for t in range(N_TIMES)]
        # removing the only differing seed leaves both pools identical -> 0
        self.assertTrue(all(abs(x) < 1e-12 for x in d_loo))


class TestRealDataIntegration(unittest.TestCase):
    """Runs the actual archive files when present (skipped elsewhere)."""

    @unittest.skipUnless(
        (Path(__file__).resolve().parents[1] / "results/peters-sac-20261212/evaluations").is_dir(),
        "real evaluation archives not available",
    )
    def test_real_pooled_match_reported_metrics(self):
        root = Path(__file__).resolve().parents[1]
        frozen = pa.build_records(
            root, pa.FROZEN_DIR, {s: "affine_%d_hot_delta12p5.npz" % s for s in SEEDS}
        )
        trained = pa.build_records(
            root, pa.TRAINED_DIR, {s: "affine_%d_hot_delta12p5.npz" % s for s in SEEDS}
        )
        tot_a, a = pa.pooled(frozen)
        tot_b, b = pa.pooled(trained)
        self.assertEqual(tot_a, 4090)
        self.assertEqual(tot_b, 4015)
        m = json.loads((root / pa.REF_METRICS).read_text())["hot_curves"]["affine"]
        self.assertTrue(max(abs(a[t] - m["author"][t]) for t in range(N_TIMES)) <= 1e-9)
        self.assertTrue(max(abs(b[t] - m["trained"][t]) for t in range(N_TIMES)) <= 1e-9)


if __name__ == "__main__":
    unittest.main(verbosity=2)
