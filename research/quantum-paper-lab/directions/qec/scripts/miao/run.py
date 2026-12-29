"""Run against a clean pinned upstream copy. Incomplete FER cells can resume."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import json
import os
import subprocess
import sys
from compare import collect
from extend import extend
from plot import draw
from sim import group, CODES

HERE = Path(__file__).resolve().parent


def build(root, work):
    cmd = ["c++", "-O3", "-std=c++17"]
    if sys.platform == "darwin":
        sdk = subprocess.check_output(["xcrun", "--show-sdk-path"], text=True).strip()
        cmd.extend(["-isystem", sdk + "/usr/include/c++/v1"])
    subprocess.run(
        cmd + ["-shared", "-fPIC", HERE / "decode.cpp", "-o", work / "decode.so"],
        check=True,
    )
    subprocess.run(
        cmd
        + [
            "-I",
            root,
            HERE / "author_check.cpp",
            root / "stabilizerCodes.cpp",
            root / "fileReader.cpp",
            "-o",
            work / "upstream",
        ],
        check=True,
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--upstream", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--workers", type=int, default=6)
    p.add_argument(
        "--resume",
        action="store_true",
        help="Reuse the same working directory and checkpoints",
    )
    p.add_argument(
        "--check-only",
        action="store_true",
        help="Compile and test against upstream only",
    )
    args = p.parse_args()
    if args.output.name != "metrics.json":
        p.error("Choose a fresh directory and name the output metrics.json")
    out = args.output.resolve().parent
    work = out / "work"
    root = args.upstream.resolve()
    for name in ("data", "fits"):
        (work / name).mkdir(parents=True, exist_ok=args.resume)
    os.environ.update(
        OMP_NUM_THREADS="1",
        VECLIB_MAXIMUM_THREADS="1",
        MKL_NUM_THREADS="1",
        OPENBLAS_NUM_THREADS="1",
    )
    train_python = os.environ.get("TRAIN_PYTHON", sys.executable)
    build(root, work)
    subprocess.run([sys.executable, HERE / "check.py", root, work], check=True)
    if args.check_only:
        return
    codes = [c for c in CODES if c.startswith("d")]
    with ThreadPoolExecutor(args.workers) as pool:
        jobs = []
        for c in codes:
            jobs.append(
                pool.submit(
                    subprocess.run,
                    [
                        sys.executable,
                        HERE / "matching.py",
                        root,
                        work / "data",
                        c,
                        "1000000000000",
                    ],
                    check=True,
                )
            )
            for length in [18, 25, 64] if c == "d10" else [18, 25]:
                if args.resume and (work / "fits" / f"{c}-{length}.bin").is_file():
                    continue
                jobs.append(
                    pool.submit(
                        subprocess.run,
                        [
                            train_python,
                            HERE / "train.py",
                            root,
                            work / "fits",
                            c,
                            str(length),
                        ],
                        check=True,
                    )
                )
        for i in (1, 2):
            if args.resume and (work / f"repeat{i}" / "result.json").exists():
                continue
            jobs.append(
                pool.submit(
                    subprocess.run,
                    [
                        sys.executable,
                        HERE / "repeats.py",
                        root,
                        work,
                        train_python,
                        str(i),
                    ],
                    check=True,
                )
            )
        for j in jobs:
            j.result()
        jobs = []
        for c in CODES:
            names = ["BP4", "OBP4"]
            if c in codes:
                names += ["NOBP4", "NBP4"]
                if c != "d4":
                    names.append("opt")
                if c == "d8":
                    names.append("frozen")
                if c == "d10":
                    names += ["NOBP64", "wBP4", "wNBP4", "wNOBP4", "wNOBP64"]
            for name in names:
                jobs.append(
                    pool.submit(
                        group,
                        root,
                        work,
                        c,
                        name,
                        3000 if name.startswith("w") else 500_000,
                    )
                )
        for j in jobs:
            j.result()
    # Pool the workers on the remaining rare-event cells, one cell at a time.
    # The first pass is a checkpoint, never the stopping rule for FER.
    for path in sorted((work / "data").glob("*.json")):
        row = json.loads(path.read_text())
        if row["method"].startswith("w") or row["failures"] == 300:
            continue
        if row["method"] == "MWPM":
            raise RuntimeError(f"Insufficient matching failures at {path.name}")
        extend(
            root,
            work,
            row["code"],
            row["method"],
            row["x"],
            10**12,
            100_000,
            args.workers,
        )
        if json.loads(path.read_text())["failures"] != 300:
            raise RuntimeError(f"Insufficient failures at {path.name}")
    collect(work, out)
    draw(out)


if __name__ == "__main__":
    main()
