import argparse, csv, json
from pathlib import Path


def model(n=4, t=2):
    target = sum(1 << (r * n + c) for r in range(n - t, n) for c in range(n - t, n))
    actions = []
    for axis in (0, 1):
        for slot in range(n - 1, 0, -1):
            for line in range(n):
                ids = [
                    line * n + i if axis == 0 else i * n + line for i in range(slot + 1)
                ]
                actions.append(
                    (
                        slot,
                        sum(1 << i for i in ids[:-1]),
                        1 << ids[-1],
                        1 if axis == 0 else n,
                    )
                )
    return target, actions


def move(s, a):
    _, prefix, hole, step = a
    return s if s & hole else (s & ~prefix) | ((s & prefix) << step)


def sweep(s, actions, n=4, t=2):
    for a in actions:
        if a[0] >= n - t:
            s = move(s, a)
    return s


def reachable(n=4, t=2):
    target, actions = model(n, t)
    # All nontrivial moves increase the bit mask, so successors are already known.
    good = bytearray(1 << (n * n))
    for s in range(len(good) - 1, -1, -1):
        good[s] = s & target == target or any(
            y != s and good[y] for y in (move(s, a) for a in actions)
        )
    return good


def compute():
    target, actions = model()
    good = reachable()
    keys = (
        "supply",
        "four_full",
        "fixed_full",
        "stable_failure",
        "supply_stable_failure",
        "reachable",
        "reachable_policy_failure",
    )
    counts = dict.fromkeys(keys, 0)
    edges = 0
    for s in range(65536):
        x = s
        for _ in range(4):
            x = sweep(x, actions)
        four = x & target == target
        while True:
            y = sweep(x, actions)
            if x == y:
                break
            x = y
        full = x & target == target
        enough = s.bit_count() >= 4
        vals = (
            enough,
            four,
            full,
            not full,
            enough and not full,
            good[s],
            good[s] and not full,
        )
        for k, v in zip(keys, vals):
            counts[k] += v
        assert not four or full
        assert not full or good[s]
        for a in actions:
            y = move(s, a)
            assert y.bit_count() == s.bit_count()
            assert y == s or y > s
            edges += y != s
    ref = json.loads(
        (
            Path(__file__).resolve().parents[1]
            / "results/qrm-functional-20261102/metrics.json"
        ).read_text()
    )
    sample = next(
        row["summary"] for row in ref["results"] if row["summary"]["width"] == 8
    )
    config = ref["config"]
    if (
        sample["target_side"],
        sample["trials"],
        config["loading_probability"],
        config["max_iterations"],
    ) != (4, 100, 0.5, 4):
        raise ValueError("Reference size, trials, loading or rounds changed")
    return dict(
        paper="2411.12401v1",
        paper_reproduced=False,
        total=65536,
        conditions="8->4; independent quadrants; p=.5; 4 rounds; Fig.4; H then V",
        counts=counts,
        checked_edges=edges,
        board_probability={
            k: (counts[k] / 65536) ** 4
            for k in ("supply", "four_full", "fixed_full", "reachable")
        },
        old_100={
            "supply": sample["count_feasible"] / 100,
            "four_full": sample["defect_free"] / 100,
        },
        paper_success=None,
        paper_latency_us={"10": 0.8, "50": 1.0, "90": 1.9},
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    out = p.parse_args().output
    d = compute()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(d, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    with out.with_name("comparison.csv").open("w", newline="") as f:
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
        for k, v in d["board_probability"].items():
            old = d["old_100"].get(k)
            w.writerow(
                [
                    k,
                    d["counts"][k],
                    65536,
                    v,
                    "" if old is None else old,
                    "" if old is None else v - old,
                    "",
                ]
            )


if __name__ == "__main__":
    main()
