"""Independent trials using public PCMs and the trained edge weights."""

from pathlib import Path
from ctypes import CDLL, c_int, c_void_p, c_double
import csv
import sys
import time
import json
import numpy as np
from matrices import matrices, CODES

REF = Path(__file__).resolve().parents[2] / "references/miao.csv"


def params(code, method):
    n, k, m, ep, opt, wr = CODES[code]
    if method == "BP4":
        return False, 32 if code.startswith("A") else 25, 0.1
    if method == "OBP4":
        return (
            True,
            (6 if code in ("A3", "A4") else 32) if code.startswith("A") else 12,
            ep,
        )
    if method == "NBP4":
        return False, 25, 0.1
    return True, dict(opt=25, NOBP4=18, NOBP64=64, frozen=18)[method], opt


def load_weights(folder, root, code, method, h, L):
    m, n = h.shape
    r, c = np.nonzero(h)
    if method == "frozen":
        path = Path(root) / "training_results/toric_128_2_384"

        def read(name):
            data = (path / f"weight_{name}.txt").read_text().splitlines()
            return np.loadtxt(data[1 if name == "llr" else 2 :], dtype=np.float32)

        vn = read("vn").reshape(L + 1, n, -1)
        cn = read("cn").reshape(L, m, -1)
        bias = read("llr").reshape(L + 1, n)
        return np.concatenate(
            [
                vn[:, c, h.cumsum(0)[r, c] - 1].ravel(),
                cn[:, r, h.cumsum(1)[r, c] - 1].ravel(),
                bias.ravel(),
            ]
        )
    if method.startswith("N"):
        return np.fromfile(folder / "fits" / f"{code}-{L}.bin", dtype=np.float32)
    cn = np.ones((L, len(r)), np.float32)
    if method == "opt":
        cn[:, h.sum(1)[r] == 6] = CODES[code][-1]
    return np.concatenate(
        [
            np.ones((L + 1) * len(r), np.float32),
            cn.ravel(),
            np.ones((L + 1) * n, np.float32),
        ]
    )


class Decoder:
    def __init__(self, root, folder, code, method):
        extra, L, ep = params(code, method)
        h, g = matrices(root, code, extra)
        m, self.n = h.shape
        self.L, self.ep = L, ep
        w = load_weights(folder, root, code, method, h, L)
        assert (
            w.size == h.sum() * (2 * L + 1) + (L + 1) * self.n and np.isfinite(w).all()
        )
        assert all(a.flags.c_contiguous for a in (h, g, w))
        lib = CDLL(str(folder / "decode.so"))
        lib.init.restype = c_void_p
        lib.init.argtypes = [c_int] * 4 + [c_double] + [c_void_p] * 3
        lib.run.argtypes = [c_void_p, c_void_p, c_int, c_void_p, c_int]
        lib.release.argtypes = [c_void_p]
        lib.release.restype = None
        self.obj = lib.init(
            self.n,
            m,
            2 * g.shape[1],
            L,
            ep,
            h.ctypes.data,
            g.ctypes.data,
            w.ctypes.data,
        )
        self.lib = lib

    def __del__(self):
        if hasattr(self, "lib"):
            self.lib.release(self.obj)

    def decode(self, x, goal=0):
        assert (
            x.ndim == 2
            and x.shape[1] == self.n
            and x.dtype == np.uint8
            and x.flags.c_contiguous
        )
        out = np.empty(len(x), dtype=np.uint8)
        end = self.lib.run(self.obj, x.ctypes.data, len(x), out.ctypes.data, goal)
        return out[:end]


def trial(net, code, method, x, cap, weight=False, previous=None):
    seed = (int(code[1:]) + 10 * code.startswith("A")) * 1000000 + round(
        x * (1 if weight else 100000)
    )
    rng = np.random.default_rng(seed)
    counts = np.zeros(4, dtype=np.int64)
    if previous is not None:
        assert not weight and previous["seed"] == seed and previous["failures"] < 300
        counts[:] = previous["types"]
        rng.bit_generator.advance(int(counts.sum()) * net.n)
    while counts.sum() < cap:
        size = min(cap - int(counts.sum()), 4096 if not weight else 3000)
        if weight:
            positions = np.argpartition(rng.random((size, net.n)), x - 1, axis=1)[:, :x]
            frames = np.zeros((size, net.n), np.uint8)
            frames[np.arange(size)[:, None], positions] = rng.integers(
                1, 4, (size, x), dtype=np.uint8
            )
        else:
            u = rng.random((size, net.n))
            frames = (u < x).astype(np.uint8)
            frames += u < 2 * x / 3
            frames += u < x / 3
        result = net.decode(frames, 0 if weight else 300 - int(counts[2:].sum()))
        counts += np.bincount(result, minlength=4)
        if not weight and counts[2:].sum() >= 300:
            break
    return dict(
        code=code,
        method=method,
        x=x,
        seed=seed,
        iterations=net.L,
        ep0=net.ep,
        frames=int(counts.sum()),
        failures=int(counts[2:].sum()),
        types=counts.tolist(),
    )


def group(root, folder, code, method, cap):
    weight = method.startswith("w")
    name = method.lstrip("w")
    net = Decoder(root, folder, code, name)
    with REF.open() as f:
        grid = {
            float(r["x"])
            for r in csv.DictReader(f)
            if r["code"] == code
            and r["method"] == ("NOBP4" if name == "frozen" else name)
            and r["fig"] != "10"
        }
    if name == "BP4" and code.startswith("A"):
        with REF.open() as f:
            grid.update(
                float(r["x"])
                for r in csv.DictReader(f)
                if r["code"] == code and r["method"] == "OBP4"
            )
    for x in range(1, 31) if weight else sorted(grid, reverse=True):
        p = folder / "data" / f"{code}-{method}-{x}.json"
        old = None
        if p.exists():
            old = json.loads(p.read_text())
            if old["frames"] >= cap or (not weight and old["failures"] == 300):
                continue
        start = time.monotonic()
        row = trial(net, code, method, x, cap, weight, old)
        p.with_suffix(".tmp").write_text(json.dumps(row))
        p.with_suffix(".tmp").replace(p)
        print(
            code,
            method,
            x,
            row["frames"],
            row["failures"],
            round(time.monotonic() - start, 3),
            flush=True,
        )


if __name__ == "__main__":
    group(sys.argv[1], Path(sys.argv[2]), sys.argv[3], sys.argv[4], int(sys.argv[5]))
