"""Parallel continuation on non-overlapping pieces of the same PCG64 stream."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import threading
from sim import Decoder
import numpy as np


def extend(root, folder, code, method, x, limit, chunk, workers):
    # Reuse decoder buffers within one worker. Only the parent counts the outcomes.
    path = folder / f"data/{code}-{method}-{x}.json"
    current = json.loads(path.read_text())
    assert not method.startswith("w") and method != "MWPM"
    assert (current["code"], current["method"], current["x"]) == (code, method, x)
    if current["failures"] == 300:
        return
    base = current["frames"]
    thread = threading.local()

    def piece(offset):
        if not hasattr(thread, "net"):
            thread.net = Decoder(root, folder, code, method)
        net = thread.net
        rng = np.random.default_rng(current["seed"])
        rng.bit_generator.advance(offset * net.n)
        size = min(chunk, limit - offset)
        parts = []
        for k in range(0, size, 4096):
            u = rng.random((min(4096, size - k), net.n))
            frames = (u < x).astype(np.uint8)
            frames += u < 2 * x / 3
            frames += u < x / 3
            parts.append(net.decode(frames))
        return np.concatenate(parts)

    with ThreadPoolExecutor(workers) as pool:
        offsets = range(base, limit, chunk)
        for j in range(0, len(offsets), workers):
            for arr in pool.map(piece, offsets[j : j + workers]):
                hits = np.flatnonzero(arr >= 2)
                need = 300 - current["failures"]
                if len(hits) >= need:
                    arr = arr[: hits[need - 1] + 1]
                current["frames"] += len(arr)
                current["types"] = (
                    np.array(current["types"]) + np.bincount(arr, minlength=4)
                ).tolist()
                current["failures"] = sum(current["types"][2:])
                path.with_suffix(".step").write_text(json.dumps(current))
                path.with_suffix(".step").replace(path)
                if current["failures"] == 300:
                    return


if __name__ == "__main__":
    import sys

    root, folder, code, method, x, limit, chunk, workers = sys.argv[1:]
    extend(
        root, Path(folder), code, method, float(x), int(limit), int(chunk), int(workers)
    )
