"""Replay the Fig. 7 discard and parking decisions in the original row sorter."""

import argparse
import csv
import hashlib
import json
import tempfile
from pathlib import Path
import atomflow_grid as grid

HERE = grid.REFERENCE.parents[1] / "atomflow-decisions-20261218"


def trace(src, ap, images, original):
    cpp = src / "sortLatticeByRow.cpp"
    hpp = cpp.with_suffix(".hpp")
    for f, h in zip((cpp, hpp), grid.SORTERS["88131be"]):
        grid.check(f, h)
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        log = tmp / "trace.txt"
        code = (
            "#include <fstream>\nstatic std::ofstream audit("
            + json.dumps(str(log))
            + ");\n"
            + cpp.read_text()
        )
        for marker, extras in [
            (
                "// Update counts after loop completes",
                'audit<<"D "<<targetIndexXC<<" "<<parkingSpots<<" "<<discardCount;',
            ),
            (
                "// Preflight the complete move and every capacity constraint",
                'audit<<"P "<<currentTargetIndexXC<<" "<<maxIter<<" "<<usedIndices;',
            ),
        ]:
            if code.count(marker) != 1:
                raise ValueError("source changed")
            code = code.replace(
                marker,
                extras
                + r"""
            audit<<" "<<vertical<<" "<<indexXC<<" "<<requiredAtoms<<" "<<moveList.count;
            for(int j=0;j<usableAtoms[indexXC].size();++j) audit<<" "<<usableAtoms[indexXC].data[j];
            audit<<" |";
            for(int j=0;j<parkingSpotsRemainingAtCurrentIndexXC.size();++j) audit<<" "<<parkingSpotsRemainingAtCurrentIndexXC.data[j];
            audit<<std::endl;
            """
                + marker,
            )
        dest = tmp / cpp.name
        dest.write_text(code)
        (tmp / hpp.name).write_bytes(hpp.read_bytes())
        grid.SORTERS["trace"] = (
            hashlib.sha256(dest.read_bytes()).hexdigest(),
            grid.SORTERS["88131be"][1],
        )
        try:
            computed = grid.simulate(tmp, ap, images, "trace")
        finally:
            del grid.SORTERS["trace"]
        if any(v != original[k] for k, v in computed.items()):
            raise ValueError("different run")
        events = []
        for line in log.read_text().splitlines():
            a, b = line.split("|")
            tag, *v = a.split()
            target, limit, count, vertical, source, required, done, *xs = map(int, v)
            if vertical:
                raise ValueError("unexpected direction")
            events.append(
                dict(
                    kind=tag,
                    target=target,
                    limit=limit,
                    count=count,
                    source=source,
                    required=required,
                    completed=done,
                    available=xs,
                    parking=list(map(int, b.split())),
                )
            )
        return events


def ends(cols, n):
    left = n // 2
    return cols[:left] + cols[len(cols) - (n - left) :]


def discard(cols, n):
    xs = cols.copy()
    removed = []
    for _ in range(n):
        removed.append(xs.pop(0 if xs[0] > 23 - xs[-1] else -1))
    return sorted(removed)


def analyze(original, inner, events):
    reference, _ = grid.compare(original)
    inner_score, _ = grid.compare(dict(original, **inner))
    decisions = []
    active = {}
    author_cols = {}
    action_ids = []
    for e in events:
        s, t, n, limit, required, i, src, pool = (
            e[key]
            for key in (
                "source",
                "target",
                "count",
                "limit",
                "required",
                "completed",
                "available",
                "parking",
            )
        )
        if src != sorted(set(src)) or pool != sorted(set(pool)):
            raise ValueError("unordered")
        if e["kind"] == "D":
            if (
                s in active
                or s != t + 2
                or limit < len(pool)
                or (limit - len(pool)) % 8
                or max(0, len(src) - required - limit) != n
            ):
                raise ValueError("wrong discard threshold")
            if n:
                flag, steps = original["moves"][i]
                if not flag & 1 or steps[0] != [[s], discard(src, n)]:
                    raise ValueError("discard origins")
            active[s] = dict(
                limit=limit, required=required, available=len(src), discard=n, parked=0
            )
        elif e["kind"] == "P":
            if (
                s not in active
                or n != min(limit, len(pool), len(src) - required)
                or n <= 0
            ):
                raise ValueError("wrong parking count")
            flag, steps = original["moves"][i]
            dest = ends(pool, n)
            if flag or steps[0] != [[s], ends(src, n)] or steps[-1] != [[t], dest]:
                raise ValueError("parking mismatch")
            action_ids.append(i + 1)
            active[s]["parked"] += n
            author_cols.setdefault(t, []).extend(dest)
        else:
            raise ValueError("event")
        decisions.append(
            dict(
                kind=e["kind"],
                source=s,
                target=t,
                required=required,
                available=len(src),
                limit=limit,
                used=n,
                completed=i,
            )
        )
    if list(active) != list(range(4, 23)) or len(action_ids) != len(set(action_ids)):
        raise ValueError("event ordering")
    for row in active.values():
        if row["parked"] != min(
            row["limit"], max(0, row["available"] - row["required"])
        ):
            raise ValueError("conservation")
    observed = {
        t: {
            c
            for r, c in grid.occupied(original["executed"])
            if r == t and (c < 4 or c >= 20)
        }
        for t in range(2, 22)
    }
    if any(set(author_cols.get(t, [])) != v for t, v in observed.items()):
        raise ValueError("untracked parking")
    # The mirrored center-first convention is applied cumulatively within a target row.
    # The odd choice swaps the roles of the two margins in the paired lists.
    inner_board = grid.occupied(inner["executed"])
    base = grid.occupied(original["executed"]) - {
        (t, c) for t, v in observed.items() for c in v
    }

    def mirrored(cols):
        return {3 - c if c < 4 else 43 - c for c in cols}

    right = base | {(t, c) for t, v in observed.items() for c in mirrored(v)}
    left = base | {(t, 23 - c) for t, v in observed.items() for c in mirrored(v)}
    if right != inner_board:
        raise ValueError("inner priority changed")
    paper = grid.occupied(original["paper"])
    lower = 0
    rows = []
    for t, v in observed.items():
        want = sorted(c for r, c in paper if r == t and (c < 4 or c >= 20))
        lower += abs(len(v) - len(want))
        rows.append(
            dict(
                row=t,
                paper=want,
                author=sorted(v),
                delta=len(v) - len(want),
                minimum_mismatches=abs(len(v) - len(want)),
                inner_odd_right=sorted(mirrored(v)),
                inner_odd_left=sorted(23 - c for c in mirrored(v)),
            )
        )
    # Relax positions completely. The minimum Hamming distance in each row is
    # attained by retaining a subset or superset of the reference positions.
    fixed_error = len(
        base
        ^ (paper - {(r, c) for r, c in paper if 2 <= r < 22 and (c < 4 or c >= 20)})
    )
    # Freeze the archived order of target rows within each source. Truncate its
    # list after the first cap parking events (counted in atoms, not commands).
    caps = []
    for cap in range(max(r["limit"] for r in active.values()) + 1):
        capacity = {s: cap for s in active}
        by_target = {t: 0 for t in observed}
        for e in decisions:
            if e["kind"] != "P":
                continue
            accepted = min(e["used"], capacity[e["source"]])
            capacity[e["source"]] -= accepted
            by_target[e["target"]] += accepted
        gaps = {
            row["row"]: by_target[row["row"]] - len(row["paper"])
            for row in rows
            if by_target[row["row"]] != len(row["paper"])
        }
        caps.append(
            dict(
                cap=cap,
                remaining=len(base) + sum(by_target.values()),
                minimum_mismatches=fixed_error + sum(map(abs, gaps.values())),
                row_count_gaps=gaps,
            )
        )
    return dict(
        author=reference,
        inner_priority=inner_score,
        inner_left_errors=len(left ^ paper),
        inner_right_errors=len(right ^ paper),
        position_lower_bound=lower + fixed_error,
        active=active,
        decisions=decisions,
        parking_actions=action_ids,
        rows=rows,
        source_cap_with_fixed_order=caps,
        best_cap_error=min(c["minimum_mismatches"] for c in caps),
        paper_reproduced=False,
    )


def main():
    ap = argparse.ArgumentParser()
    for key in ("src", "ap", "images"):
        ap.add_argument("--" + key, type=Path)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    args.output.parent.mkdir(exist_ok=True, parents=True)
    original = json.loads(grid.REFERENCE.read_text())
    if any((args.src, args.ap, args.images)) and not all(
        (args.src, args.ap, args.images)
    ):
        ap.error("supply --src, --ap, --images together")
    if args.src:
        events = trace(args.src, args.ap, args.images, original)
        args.output.with_name("trace.json").write_text(
            json.dumps(events, indent=2) + "\n"
        )
    else:
        events = json.loads((HERE / "trace.json").read_text())

    inner = json.loads(
        (HERE.parent / "atomflow-packets-20261217/inner.json").read_text()
    )
    m = analyze(original, inner, events)
    args.output.write_text(json.dumps(m, indent=2) + "\n")
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, list(m["rows"][0]), lineterminator="\n")
        w.writeheader()
        w.writerows(m["rows"])


if __name__ == "__main__":
    main()
