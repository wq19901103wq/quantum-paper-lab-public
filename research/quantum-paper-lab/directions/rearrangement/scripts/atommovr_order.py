"""Offline Fig.3 algorithm order; Python standard library only."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import random
import statistics
import zipfile

ROOT = Path(__file__).resolve().parents[1]
N = [49, 81, 144, 225, 324, 441]
METHODS = ["Hungarian", "ParHungarian", "BalanceCompact"]
FRESH = ROOT / "results/atommovr-fig3-20261210"
AUTHOR = ROOT / "results/atommovr-fig3-author-20261210"
SEED, REPS = 20261216, 2000


def fit(x, y):
    """Profile the weighted nonlinear objective; covariance scaled by RSS/(n-2)."""
    if len(x) < 3 or len(x) != len(y) or min(y) <= 0:
        raise ValueError("Need >=3 positive points")
    logs = [math.log(v) for v in x]

    def profile(b):
        # Scale around central x to avoid ill-conditioned prefactors.
        z = [math.exp(b * (v - logs[0])) / t for v, t in zip(logs, y)]
        a = sum(z) / sum(v * v for v in z)
        return sum((a * v - 1) ** 2 for v in z), a

    lo, hi = -4.0, 4.0
    ratio = (math.sqrt(5) - 1) / 2
    u, v = hi - ratio * (hi - lo), lo + ratio * (hi - lo)
    fu, fv = profile(u)[0], profile(v)[0]
    for _ in range(65):
        if fu < fv:
            hi, v, fv = v, u, fu
            u = hi - ratio * (hi - lo)
            fu = profile(u)[0]
        else:
            lo, u, fu = u, v, fv
            v = lo + ratio * (hi - lo)
            fv = profile(v)[0]
    b = (lo + hi) / 2
    rss, a = profile(b)
    q = [a * math.exp(b * (l - logs[0])) / t for l, t in zip(logs, y)]
    s0 = sum(t * t for t in q)
    s1 = sum(t * t * l for t, l in zip(q, logs))
    s2 = sum(t * t * l * l for t, l in zip(q, logs))
    se = math.sqrt(max(0.0, rss / (len(x) - 2) * s0 / (s0 * s2 - s1 * s1)))
    return dict(b=b, se=se, c=a / math.exp(b * logs[0]), rss=100 * rss)


def load():
    data = []
    with zipfile.ZipFile(FRESH / "shots.zip") as z:
        by_base = {Path(p).name: p for p in z.namelist() if p.endswith(".json")}
        for m in METHODS:
            scales = []
            for i in range(6):
                shots = []
                for start in range(0, 100, 10):
                    shots.extend(
                        json.loads(z.read(by_base[f"{m}-{i}-{start:02}.json"]))
                    )
                assert [s["shot"] for s in shots] == list(range(100))
                assert all(
                    s["success"]
                    and s["fill"] == 1
                    and math.isfinite(s["time_ms"])
                    and s["time_ms"] > 0
                    for s in shots
                )
                scales.append([s["time_ms"] for s in shots])
            data.append(scales)
    return data


def percentile(a, p):
    a = sorted(a)
    pos = (len(a) - 1) * p
    i = int(pos)
    return a[i] + (a[min(i + 1, len(a) - 1)] - a[i]) * (pos - i)


def interval(a):
    return [percentile(a, 0.025), percentile(a, 0.975)]


def summarize(draws):
    return dict(
        b_ci95=[interval([d[j] for d in draws]) for j in range(3)],
        gap_ci95=[interval([d[j] - d[j + 1] for d in draws]) for j in range(2)],
        order_fraction=sum(d[0] > d[1] > d[2] for d in draws) / len(draws),
    )


def analyze(reps=REPS):
    data = load()
    means = [[statistics.mean(v) for v in scales] for scales in data]
    run = json.loads((FRESH / "run.json").read_text())
    if (run["config"]["shots"], run["config"]["block"], run["config"]["seed"]) != (
        100,
        10,
        20261210,
    ):
        raise ValueError("unexpected original budget or seed")
    assert run["status"] == "passed" and run["completed_heuristic_trials"] == 1800
    assert (
        run["config"]["script_sha256"]
        == hashlib.sha256(
            (ROOT / "scripts/run_atommovr_fig3.py").read_bytes()
        ).hexdigest()
    )
    old = json.loads((FRESH / "metrics.json").read_text())
    ref = json.loads((AUTHOR / "metrics.json").read_text())
    rows = []
    for i, n in enumerate(N):
        for j, m in enumerate(METHODS):
            before = next(
                r for r in old["rows"] if r["method"] == m and r["axis_n"] == n
            )
            assert before["actual_n"] == n and before["n_samples"] == 100
            y, paper = means[j][i], ref["paper_times_ms"][m][i]
            assert abs(y - before["mean_ms"]) <= 1e-9
            assert abs(ref["svg_times_ms"][m][i] / paper - 1) <= 1e-4
            rows.append(
                dict(
                    n=n,
                    method=m,
                    count=100,
                    paper_ms=paper,
                    mean_ms=y,
                    delta_ms=y - paper,
                    delta_percent=100 * (y / paper - 1),
                )
            )
    fits = [fit(N, y) for y in means]
    for m, f in zip(METHODS, fits):
        prior = next(v for v in old["fits"] if v["method"] == m)
        assert abs(f["b"] - prior["exponent"]) < 1e-5
        f.update(
            paper=ref["exponent"][m],
            paper_se=ref["exponent_error"][m],
            delta=f["b"] - ref["exponent"][m],
        )
    sensitivity = []
    for drop in [None] + list(range(6)):
        use = [i for i in range(6) if i != drop]
        fs = [fit([N[i] for i in use], [y[i] for i in use]) for y in means]
        sensitivity.append(
            dict(
                drop=None if drop is None else N[drop], b=[f["b"] for f in fs], draws=[]
            )
        )
    rng = random.Random(SEED)
    independent, time_order = [], 0
    for _ in range(reps):
        ids = [rng.randrange(100) for _ in range(100)]
        sampled = [
            [statistics.mean(v[k] for k in ids) for v in scales] for scales in data
        ]
        time_order += all(
            sampled[0][i] > sampled[1][i] > sampled[2][i] for i in range(6)
        )
        for s in sensitivity:
            use = [i for i in range(6) if N[i] != s["drop"]]
            s["draws"].append(
                [fit([N[i] for i in use], [y[i] for i in use])["b"] for y in sampled]
            )
        # Sensitivity only: break cross-size pool dependence, retain algorithm pairing.
        by_size = [[rng.randrange(100) for _ in range(100)] for i in range(6)]
        independent.append(
            [
                fit(
                    N,
                    [
                        statistics.mean(data[j][i][k] for k in by_size[i])
                        for i in range(6)
                    ],
                )["b"]
                for j in range(3)
            ]
        )
    for s in sensitivity:
        s.update(summarize(s.pop("draws")))
    hashes = {
        str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in [
            FRESH / "shots.zip",
            FRESH / "metrics.json",
            AUTHOR / "metrics.json",
            ROOT / "scripts/run_atommovr_fig3.py",
            ROOT / "scripts/compare_atommovr_fig3.py",
        ]
    }
    return dict(
        scope="offline_existing_simulations",
        new_simulation_shots=0,
        methods=METHODS,
        shots=1800,
        seed=SEED,
        bootstrap_reps=reps,
        fits=fits,
        paired=sensitivity,
        size_independent=summarize(independent),
        all_sizes_time_order_fraction=time_order / reps,
        robust=all(
            s["order_fraction"] >= 0.95 and all(g[0] > 0 for g in s["gap_ci95"])
            for s in sensitivity
        ),
        # Commands may include machine-specific launch paths. Retain only the shared setup.
        original_run_config=run["config"],
        inputs_sha256=hashes,
    ), rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result, rows = analyze()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
