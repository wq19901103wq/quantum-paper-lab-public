"""Fixed Fig.4 transcription and conservative schedule diagnostics (stdlib)."""
import argparse
import csv
import itertools
import json
from pathlib import Path

NAMES = ("TL", "TR", "BL", "BR")
INITIAL = "11101010/10010101/11101010/01101001/10011000/10010110/01101101/11010110"
RAW = {
    "Split": "1110/1001/1110/0110 1010/0101/1010/1001 1001/1001/0110/1101 1000/0110/1101/0110",
    "Flip": "1110/1001/1110/0110 0101/1010/0101/1001 1101/0110/1001/1001 0110/1011/0110/0001",
    "Move1": "1111/0101/0111/0011 0011/0101/0011/0101 0111/0011/0101/0101 0011/0111/0011/0001",
    "Move2": "1111/0101/0111/0011 0011/0101/0011/0011 0111/0011/0011/0011 0001/0011/0111/0011",
}


def parse(text, n=4):
    rows = text.split("/")
    if len(rows) != n or any(len(r) != n or set(r) - {"0", "1"} for r in rows):
        raise ValueError("expected binary square")
    return tuple(int(x) for row in rows for x in row)


def encode(q, n=4):
    return "/".join("".join(map(str, q[r*n:(r+1)*n])) for r in range(n))


def split(board):
    return tuple(tuple(board[(r+rs)*8+c+cs] for r in range(4) for c in range(4))
                 for rs, cs in ((0, 0), (0, 4), (4, 0), (4, 4)))


def reflect(q, index):
    return tuple(q[(3-r if index >= 2 else r)*4 + (3-c if index % 2 else c)]
                 for r in range(4) for c in range(4))


def restore(parts):
    parts = [reflect(q, i) for i, q in enumerate(parts)]
    return tuple(parts[(r//4)*2+c//4][(r%4)*4+c%4]
                 for r in range(8) for c in range(8))


def distance(a, b):
    return sum(x != y for x, y in zip(a, b))


def target(q):
    return sum(q[r*4+c] for r in (2, 3) for c in (2, 3))


def sweep(q, order="HV"):
    q = list(q)
    for axis in order:
        for slot in (3, 2):
            for line in range(4):
                ids = [line*4+i if axis == "H" else i*4+line for i in range(slot+1)]
                if not q[ids[-1]]:
                    old = [q[i] for i in ids]
                    for i, value in zip(ids, [0]+old[:-1]):
                        q[i] = value
    return tuple(q)


def line_stage(q, axis, shifts):
    """Translate every atom in each complete line, retaining all atoms."""
    result = [0]*16
    for r in range(4):
        for c in range(4):
            if not q[r*4+c]:
                continue
            dr, dc = (0, shifts[r]) if axis == "H" else (shifts[c], 0)
            nr, nc = r+dr, c+dc
            if not (0 <= nr < 4 and 0 <= nc < 4) or result[nr*4+nc]:
                return None
            result[nr*4+nc] = 1
    return tuple(result)


def successors(q, axis):
    return {out for shifts in itertools.product((-1, 0, 1), repeat=4)
            if (out := line_stage(q, axis, shifts)) is not None}


def explain(a, b):
    answer = {}
    for order in ("H", "V", "HV", "VH"):
        states = {a}
        for axis in order:
            states = {out for q in states for out in successors(q, axis)}
        best = min(distance(q, b) for q in states)
        answer[order] = {"minimum_mismatch": best,
                         "unique_endpoints": len(states),
                         "best_endpoints": sum(distance(q, b) == best for q in states)}
    return answer


def compute():
    initial = parse(INITIAL, 8)
    frames = {key: tuple(parse(q) for q in text.split()) for key, text in RAW.items()}
    normalized = tuple(reflect(q, i) for i, q in enumerate(split(initial)))
    data = {
        "paper": "arXiv:2411.12401v1 Fig.4 p.3",
        "paper_reproduced": False,
        "author_schedule_identified": False,
        "initial": INITIAL,
        "initial_total": sum(initial),
        "quadrant_order": list(NAMES),
        "split_mismatch": sum(distance(a, b) for a, b in zip(split(initial), frames["Split"])),
        "flip_mismatch": sum(distance(a, b) for a, b in zip(normalized, frames["Flip"])),
        "frames": {}, "transitions": {}, "policies": {},
    }
    for name, parts in frames.items():
        data["frames"][name] = {
            "quadrants": [encode(q) for q in parts],
            "cells": sum(len(q) for q in parts),
            "counts": [sum(q) for q in parts],
            "total": sum(map(sum, parts)),
        }
        if name != "Split":
            board = restore(parts)
            data["frames"][name]["restored_center_filled"] = sum(
                board[r*8+c] for r in range(2, 6) for c in range(2, 6))
    pairs = (("Split", "Flip"), ("Flip", "Move1"), ("Move1", "Move2"))
    for before, after in pairs:
        a, b = frames[before], frames[after]
        if before == "Split":
            a = tuple(reflect(q, i) for i, q in enumerate(a))
        delta = [sum(y)-sum(x) for x, y in zip(a, b)]
        data["transitions"][before+"->"+after] = {
            "count_delta": delta,
            "conservation_mismatch_lower_bound": sum(map(abs, delta)),
            "line_models": None if before == "Split" else
                {name: explain(x, y) for name, x, y in zip(NAMES, a, b)},
        }
    for order in ("HV", "VH"):
        parts = normalized
        steps = []
        for label in ("Move1", "Move2"):
            previous = parts
            parts = tuple(sweep(q, order) for q in parts)
            assert all(sum(a) == sum(b) for a, b in zip(previous, parts))
            board = restore(parts)
            steps.append({
                "quadrants": [encode(q) for q in parts],
                "counts": list(map(sum, parts)),
                "mismatch_per_quadrant": [distance(a, b) for a, b in zip(parts, frames[label])],
                "mismatch": sum(distance(a, b) for a, b in zip(parts, frames[label])),
                "restored_board": encode(board, 8),
                "center_filled": sum(board[r*8+c] for r in range(2, 6) for c in range(2, 6)),
            })
        data["policies"][order] = steps
    return data


def write_outputs(output, data):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2)+"\n",
                      encoding="utf-8")
    with output.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(("metric", "paper", "local", "difference"))
        w.writerow(("split_mismatch", 0, data["split_mismatch"], data["split_mismatch"]))
        w.writerow(("flip_mismatch", 0, data["flip_mismatch"], data["flip_mismatch"]))
        for order, steps in data["policies"].items():
            for i, step in enumerate(steps, 1):
                w.writerow((order+" Move"+str(i)+" mismatch", 0, step["mismatch"], step["mismatch"]))
                ref = data["frames"]["Move"+str(i)]["restored_center_filled"]
                w.writerow((order+" Move"+str(i)+" center", ref, step["center_filled"],
                            step["center_filled"]-ref))
        for name, row in data["transitions"].items():
            for q, delta in zip(NAMES, row["count_delta"]):
                w.writerow((name+" "+q+" conservation", 0, delta, delta))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    write_outputs(parser.parse_args().output, compute())


if __name__ == "__main__":
    main()
