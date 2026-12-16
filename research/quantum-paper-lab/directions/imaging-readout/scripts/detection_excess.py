"""Residual tolerance test for Winklmann variance figures (standard library)."""

from __future__ import annotations
import argparse, csv, hashlib, itertools, json, math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "results/detection-aperture-20261216/comparison.csv"
EXPECTED = {
    "gn81": 10,
    "gn_paper": 10,
    "roi2": 6,
    "roi": 6,
    "wiener3": 7,
    "wiener10": 7,
    "wiener35": 7,
}
TIMES_MS = (5, 10, 15, 20, 25, 30, 35, 40, 50, 60, 70, 80)
KINDS = ("empty", "occupied")
MODELS = ("a", "a+bt", "a+bt+ct2")
SLACK = 1e-12


def number(x):
    if not math.isfinite(x):
        raise ValueError("non-finite result")
    x = float(f"{x:.8g}")
    return 0.0 if x == 0 else x


def load_input(path):
    raw = path.read_bytes()
    rows = list(csv.DictReader(raw.decode("utf-8").splitlines()))
    pts = defaultdict(lambda: defaultdict(dict))
    meta = defaultdict(lambda: {"fig": set(), "h": set(), "w": defaultdict(int)})
    for line, r in enumerate(rows, 2):
        method, kind = r["method"].strip(), r["kind"].strip()
        if method not in EXPECTED or kind not in KINDS:
            raise ValueError(f"line {line}: bad method/kind")
        fig, ms = int(r["figure"]), int(r["ms"])
        v = {k: float(r[k]) for k in ("source", "simulated", "delta", "tolerance")}
        if any(not math.isfinite(x) for x in v.values()) or v["tolerance"] <= 0:
            raise ValueError(f"line {line}: bad number")
        if abs((v["simulated"] - v["source"]) - v["delta"]) > 1e-8:
            raise ValueError(f"line {line}: delta mismatch")
        if (kind, ms) in pts[method]:
            raise ValueError("duplicate point")
        pts[method][kind, ms] = v
        meta[method]["fig"].add(fig)
        meta[method]["h"].add(v["tolerance"])
        meta[method]["w"][kind] += int(r["within"])
    if set(pts) != set(EXPECTED) or len(rows) != 168:
        raise ValueError("expected seven methods and 168 rows")
    out = {}
    for method, fig in EXPECTED.items():
        meta_m = meta[method]
        if (
            meta_m["fig"] != {fig}
            or len(meta_m["h"]) != 1
            or len(pts[method]) != 24
            or any((k, ms) not in pts[method] for k in KINDS for ms in TIMES_MS)
        ):
            raise ValueError(f"incomplete group {method}")
        out[method] = {
            "figure": fig,
            "tolerance": next(iter(meta_m["h"])),
            "points": pts[method],
            "within": dict(meta_m["w"]),
        }
    return out, len(rows), hashlib.sha256(raw).hexdigest()


def midrange(v):
    lo, hi = min(v), max(v)
    return 0.5 * (lo + hi), 0.5 * (hi - lo)


def limit_ids(ids, v, lo, hi):
    span = max(hi - lo, 1e-15)
    out = []
    for target in (lo, hi):
        got = 0
        for i, x in enumerate(v):
            if abs(x - target) <= 1e-9 * span and ids[i] not in out:
                out.append(ids[i])
                got += 1
                if got == 2:
                    break
    return out


def solve_joint(g):
    h = g["tolerance"]
    ids, y, q, s = [], [], [], []
    for kind in KINDS:
        for ms in TIMES_MS:
            ids.append(f"{kind}@{ms}")
            y.append(g["points"][kind, ms]["delta"] / h)
            q.append(ms / h if kind == "occupied" else 0.0)
            s.append(ms * ms / h if kind == "occupied" else 0.0)
    out = {}
    for model in MODELS:
        if model == "a":
            cand = [(0.0, 0.0)]
        elif model == "a+bt":
            cand = [(0.0, 0.0)]
            for i, j in itertools.combinations(range(len(y)), 2):
                dq = q[i] - q[j]
                if abs(dq) > 1e-12:
                    cand.append(((y[i] - y[j]) / dq, 0.0))
        else:
            eqs = []
            for i, j in itertools.combinations(range(len(y)), 2):
                dq, ds = q[i] - q[j], s[i] - s[j]
                if abs(dq) + abs(ds) > 1e-12:
                    eqs.append((dq, ds, y[i] - y[j]))
            cand = [(0.0, 0.0)]
            for (a1, b1, c1), (a2, b2, c2) in itertools.combinations(eqs, 2):
                det = a1 * b2 - b1 * a2
                if abs(det) > 1e-12 * max(abs(a1 * b2), abs(b1 * a2), 1e-30):
                    cand.append(((c1 * b2 - b1 * c2) / det, (a1 * c2 - c1 * a2) / det))
        best = None
        for B, C in cand:
            v = [y[i] - B * q[i] - C * s[i] for i in range(len(y))]
            w, m = midrange(v)
            if best is None or m < best[0]:
                best = (m, w, B, C, v)
        m, w, B, C, v = best
        rec = {
            "m": number(m),
            "ok": m <= 1.0 + SLACK,
            "a": number(w * h),
            "lim": limit_ids(ids, v, min(v), max(v)),
        }
        if model != "a":
            rec["b"] = number(B * 1000.0)
        if model == "a+bt+ct2":
            rec["c"] = number(C * 1e6)
        out[model] = rec
    return out


def solve_empty(g):
    h = g["tolerance"]
    ids = [f"empty@{ms}" for ms in TIMES_MS]
    y = [g["points"]["empty", ms]["delta"] / h for ms in TIMES_MS]
    w, m = midrange(y)
    return {
        "m": number(m),
        "ok": m <= 1.0 + SLACK,
        "a": number(w * h),
        "lim": limit_ids(ids, y, min(y), max(y)),
    }


def det3(a, b, c):
    return (
        a[0] * (b[1] * c[2] - b[2] * c[1])
        - a[1] * (b[0] * c[2] - b[2] * c[0])
        + a[2] * (b[0] * c[1] - b[1] * c[0])
    )


def origin_minimax(q, s, y):
    ids = [f"occ@{ms}" for ms in TIMES_MS]
    if s is None:
        cand = [0.0] + [a / b for a, b in zip(y, q) if abs(b) > 1e-12]
        for i, j in itertools.combinations(range(len(y)), 2):
            if abs(q[i] - q[j]) > 1e-12:
                cand.append((y[i] - y[j]) / (q[i] - q[j]))
            if abs(q[i] + q[j]) > 1e-12:
                cand.append((y[i] + y[j]) / (q[i] + q[j]))
        vals = [
            (max(abs(y[i] - B * q[i]) for i in range(len(y))), B, 0.0) for B in cand
        ]
        m, B, _ = min(vals)
        resid = [abs(y[i] - B * q[i]) for i in range(len(y))]
        return {
            "m": number(m),
            "b": number(B * 1000.0),
            "lim": [ids[max(range(len(y)), key=lambda i: resid[i])]],
        }
    cand = [(0.0, 0.0)]
    for i, j in itertools.combinations(range(len(y)), 2):
        det = q[i] * s[j] - q[j] * s[i]
        if abs(det) > 1e-12 * max(abs(q[i] * s[j]), abs(q[j] * s[i]), 1e-30):
            cand.append(
                ((y[i] * s[j] - y[j] * s[i]) / det, (q[i] * y[j] - q[j] * y[i]) / det)
            )
    signed = [(i, sg) for i in range(len(y)) for sg in (1.0, -1.0)]
    for (i, si), (j, sj), (k, sk) in itertools.combinations(signed, 3):
        rows = ([q[i], s[i], si], [q[j], s[j], sj], [q[k], s[k], sk])
        rhs = (y[i], y[j], y[k])
        det = det3(*rows)
        if abs(det) <= 1e-12:
            continue
        cb = (
            (rhs[0], rows[0][1], rows[0][2]),
            (rhs[1], rows[1][1], rows[1][2]),
            (rhs[2], rows[2][1], rows[2][2]),
        )
        cc = (
            (rows[0][0], rhs[0], rows[0][2]),
            (rows[1][0], rhs[1], rows[1][2]),
            (rows[2][0], rhs[2], rows[2][2]),
        )
        cand.append((det3(*cb) / det, det3(*cc) / det))
    vals = [
        (max(abs(y[i] - B * q[i] - C * s[i]) for i in range(len(y))), B, C)
        for B, C in cand
    ]
    m, B, C = min(vals)
    resid = [abs(y[i] - B * q[i] - C * s[i]) for i in range(len(y))]
    return {
        "m": number(m),
        "b": number(B * 1000.0),
        "c": number(C * 1e6),
        "lim": [ids[max(range(len(y)), key=lambda i: resid[i])]],
    }


def solve_difference(g):
    h = g["tolerance"]
    q = [ms / (2.0 * h) for ms in TIMES_MS]
    s = [ms * ms / (2.0 * h) for ms in TIMES_MS]
    y = [
        (g["points"]["occupied", ms]["delta"] - g["points"]["empty", ms]["delta"])
        / (2.0 * h)
        for ms in TIMES_MS
    ]
    zero = max(abs(v) for v in y)
    return {
        "tol": "2*h",
        "zero": {"m": number(zero)},
        "bt": origin_minimax(q, None, y),
        "bt2": origin_minimax(q, s, y),
    }


def build(data):
    methods = {}
    for method in EXPECTED:
        g = data[method]
        methods[method] = {
            "fig": g["figure"],
            "h": number(g["tolerance"]),
            "ew": g["within"]["empty"],
            "ow": g["within"]["occupied"],
            "empty": solve_empty(g),
            "models": solve_joint(g),
            "diff": solve_difference(g),
        }
    counts = {m: sum(v["models"][m]["ok"] for v in methods.values()) for m in MODELS}
    masked = [
        n
        for n, v in methods.items()
        if not v["empty"]["ok"] and v["diff"]["bt2"]["m"] <= 1.0 + SLACK
    ]
    summary = {
        "methods": len(methods),
        "within_models": counts,
        "empty_ok": sum(v["empty"]["ok"] for v in methods.values()),
        "empty_fail_diff_bt2_ok": masked,
    }
    return methods, summary


def csv_rows(methods):
    rows = []
    for method, rec in methods.items():
        dmap = {"a": "zero", "a+bt": "bt", "a+bt+ct2": "bt2"}
        for model in MODELS:
            mrec = rec["models"][model]
            rows.append(
                {
                    "figure": rec["fig"],
                    "method": method,
                    "model": model,
                    "m": f"{mrec['m']:.8g}",
                    "ok": int(mrec["ok"]),
                    "witness_a": f"{mrec['a']:.8g}",
                    "witness_b_s": f"{mrec['b']:.8g}" if "b" in mrec else "",
                    "witness_c_s": f"{mrec['c']:.8g}" if "c" in mrec else "",
                    "limiting": ";".join(mrec["lim"]),
                    "empty_m": f"{rec['empty']['m']:.8g}",
                    "diff_m": f"{rec['diff'][dmap[model]]['m']:.8g}",
                }
            )
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--output",
        type=Path,
        default=ROOT / "results/detection-excess-20261216/metrics.json",
    )
    args = ap.parse_args()
    data, nrows, digest = load_input(INPUT)
    methods, summary = build(data)
    metrics = {
        "input": {
            "path": "results/detection-aperture-20261216/comparison.csv",
            "sha256": digest,
            "rows": nrows,
        },
        "units": "variance pe^2; t seconds for a,b,c (b=pe^2/s, c=pe^2/s^2); "
        "h original half-line width; diff tol=2*h",
        "legend": "m=min tolerance multiplier; ok=m<=1; lim=limiting points; "
        "ew/ow=within-original counts from input",
        "models": {
            "a": "empty a; occupied a",
            "a+bt": "empty a; occupied a+b*t",
            "a+bt+ct2": "empty a; occupied a+b*t+c*t^2",
        },
        "methods": methods,
        "summary": summary,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(metrics, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    rows = csv_rows(methods)
    with (args.output.parent / "comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
