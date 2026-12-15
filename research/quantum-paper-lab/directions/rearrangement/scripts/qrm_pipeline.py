"""Exact finite diagnosis of the visible two-stage Fig.6 projection."""
import argparse
import csv
import itertools
import json
from pathlib import Path

ROWS = ("purple", "green", "blue", "orange", "red")
INITIAL = {"red": "01010", "orange": "11011", "blue": "01010"}
QUEUES = {3: dict(zip(reversed(ROWS), ("01010", "11011", "01010", "0010", "011"))),
          6: {"red": "0010", "orange": "110"}}
COLUMNS = {(3, 0): (("green", "purple"), "01", "10"),
           (3, 1): (("purple",), "0", "1"),
           (6, 0): (tuple(reversed(ROWS)), "11101", "10110"),
           (6, 1): (("orange", "blue", "green", "purple"), "1110", "0111")}


def observations():
    result = {}
    for t, queues in QUEUES.items():
        for row, bits in queues.items():
            for i, bit in enumerate(bits):
                result[f"t{t}/queue/{row}/{i}"] = bit
    for (t, stage), (rows, bits, commands) in COLUMNS.items():
        for row, bit, cmd in zip(rows, bits, commands):
            result[f"t{t}/col{stage}/{row}"] = bit
            result[f"t{t}/cmd{stage}/{row}"] = cmd
    return result


def simulate(row, initial, enables, mode, command):
    """Boundary k completes row-index + stage == k; snapshot t follows k<t-1."""
    r = ROWS.index(row)
    predicted = {}
    queue = initial
    writes = {}
    for t in range(2, 7):
        edge = t - 2
        stage = edge - r
        if 0 <= stage < len(enables):
            enable = enables[stage]
            pre = int(queue[-1])
            if mode == "mux":
                # A physical shift and consumption of a slot are separate.
                cmd = enable & (1-pre)
                bit = pre | (enable & int(queue[-2]))
                queue = "0" + queue[:-2] if cmd else queue[:-1]
            else:
                if enable:
                    queue = queue[:-1]
                post = int(queue[-1]) if queue else 0
                bit = {"pre": pre, "post": post, "gate": (1-enable) | pre}[mode]
                cmd = {"inverse": 1-bit, "enable": enable, "disable": 1-enable}[command]
            writes[stage] = (bit, cmd)
        if row in QUEUES.get(t, {}):
            # Extra or missing queue positions count as one mismatch each.
            n = max(len(queue), len(QUEUES[t][row]))
            for i in range(n):
                predicted[f"t{t}/queue/{row}/{i}"] = queue[i] if i < len(queue) else "-"
        for (frame, j), (rows, _, _) in COLUMNS.items():
            if frame == t and row in rows:
                bit, cmd = writes[j]
                predicted[f"t{t}/col{j}/{row}"] = str(bit)
                predicted[f"t{t}/cmd{j}/{row}"] = str(cmd)
    return predicted


def solve(mode, command, choices=(0, 1)):
    observed = observations()
    result = {"mode": mode, "command": command, "minimum_mismatches": 0,
              "minimizer_count": 1, "candidate_count": 1, "rows": {}}
    forced = set()

    for r, row in enumerate(ROWS):
        originals = [INITIAL[row]] if row in INITIAL else [format(i, "05b") for i in range(32)]
        events = min(2, 5-r)
        best = None
        count = 0
        candidates = 0
        intersection = set()
        for initial in originals:
            for enables in itertools.product(choices, repeat=events):
                candidates += 1
                pred = simulate(row, initial, enables, mode, command)
                errors = {key for key in pred if pred[key] != observed.get(key, "-")}
                score = len(errors)
                if best is None or score < best:
                    best, count, intersection = score, 0, errors.copy()
                    witness = {"initial": initial, "enables": list(enables),
                               "mismatches": [{"position": k, "paper": observed.get(k, "-"),
                                               "simulation": pred[k]} for k in sorted(errors)]}
                if score == best:
                    count += 1
                    intersection &= errors
        result["rows"][row] = {"minimum_mismatches": best, "minimizers": count,
                               "candidates": candidates, "witness": witness}
        result["minimum_mismatches"] += best
        result["minimizer_count"] *= count
        result["candidate_count"] *= candidates
        forced |= intersection
    result["consistent_solutions"] = result["minimizer_count"] if result["minimum_mismatches"] == 0 else 0
    result["unavoidable_positions"] = sorted(forced)
    return result


def forward_frame():
    """Advance the first snapshot without guessing any invisible original row."""
    queue = QUEUES[3].copy()
    columns = [list(COLUMNS[3, j][1:]) for j in range(2)]
    for edge in range(2, 5):
        for j in (1, 0):
            row = ROWS[edge-j]
            pending = queue[row]
            # Move the physical prefix when the inspected site is empty.
            move = pending.endswith("0")
            moved = "0"+pending[:-1] if move else pending
            queue[row] = moved[:-1]
            columns[j][0] = moved[-1]+columns[j][0]
            columns[j][1] = str(int(move))+columns[j][1]
    # The other queues have left the illustrated two stages.
    return {"red": queue["red"], "orange": queue["orange"],
            "column0": columns[0][0], "cmd0": columns[0][1],
            "column1": columns[1][0], "cmd1": columns[1][1]}


def run():
    results = [solve(mode, command) for mode in ("pre", "post", "gate")
               for command in ("inverse", "enable", "disable")]
    results.extend([solve("mux", "all_enabled", (1,)), solve("mux", "conditional")])
    labels, frame, _ = COLUMNS[6, 0]
    labels = [row for row in labels if row in INITIAL]
    known = "".join(INITIAL[row][-1] for row in labels)
    shown = frame[:len(known)]
    wrong = [row for row, a, b in zip(labels, known, shown) if a != b]
    actual = forward_frame()
    expected = dict(QUEUES[6], column0=COLUMNS[6,0][1], cmd0=COLUMNS[6,0][2],
                    column1=COLUMNS[6,1][1], cmd1=COLUMNS[6,1][2])
    delta = sum(a != b for k in expected for a,b in itertools.zip_longest(actual[k], expected[k]))
    return {"frame6": {"paper": expected, "prediction": actual, "wrong_bits": delta,
                       "visible": 25, "carried_from_frame3": 6, "new_bits": 19},
            "identity": "fig6_visible_two_stage_diagnosis", "paper_reproduced": False,
            "source": "https://arxiv.org/pdf/2411.12401v1#page=5",
            "observed_bits": len(observations()), "tolerance_bits": 0,
            "schedule": "edge=row_index+stage; snapshot t includes edge<t-1",
            "results": results,
            "caption_original_lsb": {"known_rows": labels, "paper": shown, "original": known,
                                     "mismatches": len(wrong), "unavoidable_rows": wrong},
            "paper_timing": {"MHz": 250, "clock_ns": 4, "rounds": 4,
                             "side": [10, 50, 90], "latency_us": [0.8, 1.0, 1.9],
                             "local_latency_us": None},
            "scope": "All relevant enables; unspecified later-stage enables projected out. No hardware latency claim."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outdir", type=Path, required=True)
    args = parser.parse_args()
    args.outdir.mkdir(parents=True, exist_ok=True)
    metrics = run()
    (args.outdir / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=1) + "\n")
    with (args.outdir / "comparison.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("mode", "command", "target_mismatches", "local_mismatches", "difference_bits",
                         "consistent_solutions", "minimizers", "candidates"))
        for item in metrics["results"]:
            writer.writerow((item["mode"], item["command"], 0, item["minimum_mismatches"],
                             item["minimum_mismatches"], item["consistent_solutions"],
                             item["minimizer_count"], item["candidate_count"]))


if __name__ == "__main__":
    main()
