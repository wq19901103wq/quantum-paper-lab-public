"""PyMatching on both CSS sectors. Count failure of either logical sector once."""

from pathlib import Path
import sys
import json
import time
import numpy as np
import pymatching
from matrices import matrices


def logical(h, g):
    # Complete the row space of the stabilizers to the normalizer.
    basis, extra = {}, []
    for i, row in enumerate(np.vstack((h, g))):
        key = int.from_bytes(np.packbits(row).tobytes(), "big")
        while key:
            pivot = key.bit_length()
            if pivot in basis:
                key ^= basis[pivot]
            else:
                basis[pivot] = key
                if i >= len(h):
                    extra.append(row)
                break
    assert len(extra) == 2
    return np.stack(extra)


def experiment(root, code, ep, cap):
    h, g = matrices(root, code, True)
    h = h[h.sum(1) == 4]
    n = h.shape[1]
    checks, lookups = [], []
    for block, dual in zip(np.split(h, 2), g):
        assert (block.sum(0) == 2).all()
        obs = logical(block, dual)
        checks.append(pymatching.Matching.from_check_matrix(block, faults_matrix=obs))
        lookups.append(
            np.packbits(np.vstack([block, obs]).T, axis=1, bitorder="little")
        )
    # Table indexed by Pauli and site. Geometric gaps generate the iid channel.
    zero = np.zeros_like(lookups[0])
    lut = np.concatenate(
        [
            np.vstack((zero, lookups[0], lookups[0])),
            np.vstack((lookups[1], zero, lookups[1])),
        ],
        axis=1,
    )
    seed = 9000000 + int(code[1:]) * 1000000 + round(ep * 1e6)
    rng = np.random.default_rng(seed)
    total = failures = 0
    sectors = np.zeros(2, dtype=np.int64)
    while total < cap:
        size = min(32768, cap - total)
        pos = rng.geometric(ep, int(1.2 * size * n * ep + 256)).cumsum() - 1
        while pos[-1] < size * n:
            pos = np.r_[pos, pos[-1] + rng.geometric(ep, 1024).cumsum()]
        pos = pos[: np.searchsorted(pos, size * n)]
        ix = pos % n + n * rng.integers(3, size=len(pos))
        events = np.zeros((size, lut.shape[1]), dtype=np.uint8)
        if len(pos):
            frame = pos // n
            starts = np.r_[0, np.flatnonzero(np.diff(frame)) + 1]
            events[frame[starts]] = np.bitwise_xor.reduceat(lut[ix], starts, axis=0)
        flags = []
        for match, packed in zip(checks, np.split(events, 2, axis=1)):
            bits = np.unpackbits(packed, axis=1, bitorder="little")
            pred = match.decode_batch(bits[:, : n // 2].copy())
            flags.append(np.any(pred != bits[:, n // 2 : n // 2 + 2], axis=1))
        bad = flags[0] | flags[1]
        ids = np.flatnonzero(bad)
        if failures + len(ids) >= 300:
            end = int(ids[299 - failures]) + 1
            sectors += [f[:end].sum() for f in flags]
            total += end
            failures = 300
            break
        sectors += [f.sum() for f in flags]
        total += size
        failures += len(ids)
    return dict(
        code=code,
        method="MWPM",
        x=ep,
        seed=seed,
        frames=total,
        failures=failures,
        sectors=sectors.tolist(),
    )


if __name__ == "__main__":
    root, dest, code, cap = sys.argv[1:]
    grid = sorted(
        set(np.linspace(0.015, 0.15, 9).round(6))
        | set(np.linspace(0.015, 0.15, 10).round(6)),
        reverse=True,
    )
    for ep in grid:
        path = Path(dest) / f"{code}-MWPM-{ep}.json"
        if path.exists() and json.loads(path.read_text())["failures"] == 300:
            continue
        start = time.time()
        result = experiment(root, code, ep, int(cap))
        path.write_text(json.dumps(result))
        print(result, round(time.time() - start, 2), flush=True)
