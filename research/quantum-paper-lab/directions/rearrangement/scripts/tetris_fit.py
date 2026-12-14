import argparse, csv, itertools, json, math, hashlib
from pathlib import Path


def fit(x, y):
    s = max(x)

    def at(b):
        z = [(v / s) ** b for v in x]
        u = sum(z) / len(z)
        v = sum(y) / len(y)
        a = max(
            0,
            sum((t - u) * (q - v) for t, q in zip(z, y)) / sum((t - u) ** 2 for t in z),
        )
        c = v - a * u
        r = [q - c - a * t for t, q in zip(z, y)]
        return sum(t * t for t in r), a, c, max(map(abs, r))

    grid = [0.1 + i * 0.01 for i in range(391)]
    candidates = [(0.1, at(0.1)), (4.0, at(4.0))]
    for i in range(1, 390):
        if at(grid[i])[0] <= min(at(grid[i - 1])[0], at(grid[i + 1])[0]):
            l, h = grid[i - 1], grid[i + 1]
            for _ in range(70):
                p, q = l + (h - l) / 3, h - (h - l) / 3
                if at(p)[0] < at(q)[0]:
                    h = q
                else:
                    l = p
            b = (l + h) / 2
            candidates.append((b, at(b)))
    b, (e, a, c, d) = min(candidates, key=lambda t: t[1][0])
    return dict(scale=s, b=b, a=a, c=c, sse=e, error=d)


def value(x, p):
    return p["c"] + p["a"] * (x / p["scale"]) ** p["b"]


def changes(s):
    s = [t for t in s if t]
    return sum(a != b for a, b in zip(s, s[1:]))


def diagnose(x, r, b, tol=0):
    if b == 0 or min(x) <= 0 or sorted(set(x)) != list(x):
        raise ValueError("domain")
    opts = [
        [s for s in (-1, 1) if (v - tol < 0 if s < 0 else v + tol > 0)] or [0]
        for v in r
    ]
    ks = [changes(s) for s in itertools.product(*opts)]
    k = changes([1 if v > 0 else -1 if v < 0 else 0 for v in r])
    return dict(
        changes=k,
        min_changes=min(ks),
        max_changes=max(ks),
        status="zero_residual"
        if not any(r)
        else "excluded"
        if max(ks) < 3
        else "stationary_feasible"
        if min(ks) >= 3
        else "unknown",
    )


def moments(x, r, b, w):
    z = [(v / max(x)) ** b for v in x]
    return [
        sum(a * q * t for a, q, t in zip(w, r, v))
        for v in [[1] * len(x), z, [t * math.log(v / max(x)) for v, t in zip(x, z)]]
    ]


def run(out, root=None):
    root = Path(root) if root else Path(__file__).resolve().parents[1]
    base = root / "results/tetris-fig3-20261211"
    names = ["fit-loading", "metrics", "surplus"]
    raw = [(base / (n + ".json")).read_bytes() for n in names]
    old, data, surplus = map(json.loads, raw)
    h = hashlib.sha256(raw[1]).hexdigest()
    if h != old["baseline_sha256"] or h != surplus["baseline_sha256"]:
        raise ValueError("hash")
    result = {
        "inputs": {
            n + ".json": hashlib.sha256(v).hexdigest() for n, v in zip(names, raw)
        },
        "groups": {},
    }
    table = []
    for g, info in old["groups"].items():
        rows = [r for r in data["rows"] if r["group"] == g]
        x = [r["N"] for r in rows]
        p = [r["paper_mean"] for r in rows]
        y = [r["mean"] for r in rows]
        if g == "compact":
            if x != [r["N"] for r in surplus["rows"]]:
                raise ValueError("grid")
            y = [r["variant_mean"] for r in surplus["rows"]]
        dashed = fit(*zip(*info["dashed_vertices"]))
        r = [v - value(n, dashed) for n, v in zip(x, p)]
        fp, fl = fit(x, p), fit(x, y)
        result["groups"][g] = dict(
            paper=fp,
            local=fl,
            delta_b=fl["b"] - fp["b"],
            dashed=dashed,
            original_local=fit(x, [v["mean"] for v in rows]),
            sensitivity=[
                dict(tolerance=t, **diagnose(x, r, dashed["b"], t))
                for t in [0, 0.05, 0.05 + dashed["error"]]
            ],
            sd_moments=moments(
                x, r, dashed["b"], [1 / v["paper_sd"] ** 2 for v in rows]
            ),
        )
        for n, pv, yv, rv, row in zip(x, p, y, r, rows):
            table.append(
                dict(
                    group=g,
                    N=n,
                    paper=pv,
                    paper_sd=row["paper_sd"],
                    local=yv,
                    difference=yv - pv,
                    dashed=pv - rv,
                    residual=rv,
                )
            )
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    with out.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, lineterminator="\n", fieldnames=list(table[0]))
        w.writeheader()
        w.writerows(table)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output", required=True)
    run(p.parse_args().output)
