import argparse, csv, json, math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = Path("results/atommovr-fig5de-20261210/comparison.json")


def pmf(n, p):
    if not 0 <= p <= 1:
        raise ValueError("p")
    return [math.comb(n, k) * p**k * (1 - p) ** (n - k) for k in range(n + 1)]


def joint(p, n=400, t=50):
    if n < 0 or t < 0:
        raise ValueError("n,t")
    w = pmf(n, p)
    return min(
        1.0,
        math.fsum(
            w[m] * math.fsum(math.comb(m, a) * 0.5**m for a in range(t, m - t + 1))
            for m in range(2 * t, n + 1)
        ),
    )


def direct(p, n=400, t=50):
    if not 0 <= p <= 1 or n < 0 or t < 0:
        raise ValueError("parameters")
    if p == 0:
        return float(t == 0)
    terms = []
    for a in range(t, n - t + 1):
        for b in range(t, n - a + 1):
            e = n - a - b
            if p == 1 and e:
                continue
            z = (
                math.lgamma(n + 1)
                - sum(math.lgamma(k + 1) for k in (a, b, e))
                + (a + b) * math.log(p / 2)
            )
            if e:
                z += e * math.log1p(-p)
            terms.append(math.exp(z))
    return min(1.0, math.fsum(terms))


def interval(q, alpha=0.05):
    w = pmf(400, q)

    def quantile(x):
        s = 0.0
        for k, v in enumerate(w):
            s += v
            if s >= x:
                return k
        return 400

    return [quantile(alpha / 2), quantile(1 - alpha / 2)]


def split(a, b, u, v):
    if not 0 <= a <= u <= 400 or not 0 <= b <= v <= 400:
        raise ValueError("counts")
    return dict(
        paper_shortage=400 - u,
        fresh_shortage=400 - v,
        paper_sufficient_failure=u - a,
        fresh_sufficient_failure=v - b,
        paper_conditional=a / u if u else None,
        fresh_conditional=b / v if v else None,
        shortage_pp=(v - u) / 4,
        failure_pp=((u - a) - (v - b)) / 4,
        delta_pp=(b - a) / 4,
    )


def calculate():
    import hashlib

    raw = (ROOT / SRC).read_bytes()
    d = json.loads(raw)
    ps = sorted({r["loading_probability"] for r in d["rows"]})
    assert len(ps) == 17 and len(d["rows"]) == 102
    supply = []
    lookup = {}
    for i, p in enumerate(ps):
        q = joint(p)
        z = direct(p)
        assert abs(q - z) < 2e-12
        counts = []
        for k in ("paper", "fresh"):
            x = 400 * d[k + "_sufficient_rate"][i]
            assert abs(x - round(x)) < 1e-8
            counts.append(round(x))
        u, v = counts
        assert abs(v - 400 * d["initial_supply_rate"][i]) < 1e-8
        s = dict(
            p=p,
            q=q,
            direct=z,
            expected=400 * q,
            range95=interval(q),
            simultaneous95=interval(q, 0.05 / 34),
            paper=u,
            fresh=v,
            delta=v - u,
        )
        supply.append(s)
        lookup[p] = s
    rows = []
    seen = set()
    for r in d["rows"]:
        a, b = r["paper_successes"], r["fresh_successes"]
        p = r["loading_probability"]
        key = (r["algorithm"], r["layout"], p)
        assert key not in seen and r["shots_per_cell"] == 400
        seen.add(key)
        s = lookup[p]
        row = dict(algorithm=key[0], layout=key[1], p=p, paper=a, fresh=b)
        row.update(split(a, b, s["paper"], s["fresh"]))
        assert abs(row["delta_pp"] - row["shortage_pp"] - row["failure_pp"]) < 1e-12
        rows.append(row)
    assert len({k[:2] for k in seen}) == 6
    return dict(input=str(SRC), sha256=hashlib.sha256(raw).hexdigest(), supply=supply, rows=rows)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    dest = p.parse_args().output
    result = calculate()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    with (dest.parent / "comparison.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, list(result["rows"][0]), lineterminator="\n")
        w.writeheader()
        w.writerows(result["rows"])


if __name__ == "__main__":
    main()
