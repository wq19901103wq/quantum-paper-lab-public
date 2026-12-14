"""QRM 4x4 single-quadrant parallel-stage enumeration (arXiv:2411.12401v1).

Extension of scripts/qrm_reachable.py: the fixed four-round sweep (H then V,
slots from the target outward) is re-expressed in *parallel stages*, where one
stage is one (axis, slot) command applied to all four lines at once.  That is
the row/column concurrency the paper's AOD batches use in scripts/qrm.py, and
moving a whole line either does nothing or strictly increases the occupancy
bitmask, so the state DAG is exact and the shortest-stage values below are
exact (backward DP over integer-ordered states).  The serial line-action model
(24 actions, one line-slot move at a time) is kept as the no-parallelism
extreme and reproduces the existing arbitrarily-serial upper bound.

Local conventions (the paper does not define these):
  * 4x4 quadrant, target = bottom-right 2x2 (Fig.4 normalisation).
  * Parallel stage = (axis, slot) with slot >= n-t = 2; the fixed rule never
    applies slot-1 moves, so slot-1 stages are excluded from the primary
    parallel model (a slot-1 sensitivity is reported separately).
  * One round = H3,H2 then V3,V2 (4 stages); four rounds = 16 stages.
  * "alternating" = the pass order inside each round alternates H-led /
    V-led rounds. This is a local baseline, not the author's schedule.
  * No training, no sampling, no latency or resource extrapolation.
Deterministic, Python 3 standard library only.
"""

import argparse
import csv
import json
from pathlib import Path

N = 4
T = 2
TOTAL = 1 << (N * N)
TARGET = sum(1 << (r * N + c) for r in range(N - T, N) for c in range(N - T, N))
SUPPLY_NEEDED = T * T

FIXED_ORDER = tuple(
    (axis, slot) for axis in (0, 1) for slot in range(N - 1, N - T - 1, -1)
)  # ((0,3),(0,2),(1,3),(1,2))
ROUND_STAGES = len(FIXED_ORDER)  # 4
ROUNDS = 4
PARALLEL_BUDGET = ROUND_STAGES * ROUNDS  # 16
SERIAL_BUDGET = 16 * ROUNDS  # 64 serial line-actions in four rounds


def build_actions(n):
    """All serial line-slot prefix actions for an n x n quadrant.

    Returns tuples (axis, slot, line, prefix_mask, hole_bit, step).
    axis 0 = horizontal (move right, step 1), axis 1 = vertical (step n).
    """
    acts = []
    for axis in (0, 1):
        step = 1 if axis == 0 else n
        for slot in range(n - 1, 0, -1):
            for line in range(n):
                ids = [line * n + i if axis == 0 else i * n + line for i in range(slot + 1)]
                acts.append((axis, slot, line, sum(1 << i for i in ids[:-1]), 1 << ids[-1], step))
    return tuple(acts)


def stage_map(n):
    """Group line actions by (axis, slot)."""
    table = {}
    for act in build_actions(n):
        table.setdefault((act[0], act[1]), []).append(act)
    return {k: tuple(v) for k, v in table.items()}


def stage_types(n, t):
    """Stages of the fixed rule for an n x n quadrant with target side t."""
    return tuple((axis, slot) for axis in (0, 1) for slot in range(n - 1, n - t - 1, -1))


def line_move(s, act):
    _, _, _, prefix, hole, step = act
    return s if s & hole else (s & ~prefix) | ((s & prefix) << step)


def stage_move(s, stage, table):
    axis, slot = stage
    y = s
    for act in table[(axis, slot)]:
        y = line_move(y, act)
    return y


def target_of(n, t):
    return sum(1 << (r * n + c) for r in range(n - t, n) for c in range(n - t, n))


def shortest_dist(n, t, successors):
    """Backward DP over the integer-ordered DAG.

    Every non-trivial move increases the bitmask, so all successors y > s and
    are already resolved when scanning s downward.  Returns a list of minimum
    stage/action counts, or None when the target is unreachable.
    """
    nt = 1 << (n * n)
    target = target_of(n, t)
    dist = [None] * nt
    for s in range(nt - 1, -1, -1):
        if s & target == target:
            dist[s] = 0
            continue
        best = None
        for y in successors(s):
            if y != s:
                dy = dist[y]
                if dy is not None and (best is None or dy + 1 < best):
                    best = dy + 1
        dist[s] = best
    return dist


def apply_rounds(s, rounds, order, table):
    for _ in range(rounds):
        for stage in order:
            s = stage_move(s, stage, table)
    return s


def fixed_point(s, order, table):
    x = s
    while True:
        y = apply_rounds(x, 1, order, table)
        if y == x:
            return x
        x = y


def alternating_order(round_index):
    """H-led / V-led pass order alternating by round (local baseline)."""
    if round_index % 2 == 0:
        return FIXED_ORDER
    return tuple(stage for axis in (1, 0) for stage in FIXED_ORDER if stage[0] == axis)


def histogram(dist):
    hist = {}
    for d in dist:
        if d is None:
            hist["unreachable"] = hist.get("unreachable", 0) + 1
        else:
            hist[str(d)] = hist.get(str(d), 0) + 1
    return hist


def compute():
    table = stage_map(N)
    parallel_stages = stage_types(N, T)  # 4 stages H3,H2,V3,V2
    slots1_stages = ((0, 1), (1, 1))  # diagnostic extension

    dist_parallel = shortest_dist(
        N, T, lambda s: [stage_move(s, st, table) for st in parallel_stages]
    )
    dist_serial = shortest_dist(N, T, lambda s: [line_move(s, a) for a in build_actions(N)])
    dist_parallel_s1 = shortest_dist(
        N, T, lambda s: [stage_move(s, st, table) for st in parallel_stages + slots1_stages]
    )

    supply = stable_full = stable_failure = supply_stable_failure = 0
    serial_reachable = serial_policy_failure = 0
    parallel_reachable = parallel_four = serial_four_budget = 0
    fixed_four = alternating_four = checked_edges = 0

    for s in range(TOTAL):
        enough = s.bit_count() >= SUPPLY_NEEDED
        four = apply_rounds(s, ROUNDS, FIXED_ORDER, table) & TARGET == TARGET
        sfull = fixed_point(s, FIXED_ORDER, table) & TARGET == TARGET
        alt = s
        for r in range(ROUNDS):
            alt = apply_rounds(alt, 1, alternating_order(r), table)
        alt_full = alt & TARGET == TARGET

        serial_ok = dist_serial[s] is not None
        parallel_ok = dist_parallel[s] is not None

        supply += enough
        fixed_four += four
        stable_full += sfull
        stable_failure += not sfull
        supply_stable_failure += enough and not sfull
        serial_reachable += serial_ok
        serial_policy_failure += serial_ok and not sfull
        parallel_reachable += parallel_ok
        parallel_four += parallel_ok and dist_parallel[s] <= PARALLEL_BUDGET
        serial_four_budget += serial_ok and dist_serial[s] <= SERIAL_BUDGET
        alternating_four += alt_full
        checked_edges += sum(line_move(s, a) != s for a in build_actions(N))

        # DAG / budget invariants.
        assert four <= sfull
        assert not sfull or serial_ok
        assert parallel_ok <= serial_ok
        if parallel_ok:
            assert dist_parallel[s] <= PARALLEL_BUDGET

    counts = dict(
        supply=supply,
        fixed_four=fixed_four,
        fixed_full=stable_full,
        stable_failure=stable_failure,
        supply_stable_failure=supply_stable_failure,
        alternating_four=alternating_four,
        parallel_four=parallel_four,
        parallel_reachable=parallel_reachable,
        serial_four_budget=serial_four_budget,
        serial_reachable=serial_reachable,
        serial_policy_failure=serial_policy_failure,
    )
    board = {k: (counts[k] / TOTAL) ** 4 for k in counts}

    assert fixed_four == 61090, "fixed-rule 4-round count moved"
    assert serial_reachable == 64685, "arbitrary-serial upper bound moved"

    source = "results/qrm-functional-20261102/metrics.json"
    archive = json.loads((Path(__file__).resolve().parents[1] / source).read_text())
    cfg = archive["config"]
    old = next(r["summary"] for r in archive["results"] if r["summary"]["width"] == 8)
    if (cfg["loading_probability"], cfg["max_iterations"], old["target_side"], old["trials"]) != (
        0.5,
        ROUNDS,
        4,
        100,
    ):
        raise ValueError("Incompatible QRM baseline")
    return dict(
        paper="2411.12401v1",
        paper_reproduced=False,
        total=TOTAL,
        conditions=(
            "8->4 (independently scheduled quadrants); 4x4 quadrant -> 2x2 bottom-right; "
            "p=.5 Bernoulli per site; 4 rounds; Fig.4 normalisation; "
            "parallel stage = (axis, slot>=2) on all four lines; "
            "round = H3,H2,V3,V2; local conventions only, no extrapolation"
        ),
        stage_model=dict(
            parallel=(
                "one (axis, slot>=2) command applied to all four lines "
                "(row concurrency H, column concurrency V); four stage types "
                "H3,H2,V3,V2; 4 rounds == 16 stages"
            ),
            serial=(
                "single line-slot prefix action; 24 types, slots {1,2,3}; "
                "no-parallelism extreme and existing upper bound"
            ),
            alternating=(
                "same 16 stages but each round starts H-led / V-led "
                "alternately; local baseline, not the author schedule"
            ),
        ),
        counts=counts,
        board_probability={
            k: board[k]
            for k in (
                "supply",
                "fixed_four",
                "alternating_four",
                "parallel_four",
                "serial_four_budget",
                "serial_reachable",
            )
        },
        shortest_parallel_stage_histogram=histogram(dist_parallel),
        shortest_serial_action_histogram=histogram(dist_serial),
        parallel_budget_stages=PARALLEL_BUDGET,
        serial_budget_line_actions=SERIAL_BUDGET,
        checked_edges=checked_edges,
        diagnostics=dict(
            parallel_slot1_stages="(0,1),(1,1) added to the 4-stage model",
            parallel_reachable_with_slot1=sum(1 for d in dist_parallel_s1 if d is not None),
            serial_minus_parallel_gap=(serial_reachable - parallel_reachable),
            gap_resolved_by_slot1=(
                sum(1 for d in dist_parallel_s1 if d is not None) - parallel_reachable
            ),
        ),
        old_100={
            "supply": old["count_feasible"] / old["trials"],
            "fixed_four": old["defect_free"] / old["trials"],
            "source": source,
        },
        paper_success=None,
        paper_latency_us={"10": 0.8, "50": 1.0, "90": 1.9},
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    out = parser.parse_args().output
    metrics = compute()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(metrics, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    with out.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "metric",
                "quadrant_count",
                "total",
                "board_probability",
                "old_100_probability",
                "difference",
                "paper_probability",
            ]
        )
        for k, v in metrics["board_probability"].items():
            old = metrics["old_100"].get(k)
            w.writerow(
                [
                    k,
                    metrics["counts"][k],
                    TOTAL,
                    v,
                    "" if old is None else old,
                    "" if old is None else v - old,
                    "",
                ]
            )
    print(
        json.dumps(
            dict(
                paper_reproduced=False,
                counts=metrics["counts"],
                board_probability=metrics["board_probability"],
                diagnostics=metrics["diagnostics"],
            ),
            sort_keys=True,
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
