"""Check the training equations and replay FER trials in the upstream decoder."""

from pathlib import Path
import json
import os
import sys
import subprocess
import numpy as np
from sim import Decoder, load_weights
from matrices import matrices


def check(root, folder):
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    import torch
    from train import Network

    torch.set_num_threads(1)
    root, folder = Path(root).resolve(), Path(folder).resolve()
    rng = np.random.default_rng(239)
    frames = rng.integers(1, 4, (2048, 128), dtype=np.uint8)
    frames[
        rng.random(frames.shape) > np.linspace(0.015, 0.15, len(frames))[:, None]
    ] = 0
    test = Decoder(root, folder, "d8", "frozen").decode(frames)
    inp = "".join("".join(map(str, row)) + "\n" for row in frames)
    answer = subprocess.check_output(
        [str(folder / "upstream")], cwd=root, input=inp, text=True
    )
    ref = np.array([int(x) for x in answer.splitlines() if x in {"0", "1", "2", "3"}])
    assert ref.shape == test.shape
    print(
        "author C++",
        np.bincount(ref, minlength=4),
        "sparse",
        np.bincount(test, minlength=4),
        "disagreements",
        np.sum(test != ref),
    )
    np.testing.assert_array_equal(ref, test)
    weights = root / "training_results" / "toric_128_2_384"
    originals = {p: p.read_bytes() for p in weights.glob("weight*")}
    assert originals
    os.chdir(root)
    # Load only class and helper definitions, never the demonstration job.
    namespace = {}
    script = (
        Path("train_toric_L8.py")
        .read_text()
        .split("# give parameters for the code and decoder")[0]
    )
    exec(compile(script, "train_toric_L8.py", "exec"), namespace)
    # The author's initializer would otherwise overwrite the frozen checkpoints.
    namespace["NBP_oc"].save_weights = lambda self: None
    for code, rounds in [("d6", 25), ("d8", 18)]:
        ours = Network(root, code, rounds)
        n, m = ours.n, len(ours.h[0]) * 2
        dense = namespace["NBP_oc"](
            n, 2, m, m // 2, m // 2, "toric", rounds, batch_size=6
        )
        errors = torch.tensor(rng.random((2, n, 6)) < 0.08, dtype=torch.float32)
        _, base = dense(errors[1].T, errors[0].T, ours.ep, 6)
        new = ours.forward(errors).min(0).values.mean()
        base.backward()
        new.backward()
        h = ours.h.reshape(m, n)
        r, c = torch.where(h > 0)
        deltas = []
        for theirs, mine in zip(
            (dense.weights_vn, dense.weights_cn, dense.weights_llr), ours.weights
        ):
            left = torch.stack(
                [torch.zeros_like(w) if w.grad is None else w.grad for w in theirs]
            )
            left = left[:, 0, r, c] if left.shape[2] == m else left[:, 0, 0, :]
            deltas.append(
                (left.clamp(-0.001, 0.001) - mine.grad[:, :, 0].clamp(-0.001, 0.001))
                .abs()
                .max()
                .item()
            )
        print(
            code,
            rounds,
            "training loss",
            base.item(),
            new.item(),
            "max clipped gradient errors",
            deltas,
        )
        torch.testing.assert_close(new, base, rtol=1e-4, atol=1e-4)
        assert max(deltas) < 1.0e-4
    assert all(p.read_bytes() == data for p, data in originals.items())


def replay(root, folder):
    """Replay the critical d=10 comparison, including the 300th failure."""
    root, folder = Path(root).resolve(), Path(folder).resolve()
    h, _ = matrices(root, "d10", True)
    for method in ("NOBP4", "opt", "NOBP64"):
        row = json.loads((folder / f"data/d10-{method}-0.045.json").read_text())
        dec = Decoder(root, folder, "d10", method)
        weights = load_weights(folder, root, "d10", method, h, dec.L).tobytes()
        rng = np.random.default_rng(row["seed"])
        ref, test = [], []
        for start in range(0, row["frames"], 8192):
            size = min(8192, row["frames"] - start)
            u = rng.random((size, dec.n))
            frames = sum(
                (u < v).astype(np.uint8) for v in (0.045, 2 * 0.045 / 3, 0.045 / 3)
            )
            test.append(dec.decode(frames))
            lines = np.full((size, dec.n + 1), 10, dtype=np.uint8)
            lines[:, :-1] = frames + ord("0")
            raw = subprocess.check_output(
                [str(folder / "upstream"), str(dec.L)],
                cwd=root,
                input=weights + lines.tobytes(),
            )
            ref.extend(
                int(x) for x in raw.splitlines() if x in {b"0", b"1", b"2", b"3"}
            )
        ref = np.asarray(ref)
        counts = np.bincount(ref, minlength=4)
        test = np.concatenate(test)
        np.testing.assert_array_equal(np.bincount(test, minlength=4), row["types"])
        assert len(ref) == len(test) == row["frames"] and test[-1] >= 2
        paired = np.bincount(4 * ref + test, minlength=16).reshape(4, 4)
        bad = np.flatnonzero(ref >= 2)
        print(
            method,
            len(ref),
            "author",
            counts.tolist(),
            "sparse",
            row["types"],
            "disagreements",
            np.sum(test != ref),
            "success flips",
            np.sum((test >= 2) != (ref >= 2)),
            "author frame 300",
            int(bad[299] + 1) if len(bad) >= 300 else None,
            "author rows by sparse columns",
            paired.tolist(),
            flush=True,
        )


if __name__ == "__main__":
    if sys.argv[-1] == "--replay":
        replay(*sys.argv[1:-1])
    else:
        check(*sys.argv[1:])
