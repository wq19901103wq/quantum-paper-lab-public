"""Replay the streamed AtomFlow sorter on Fig. 7a and 7c, then compare to 7b."""

import argparse
import csv
import hashlib
from itertools import product
import json
from pathlib import Path
import platform
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
REFERENCE = HERE.parent / "results/atomflow-grid-20261216/reference.json"
CHIPS = {
    "state_array_start": "5dfe088ff0bf314d6eda1e150e35873e1f1c1d17d59cd86dfb6b88333d698865",
    "target": "7c8cf6b5cfc5ca013b685c34b741bb3e1a006cef3d9e7cd1fa867a8a66896488",
    "state_array_sorted": "b38e7a9d36d43aae8e820902ef032910bb954404468cd8f23a66a3a176396da9",
}
SORTERS = {
    "88131be": (
        "1cc419589d456f0038078d0e5f6752670d0d00644cfd1ec7284074a8fb5f1b17",
        "916d7aa37f19f54db847d69dde437aa1edbb8228bf1c6844c00550266dd71d64",
    ),
    "aa637b6": (
        "035f05c7936cef95c323e7eb666870f9af9e3e72fc74fdd21ffafad87390986b",
        "8e3783d48027e35d97b4ce337459192ab4d7d1f28404037b35b00b3ae429e3f0",
    ),
}


def check(path, sha):
    if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
        raise ValueError("Unexpected source version: " + path.name)


def grid(images, name):
    from PIL import Image

    path = images / (name + ".png")
    check(path, CHIPS[name])
    rows, cols = (20, 16) if name == "target" else (24, 24)
    bits = []
    with Image.open(path) as im:
        if im.size != (100 * cols, 100 * rows):
            raise ValueError("Unexpected grid size")
        for y in range(0, im.height, 100):
            row = ""
            for x in range(0, im.width, 100):
                colors = im.crop((x, y, x + 100, y + 100)).getcolors(1)
                if not colors:
                    raise ValueError("Mixed colors in grid cell")
                row += "1" if colors[0][1][0] < 100 else "0"
            bits.append(row)
    return bits


def simulate(src, ap, images, version):
    for ext, sha in zip(("cpp", "hpp"), SORTERS[version]):
        check(src / ("sortLatticeByRow." + ext), sha)
    start = grid(images, "state_array_start")
    goal = grid(images, "target")
    with tempfile.TemporaryDirectory() as work:
        binary = Path(work) / "grid"
        cmd = [
            "c++",
            "-std=c++14",
            "-O1",
            "-Wno-unknown-pragmas",
            "-D__AP_INT_SPECIAL_H__",
            "-D__AP_FIXED_SPECIAL_H__",
            "-I" + str(HERE / "atomflow_cpu"),
            "-I" + str(ap / "include"),
            "-I" + str(src),
        ]
        if version == "aa637b6":
            cmd.append("-DLEGACY")
        if platform.system() == "Darwin":
            sdk = subprocess.check_output(
                ["xcrun", "--show-sdk-path"], text=True
            ).strip()
            cmd += ["-isysroot", sdk, "-isystem", sdk + "/usr/include/c++/v1"]
        subprocess.run(
            cmd
            + [HERE / "atomflow_grid.cpp", src / "sortLatticeByRow.cpp", "-o", binary],
            check=True,
        )
        raw = subprocess.check_output(
            [binary], input="\n".join(start + goal) + "\n", text=True
        )
    lines = iter(raw.splitlines())
    tag, ok, count = next(lines).split()
    if tag != "GRID" or ok != "1":
        raise ValueError("Sort failed")
    moves = []
    for _ in range(int(count)):
        done, flags, n = map(int, next(lines).split())
        if not done or not 2 <= n <= 4:
            raise ValueError("Rejected move")
        moves.append(
            [
                flags,
                [
                    [list(map(int, a.split())) for a in next(lines).split("|")]
                    for _ in range(n)
                ],
            ]
        )
    executed = [next(lines) for _ in range(24)]
    if list(lines) != executed:
        raise ValueError("Internal lattice and C++ replay disagree")
    return dict(
        start=start,
        goal=goal,
        moves=moves,
        executed=executed,
        paper=grid(images, "state_array_sorted"),
    )


def occupied(bits, rows=24, cols=24):
    if len(bits) != rows or any(len(s) != cols or set(s) - set("01") for s in bits):
        raise ValueError("Malformed lattice")
    return {(r, c) for r, row in enumerate(bits) for c, b in enumerate(row) if b == "1"}


def apply_move(state, flags, steps):
    """Pair tones in order. All pickup sites are cleared before any placement."""
    shape = list(map(len, steps[0]))
    if len(shape) != 2 or not min(shape) or max(shape) > 16:
        raise ValueError("Invalid tone selection")
    for step in steps:
        if list(map(len, step)) != shape or any(a != sorted(set(a)) for a in step):
            raise ValueError("Unpaired or unordered tones")
    src = set()
    dst = set()
    for p, q in zip(product(*steps[0]), product(*steps[-1])):
        if p in state:
            src.add(p)
            if all(0 <= x < 24 for x in q):
                dst.add(q)
    rest = state - src
    if rest & dst or bool(flags & 1) != (len(src) > len(dst)):
        raise ValueError("Collision or incorrect discard flag")
    return rest | dst


def compare(data):
    initial = occupied(data["start"])
    state = initial
    for flags, steps in data["moves"]:
        state = apply_move(state, flags, steps)
    if state != occupied(data["executed"]):
        raise ValueError("Python replay disagrees with C++")
    goal = {(r + 2, c + 4) for r, c in occupied(data["goal"], 20, 16)}
    center = set(product(range(2, 22), range(4, 20)))
    paper = occupied(data["paper"])
    rows = []
    for p in product(range(24), repeat=2):
        a, b = int(p in paper), int(p in state)
        rows.append(
            [*p, int(p in initial), int(p in goal) if p in center else "", a, b, b - a]
        )
    return dict(
        moves=len(data["moves"]),
        discarded_moves=sum(f & 1 for f, _ in data["moves"]),
        initial=len(initial),
        remaining=len(state),
        paper_remaining=len(paper),
        removed=len(initial) - len(state),
        targets=len(goal),
        filled=len(goal & state),
        center_before=len((initial ^ goal) & center),
        center_after=len((state ^ goal) & center),
        paper_center_errors=len((paper ^ goal) & center),
        outside_errors=len((state ^ paper) - center),
        board_errors=len(state ^ paper),
        only_paper=len(paper - state),
        only_run=len(state - paper),
        paper_reproduced=False,
    ), rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    for key in ("src", "ap", "images"):
        p.add_argument("--" + key, type=Path)
    p.add_argument("--version", choices=SORTERS, default="88131be")
    args = p.parse_args()
    out = args.output
    out.parent.mkdir(parents=True, exist_ok=True)
    if args.src and args.ap and args.images:
        data = simulate(args.src, args.ap, args.images, args.version)
    elif args.src or args.ap or args.images or args.version != "88131be":
        p.error("simulation needs --src, --ap and --images together")
    else:
        data = json.loads(REFERENCE.read_text())
    metrics, rows = compare(data)
    if args.src:
        out.with_name("reference.json").write_text(
            json.dumps(data, separators=(",", ":")) + "\n"
        )
    out.write_text(json.dumps(metrics, indent=2) + "\n")
    with out.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["row", "column", "initial", "target", "paper", "result", "delta"])
        w.writerows(rows)


if __name__ == "__main__":
    main()
