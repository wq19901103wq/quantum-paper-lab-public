#!/usr/bin/env python3
"""Zhang Fig.19 common normalized gain and coherent intensity (stdlib)."""

import argparse, csv, json, math
from dataclasses import replace
from pathlib import Path
import zhang_joint as base
from zhang_teleport import Optics, fidelity, linear, victor_variance

ERR = 0.05329922183
TOL = base.TOL
EPS = 1e-10
LOF, HIF = 10 ** (-ERR / 10), 10 ** (ERR / 10)
B = (
    ("Bob-0.972", True, 0.972),
    ("Bob-0.990", True, 0.990),
    ("Victor-0.972", False, 0.972),
    ("Victor-0.990", False, 0.990),
)
NG, NL = 20000, 2000
FIELDS = "series model power_mw paper calculated delta tolerance passed".split()


def opt(b):
    return replace(Optics(), xi5=1.0, alpha_v=1.0) if b else Optics()


def qat(c, g):
    return c[0] * g * g + c[1] * g + c[2]


def F(s, a, o, g, I=0.0):
    vx, vp = (victor_variance(s, a, o, g, u) for u in "xp")
    if not math.isclose(vx, vp, rel_tol=1e-12, abs_tol=1e-12):
        raise ArithmeticError("x/p mismatch")
    return fidelity(vx, vp) * math.exp(-2 * (g - 1) ** 2 * I / (1 + vx))


def qpoly(s, a, o):
    v0, v1, v2 = (victor_variance(s, a, o, g, "x") for g in (0.0, 1.0, 2.0))
    q0 = 1 + v0
    q2 = 0.5 * (v2 + v0) - v1
    return q2, 1 + v1 - q0 - q2, q0


def roots(a, b, c):
    if abs(a) < 1e-14 * max(1.0, abs(b), abs(c)):
        return [] if abs(b) < 1e-14 else [-c / b]
    d = b * b - 4 * a * c
    if d < 0:
        return []
    s = math.sqrt(d)
    return [(-b - s) / (2 * a), (-b + s) / (2 * a)]


def merge(xs, tol=1e-11):
    out = []
    for l, h in sorted(xs):
        if h < l - tol:
            continue
        if out and l <= out[-1][1] + tol:
            out[-1][1] = max(out[-1][1], h)
        else:
            out.append([l, h])
    return [tuple(x) for x in out]


def q_intervals(c, lo=-math.inf, hi=math.inf):
    a, b, k = c
    cuts = [0.0]
    for t in (lo, hi):
        if math.isfinite(t):
            cuts += [r for r in roots(a, b, k - t) if math.isfinite(r) and r > 1e-13]
    cuts = sorted(cuts)
    u = [cuts[0]]
    for x in cuts[1:]:
        if x - u[-1] > 1e-12:
            u.append(x)
    cuts = u
    ok = lambda v: (
        (not math.isfinite(lo) or v >= lo - EPS)
        and (not math.isfinite(hi) or v <= hi + EPS)
    )
    raw = [
        (l, h)
        for l, h in zip(cuts, cuts[1:])
        if h - l > 1e-13 and ok(qat(c, 0.5 * (l + h)))
    ]
    x = cuts[-1]
    if ok(qat(c, x + max(1.0, abs(x)))):
        raw.append((x, math.inf))
    for p in cuts:
        if ok(qat(c, p)) and not any(l - 1e-9 <= p <= h + 1e-9 for l, h in raw):
            raw.append((p, p))
    return merge(raw)


def inter(xs, ys):
    out = []
    for l1, h1 in xs:
        for l2, h2 in ys:
            l, h = max(l1, l2), min(h1, h2)
            if l <= h + 1e-10:
                if l > h:
                    l = h = 0.5 * (l + h)
                out.append((l, h))
    return merge(out)


def all_inter(xs):
    out = [(0.0, math.inf)]
    for x in xs:
        out = inter(out, x)
    return out


def load():
    d = base.load()
    pairs = {}
    for n, labs in (
        ("square", ("observed_s", "observed_a")),
        ("triangle", ("squeezed", "anti")),
    ):
        m = [{round(x): linear(y) for x, y in d[10, l]} for l in labs]
        pairs[n] = {p: (m[0][p], m[1][p]) for p in m[0]}
    return d, [
        (n, x, y, (1.0, 1.0) if round(x) == 0 else pairs[n][round(x)])
        for n in ("square", "triangle")
        for x, y in d[19, n]
    ]


def comps(pair, xi, o, err):
    if not err or pair == (1.0, 1.0):
        c = qpoly(*base.input_pair(pair, xi), o)
        return c, c
    lo = qpoly(*base.input_pair((pair[0] * LOF, pair[1] * LOF), xi), o)
    hi = qpoly(*base.input_pair((pair[0] * HIF, pair[1] * HIF), xi), o)
    return lo, hi


def allowed(clo, chi, y, err):
    L, U = 2 / (y + TOL), 2 / (y - TOL)
    if not err:
        return q_intervals(clo, L, U)
    return inter(q_intervals(chi, L), q_intervals(clo, hi=U))


def has(iv, g):
    return any(l - 2e-9 <= g <= h + 2e-9 for l, h in iv)


def jiv(iv):
    return [[l, None if math.isinf(h) else h] for l, h in iv]


def best_g(pts):
    cuts = {0.0}
    for p in pts:
        for l, h in p["allowed"]:
            cuts.add(l)
            if math.isfinite(h):
                cuts.add(h)
    cuts = sorted(cuts)
    pieces = [(c, c, c) for c in cuts] + [
        (l, h, 0.5 * (l + h)) for l, h in zip(cuts, cuts[1:]) if h - l > 1e-11
    ]
    pieces.append((cuts[-1], math.inf, cuts[-1] + max(1.0, abs(cuts[-1]))))
    data = [
        (l, h, [i for i, p in enumerate(pts) if has(p["allowed"], g)])
        for l, h, g in pieces
    ]
    mx = max(len(a) for _, _, a in data)
    regs = merge([(l, h) for l, h, a in data if len(a) == mx], 1e-8)
    fin = [(l, h) for l, h in regs if math.isfinite(h)]
    if fin:
        z = max(fin, key=lambda q: (q[1] - q[0], -q[0]))
        g = 0.5 * (z[0] + z[1])
    else:
        g = regs[0][0] if regs else 0.0
    act = [p["key"] for p in pts if has(p["allowed"], g)]
    common = all_inter([p["allowed"] for p in pts])
    return dict(
        g_common=jiv(common),
        feasible_all=bool(common),
        best_count=len(act),
        min_incompatible=len(pts) - len(act),
        best_regions=jiv(regs),
        witness_g=g,
        verified_count=len(act),
        incompatible=[p["key"] for p in pts if p["key"] not in act],
        points=[{"key": p["key"], "allowed_g": jiv(p["allowed"])} for p in pts],
    )


def k_bounds(qlo, qhi, y):
    # k=q log(2/(F q)). The lower envelope is concave before clipping,
    # and the upper envelope can attain its maximum at q=U/e.
    L, U = 2 / (y + TOL), 2 / (y - TOL)
    if qlo <= 0 or qhi <= 0 or qlo > U + EPS:
        return None
    peak = max(qlo, min(qhi, U / math.e))
    hi = peak * math.log(U / peak)
    lo = min(q * math.log(L / q) for q in (qlo, qhi))
    return None if lo > hi + EPS else (max(0.0, lo), max(0.0, hi))


def kiv(clo, chi, y, g):
    interval = k_bounds(qat(clo, g), qat(chi, g), y)
    if g == 1:
        return (0.0, 0.0) if interval and interval[0] == 0 else None
    return interval


def exclude_joint(pts, limit=50000):
    # At P=0 the noise term alone excludes all g>=2, even with k=0.
    zero = next(p for p in pts if p["key"].endswith("@0"))
    c = zero["clo"]
    if c[0] <= 0 or 4 * c[0] + c[1] <= 0 or 2 / qat(c, 2) >= zero["paper"] - TOL - EPS:
        raise ArithmeticError("unbounded gain search")
    stack = [(0.0, 2.0)]
    visited = 0
    while stack and visited < limit:
        a, b = stack.pop()
        visited += 1
        low, high = 0.0, math.inf
        for p in pts:
            c = p["clo"]
            if c != p["chi"] or c[0] <= 0:
                raise ValueError("center inputs required")
            vertex = max(a, min(b, -c[1] / (2 * c[0])))
            qlo = qat(c, vertex) - EPS
            qhi = max(qat(c, a), qat(c, b)) + EPS
            if qlo <= 0:
                raise ArithmeticError("non-positive Q")
            k = k_bounds(qlo, qhi, p["paper"])
            if k is None:
                break
            low, high = max(low, k[0] - EPS), min(high, k[1] + EPS)
            if low > high:
                break
        else:
            mid = (a + b) / 2
            if mid == a or mid == b:
                stack.append((a, b))
                break
            stack.extend([(a, mid), (mid, b)])
    return dict(visited=visited, pending=len(stack), excluded=not stack)


def max_overlap(ivs):
    ev = []
    for lo, hi, i in ivs:
        ev += [(lo, 0, i), (hi, 1, i)]
    ev.sort()
    active = set()
    best = (0, 0.0, 0.0, 0.0, [])
    k = 0
    while k < len(ev):
        x = ev[k][0]
        while k < len(ev) and ev[k][0] == x and ev[k][1] == 0:
            active.add(ev[k][2])
            k += 1
        if active:
            lo = max(ivs[i][0] for i in active)
            hi = min(ivs[i][1] for i in active)
            if len(active) > best[0] or (len(active) == best[0] and hi - lo > best[1]):
                best = (len(active), hi - lo, lo, hi, sorted(active))
        while k < len(ev) and ev[k][0] == x and ev[k][1] == 1:
            active.discard(ev[k][2])
            k += 1
    return best


def joint(pts):
    gmax = max(
        [
            r
            for p in pts
            for r in roots(
                p["clo"][0], p["clo"][1], p["clo"][2] - 2 / (p["paper"] - TOL)
            )
            if r > 0
        ]
        or [1.0]
    )
    step = gmax / NG

    def at(g):
        ivs = []
        for p in pts:
            r = kiv(p["clo"], p["chi"], p["paper"], g)
            if r:
                ivs.append((r[0], r[1], len(ivs)))
        gap = (
            min(x[1] for x in ivs) - max(x[0] for x in ivs)
            if len(ivs) == len(pts)
            else -math.inf
        )
        return max_overlap(ivs), gap

    best = (0, 0.0, 0.0, 0.0, [])
    bg = gapbest = -math.inf
    gg = 0.0
    for j in range(NG + 1):
        g = j * step
        res, gp = at(g)
        if res[0] > best[0] or (res[0] == best[0] and res[1] > best[1]):
            best, bg = res, g
        if gp > gapbest:
            gapbest, gg = gp, g
    for c in (bg, gg if gapbest > -math.inf else bg):
        for j in range(-NL, NL + 1):
            g = min(gmax, max(0.0, c + j * step / NL))
            res, gp = at(g)
            if res[0] > best[0] or (res[0] == best[0] and res[1] > best[1]):
                best, bg = res, g
            if gp > gapbest:
                gapbest, gg = gp, g
    _, _, klo, khi, _ = best
    g = bg
    k = 0.5 * (klo + khi)
    den = 2 * (g - 1) ** 2
    I = k / den if abs(g - 1) > 1e-12 else None
    ok = []
    for p in pts:
        qlo, qhi = qat(p["clo"], g), qat(p["chi"], g)
        qs = [qlo, qhi] + ([k] if qlo < k < qhi else [])
        fs = [2 / q * math.exp(-k / q) for q in qs]
        if min(fs) <= p["paper"] + TOL + 1e-9 and max(fs) >= p["paper"] - TOL - 1e-9:
            ok.append(p["key"])
    return {
        "feasible_all": len(ok) == len(pts),
        "max_full_gap": None if gapbest == -math.inf else gapbest,
        "max_gap_g": None if gapbest == -math.inf else gg,
        "best_count": len(ok),
        "min_incompatible": len(pts) - len(ok),
        "witness_g": g,
        "witness_I": I,
        "witness_I_interval": (
            [klo / den, khi / den] if I is not None else [None, None]
        ),
        "verified_count": len(ok),
        "incompatible": [p["key"] for p in pts if p["key"] not in ok],
    }


def calculate():
    d, recs = load()
    rows = []
    ov = {}
    for n, x, y, pair in recs:
        for lab, bob, xi in B:
            o = opt(bob)
            s, a = base.input_pair(pair, xi)
            f = F(s, a, o, 1.0)
            rows.append(
                dict(
                    series=n,
                    model=lab,
                    power_mw=x,
                    paper=y,
                    calculated=f,
                    delta=f - y,
                    tolerance=TOL,
                    passed=abs(f - y) <= TOL,
                )
            )
            if round(x):
                clo, chi = comps(pair, xi, o, True)
                good = (
                    2 / qat(chi, 1.0) <= y + TOL + EPS
                    and 2 / qat(clo, 1.0) >= y - TOL - EPS
                )
                q, t = ov.get((n, lab), (0, 0))
                ov[n, lab] = (q + good, t + 1)
    meas = {round(x): linear(y) for x, y in d[18, "victor"]}
    for x, y in d[19, "circle"]:
        f = fidelity(meas[round(x)], meas[round(x)])
        rows.append(
            dict(
                series="circle",
                model="offline",
                power_mw=x,
                paper=y,
                calculated=f,
                delta=f - y,
                tolerance=TOL,
                passed=abs(f - y) <= TOL,
            )
        )
    sums = []
    for n in ("square", "triangle"):
        for lab, bob, xi in B:
            grp = [r for r in rows if r["series"] == n and r["model"] == lab]
            q, t = ov[n, lab]
            sums.append(
                dict(
                    series=n,
                    model=lab,
                    passed=sum(r["passed"] for r in grp),
                    total=7,
                    max_abs_delta=max(abs(r["delta"]) for r in grp),
                    interval_overlaps_paper=q,
                    interval_total=t,
                )
            )
    grp = [r for r in rows if r["series"] == "circle"]
    sums.append(
        dict(
            series="circle",
            model="offline",
            passed=sum(r["passed"] for r in grp),
            total=6,
            max_abs_delta=max(abs(r["delta"]) for r in grp),
        )
    )
    vac = {"center": {}, "fig10_error": {}}
    joi = {"center": {}, "fig10_error": {}}
    for mode, err in (("center", False), ("fig10_error", True)):
        for lab, bob, xi in B:
            o = opt(bob)
            pts = []
            for n, x, y, pair in recs:
                clo, chi = comps(pair, xi, o, err)
                pts.append(
                    dict(
                        key=f"{n}@{round(x)}",
                        clo=clo,
                        chi=chi,
                        paper=y,
                        allowed=allowed(clo, chi, y, err),
                    )
                )
            vac[mode][lab] = best_g(pts)
            joi[mode][lab] = joint(pts)
            if not err:
                joi[mode][lab]["gain_boxes"] = exclude_joint(pts)
    return {
        "source": "https://arxiv.org/pdf/quant-ph/0207076v1",
        "doi": "10.1103/PhysRevA.67.033802",
        "input_sha256": base.DIGEST,
        "tolerance": TOL,
        "fig10_error_db": ERR,
        "model": {
            "fidelity": "F=2/(1+V(g))*exp[-2/(1+V(g))*(g-1)^2*I]",
            "I": "|beta_in|^2 common to all points; beta_out=g*beta_in",
            "gain": "x=p same g; g=1 mean matched; paper requires g=1",
        },
        "baseline": sums,
        "gain_vacuum_input": vac,
        "common_intensity": joi,
        "budget": {
            "training_steps": 0,
            "intensity_global_grid": NG,
            "intensity_local_grid": NL,
            "gain_intervals": "analytic",
        },
        "paper_reproduced": False,
        "scope": (
            "Fig.19 only; four baselines separate; center and Fig.10 "
            "+/-0.05329922183 dB inputs separate; original tolerance; "
            "no cross-plane splicing"
        ),
        "limitations": [
            "Original paper requires g=1; varying g or I is diagnostic only",
            "Fig.10 +/- input feasibility is sensitivity, not acceptance",
            "No raw arrays or confirmed author-specific code",
            "I scan is deterministic numerical search, not interval proof",
            "Large common I values are algebraic witnesses, not measured data",
        ],
    }, rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True)
    a = ap.parse_args()
    m, rows = calculate()
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(
        json.dumps(m, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    with a.output.with_name("comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(
        json.dumps(
            {
                "center_min_incompatible": [
                    m["gain_vacuum_input"]["center"][x]["min_incompatible"]
                    for x, _, _ in B
                ],
                "error_feasible": [
                    m["gain_vacuum_input"]["fig10_error"][x]["feasible_all"]
                    for x, _, _ in B
                ],
                "joint_center_best": [
                    m["common_intensity"]["center"][x]["best_count"] for x, _, _ in B
                ],
                "joint_error_feasible": [
                    m["common_intensity"]["fig10_error"][x]["feasible_all"]
                    for x, _, _ in B
                ],
            }
        )
    )


if __name__ == "__main__":
    main()
