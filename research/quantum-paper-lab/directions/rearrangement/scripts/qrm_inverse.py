"""Inverse two-move search for QRM Fig.4 under Fig.6 slot/enable semantics."""

import argparse, csv, importlib.util, json
from pathlib import Path

NAMES = ("TL", "TR", "BL", "BR")
ORDERS = ("HV", "VH")
ORDER_PAIRS = tuple((a, b) for a in ORDERS for b in ORDERS)
SLOTS = {"target": (3, 2), "extended": (3, 2, 1, 0)}
CACHE = {}


def load_schedule():
    p = Path(__file__).with_name("qrm_schedule.py")
    s = importlib.util.spec_from_file_location("qrm_schedule", p)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def pack(q):
    return sum(v << i for i, v in enumerate(q))


def bit(x, r, c):
    return (x >> (r * 4 + c)) & 1


def encode(x):
    return "/".join("".join(str(bit(x, r, c)) for c in range(4)) for r in range(4))


def stage(x, axis, slot, mask):
    k = (x, axis, slot, mask)
    if k in CACHE:
        return CACHE[k]
    y = x
    if axis == "H":
        for r in range(4):
            if mask >> r & 1 and not bit(y, r, slot):
                b = r * 4
                row = (y >> b) & 15
                row = (row & ~((1 << (slot + 1)) - 1)) | (
                    (row & ((1 << slot) - 1)) << 1
                )
                y = (y & ~(15 << b)) | ((row & 15) << b)
    else:
        for c in range(4):
            if mask >> c & 1 and not bit(y, slot, c):
                v = [bit(y, r, c) for r in range(4)]
                for r in range(4):
                    b = r * 4 + c
                    q = 0 if r == 0 else (v[r - 1] if r <= slot else v[r])
                    y = (y | (1 << b)) if q else (y & ~(1 << b))
    CACHE[k] = y
    return y


def stages(order, slots):
    return [(axis, slot) for axis in order for slot in slots]


def sweep_map(start, order, slots):
    states = {start: (1, ())}
    for axis, slot in stages(order, slots):
        nxt = {}
        for st, (cnt, wit) in states.items():
            for mask in range(16):
                ns = stage(st, axis, slot, mask)
                nw = wit + (mask,)
                old = nxt.get(ns)
                nxt[ns] = (
                    (cnt, nw)
                    if old is None
                    else (old[0] + cnt, old[1] if old[1] <= nw else nw)
                )
        states = nxt
    return states


def replay_step(x, axis, slot, mask):
    y, moved = x, 0
    for line in range(4):
        if not (mask >> line & 1):
            continue
        if axis == "H":
            if bit(y, line, slot):
                continue
            src = [(line, c) for c in range(slot) if bit(y, line, c)]
            dst = [(line, c + 1) for _, c in src]
        else:
            if bit(y, slot, line):
                continue
            src = [(r, line) for r in range(slot) if bit(y, r, line)]
            dst = [(r + 1, line) for r, _ in src]
        if len(set(dst)) != len(dst):
            raise AssertionError("duplicate destination")
        for r, c in dst:
            if not (0 <= r < 4 and 0 <= c < 4):
                raise AssertionError("out of bounds")
            if bit(y, r, c) and (r, c) not in src:
                raise AssertionError("collision")
        for r, c in src:
            y &= ~(1 << (r * 4 + c))
        for r, c in dst:
            y |= 1 << (r * 4 + c)
        moved += len(src)
    return y, moved


def replay(start, order, slots, masks):
    seq = stages(order, slots)
    if len(masks) != len(seq):
        raise AssertionError("mask length")
    state, total = start, 0
    for (axis, slot), mask in zip(seq, masks):
        state, m = replay_step(state, axis, slot, mask)
        total += m
    if state.bit_count() != start.bit_count():
        raise AssertionError("atom conservation")
    return state, total


def solve_quadrant(flip, move1, move2, order1, order2, slots):
    step1 = sweep_map(flip, order1, slots)
    seq2 = stages(order2, slots)
    memo = [{} for _ in range(len(seq2) + 1)]

    def finish(i, st):
        if i == len(seq2):
            return (st ^ move2).bit_count(), 1, ()
        if st in memo[i]:
            return memo[i][st]
        axis, slot = seq2[i]
        best, count, wit = None, 0, None
        for mask in range(16):
            d2, cnt2, w2 = finish(i + 1, stage(st, axis, slot, mask))
            cand = (mask,) + w2
            if best is None or d2 < best:
                best, count, wit = d2, cnt2, cand
            elif d2 == best:
                count += cnt2
                if cand < wit:
                    wit = cand
        memo[i][st] = (best, count, wit)
        return memo[i][st]

    best_total, best_count, best_key, record = None, 0, None, None
    for mid, (cnt1, w1) in step1.items():
        d1 = (mid ^ move1).bit_count()
        d2, cnt2, w2 = finish(0, mid)
        total = d1 + d2
        key = (total, d1, d2, w1, w2)
        if best_total is None or total < best_total:
            best_total, best_count = total, cnt1 * cnt2
            best_key, record = key, (mid, w1, w2)
        elif total == best_total:
            best_count += cnt1 * cnt2
            if key < best_key:
                best_key, record = key, (mid, w1, w2)
    mid, w1, w2 = record
    end1, moves1 = replay(flip, order1, slots, w1)
    if end1 != mid:
        raise AssertionError("step1 replay mismatch")
    end2, moves2 = replay(mid, order2, slots, w2)
    d1 = (mid ^ move1).bit_count()
    d2 = (end2 ^ move2).bit_count()
    if (d1 + d2, d1, d2) != best_key[:3]:
        raise AssertionError("step2 replay mismatch")
    cells = []
    for a, b, frame in ((move1, mid, "Move1"), (move2, end2, "Move2")):
        for r in range(4):
            for c in range(4):
                if bit(a, r, c) != bit(b, r, c):
                    cells.append(
                        {
                            "frame": frame,
                            "cell": [r, c],
                            "paper": bit(a, r, c),
                            "local": bit(b, r, c),
                        }
                    )
    return {
        "minimum_total_mismatch": best_total,
        "move1_mismatch": d1,
        "move2_mismatch": d2,
        "optimal_command_pairs": best_count,
        "witness": {
            "step1_masks": list(w1),
            "step2_masks": list(w2),
            "midpoint": encode(mid),
            "endpoint": encode(end2),
            "mismatch_cells": cells,
            "unit_moves": [moves1, moves2],
            "replay_ok": True,
        },
    }


def compute():
    s = load_schedule()
    frames = {
        k: tuple(pack(q) for q in (s.parse(x) for x in t.split()))
        for k, t in s.RAW.items()
    }
    split = s.split(s.parse(s.INITIAL, 8))
    flipped = tuple(s.reflect(q, i) for i, q in enumerate(split))
    split_raw = [s.parse(t) for t in s.RAW["Split"].split()]
    flip_raw = [s.parse(t) for t in s.RAW["Flip"].split()]
    data = {
        "paper": "arXiv:2411.12401v1 Fig.4 p.3",
        "paper_reproduced": False,
        "author_schedule_identified": False,
        "tolerance_cells": 0,
        "quadrant_order": list(NAMES),
        "frames": {
            k: {
                "quadrants": [encode(q) for q in v],
                "counts": [q.bit_count() for q in v],
                "total": sum(q.bit_count() for q in v),
            }
            for k, v in frames.items()
        },
        "split_mismatch": sum(s.distance(a, b) for a, b in zip(split, split_raw)),
        "flip_mismatch": sum(s.distance(a, b) for a, b in zip(flipped, flip_raw)),
        "models": {
            k: {
                "slots": list(v),
                "stages_per_step": 2 * len(v),
                "commands_per_step": 16 ** (2 * len(v)),
            }
            for k, v in SLOTS.items()
        },
    }
    flip, m1, m2 = frames["Flip"], frames["Move1"], frames["Move2"]
    lower = [
        max(0, abs(m1[i].bit_count() - flip[i].bit_count()))
        + max(0, abs(m2[i].bit_count() - flip[i].bit_count()))
        for i in range(4)
    ]
    data["conservation_lower_bound_total"] = lower
    results, selected, exact = {}, {}, {}
    for qi, name in enumerate(NAMES):
        results[name], best_sel = {}, None
        for model, slots in SLOTS.items():
            results[name][model] = {}
            for o1, o2 in ORDER_PAIRS:
                label = o1 + "-" + o2
                row = solve_quadrant(flip[qi], m1[qi], m2[qi], o1, o2, slots)
                results[name][model][label] = row
                key = (
                    row["minimum_total_mismatch"],
                    0 if model == "target" else 1,
                    ORDER_PAIRS.index((o1, o2)),
                )
                if best_sel is None or key < best_sel[0]:
                    best_sel = key, model, label, row
        _, model, label, row = best_sel
        selected[name] = {
            "model": model,
            "order_pair": label,
            "minimum_total_mismatch": row["minimum_total_mismatch"],
            "move1_mismatch": row["move1_mismatch"],
            "move2_mismatch": row["move2_mismatch"],
            "witness": row["witness"],
        }
        hits = [
            m + ":" + a + "-" + b
            for m in SLOTS
            for a, b in ORDER_PAIRS
            if results[name][m][a + "-" + b]["minimum_total_mismatch"] == 0
        ]
        exact[name] = {"exact_hit": bool(hits), "model_order_hits": hits}
    data["results"], data["selected"] = results, selected
    data["other_three_exact"] = {
        "quadrants": {k: exact[k] for k in ("TR", "BL", "BR")},
        "all_exact_without_TL": all(exact[k]["exact_hit"] for k in ("TR", "BL", "BR")),
    }
    data["summary"] = {
        "all_quadrants_selected_total": sum(
            selected[k]["minimum_total_mismatch"] for k in NAMES
        ),
        "without_TL_selected_total": sum(
            selected[k]["minimum_total_mismatch"] for k in ("TR", "BL", "BR")
        ),
        "TL_conservation_lower_bound": lower[0],
        "TL_selected_reaches_lower_bound": selected["TL"]["minimum_total_mismatch"]
        == lower[0],
    }
    return data


def write_outputs(output, data):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
    with output.with_name("comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            (
                "scope",
                "model",
                "order_pair",
                "metric",
                "paper",
                "local",
                "difference",
                "optimal_command_pairs",
            )
        )
        for name, val in (
            ("split_mismatch", data["split_mismatch"]),
            ("flip_mismatch", data["flip_mismatch"]),
        ):
            w.writerow(("global", "-", "-", name, 0, val, val, 1))
        for name in NAMES:
            for model in SLOTS:
                for o1, o2 in ORDER_PAIRS:
                    label = o1 + "-" + o2
                    row = data["results"][name][model][label]
                    for metric, local in (
                        ("Move1_mismatch", row["move1_mismatch"]),
                        ("Move2_mismatch", row["move2_mismatch"]),
                        ("Total_mismatch", row["minimum_total_mismatch"]),
                    ):
                        w.writerow(
                            (
                                name,
                                model,
                                label,
                                metric,
                                0,
                                local,
                                local,
                                row["optimal_command_pairs"],
                            )
                        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    write_outputs(parser.parse_args().output, compute())


if __name__ == "__main__":
    main()
