"""Conditional h/v click probabilities, Duan & Kimble (2003) Eqs. (5)-(6).

N distinct pulses each emit one photon; uniform lossless collective coupling.
A click record applies collective raising operators on the symmetric subspace,
and Born normalization is taken over all 2^N records.  Stdlib only.
"""
from __future__ import annotations
import argparse, cmath, csv, itertools, json, math
from pathlib import Path

TOL = 1e-10
NS = tuple(range(2, 11))
SQ2 = math.sqrt(2.0)


def forward(n, factors):
    """Unnormalized symmetric state; index k = number of |0> atoms."""
    v = [1 + 0j]
    for m, (a, b) in enumerate(factors):
        w = [0j] * (m + 2)
        for k, z in enumerate(v):
            w[k + 1] += a * z * math.sqrt((n - m) * (k + 1))
            w[k] += b * z * math.sqrt((n - m) * (m - k + 1))
        v = w
    return v


def channel(theta, phi, mu, printed=False):
    """Row mu of physical R (or conjugate printed P)."""
    co, si = math.cos(theta), math.sin(theta)
    if printed:
        return (co, -si * cmath.exp(1j * phi)) if mu == 0 else (
            si * cmath.exp(-1j * phi), co)
    return (co, -si * cmath.exp(-1j * phi)) if mu == 0 else (
        si * cmath.exp(1j * phi), co)


def ghz_factors(n):
    return [(1 / SQ2, -cmath.exp(1j * (2 * j + 1) * math.pi / n) / SQ2)
            for j in range(n)]


def ghz_settings(n):
    out = []
    for a, b in ghz_factors(n):
        theta = math.atan2(abs(b), abs(a))
        phi = math.pi - (cmath.phase(b) - cmath.phase(a))
        out.append((theta, math.atan2(math.sin(phi), math.cos(phi))))
    return out


def norm2(v):
    return sum(abs(z) ** 2 for z in v)


def fidelity(v, target):
    nv, nt = norm2(v), norm2(target)
    if nv == 0.0 or nt == 0.0:
        return 0.0
    ov = sum(a.conjugate() * b for a, b in zip(v, target))
    return abs(ov) ** 2 / (nv * nt)


def evaluate(n, settings, target, printed=False):
    raw, fids, norm_err = {}, {}, 0.0
    for bits in itertools.product((0, 1), repeat=n):
        v = forward(n, [channel(*settings[m], bits[m], printed)
                        for m in range(n)])
        p = norm2(v)
        nr = math.sqrt(p)
        norm_err = max(norm_err, abs(sum(abs(z / nr) ** 2 for z in v) - 1.0))
        raw[bits], fids[bits] = p, fidelity(v, target)
    total = sum(raw.values())
    probs = {b: p / total for b, p in raw.items()}
    good = [b for b, f in fids.items() if abs(1.0 - f) <= TOL]
    comp = max(abs(probs[b] - probs[tuple(1 - x for x in b)]) for b in probs)
    rev = max(abs(probs[b] - probs[b[::-1]]) for b in probs)
    groups = {}
    for b, p in probs.items():
        groups.setdefault(b.count(0), []).append(p)
    spread = max(max(g) - min(g) for g in groups.values())
    fixed = (0,) * n
    z = math.factorial(n) ** 2 * (n + 1)
    summary = {
        "fixed_prob": probs[fixed], "fixed_fidelity": fids[fixed],
        "success_count": len(good), "aggregate_prob": sum(probs[b] for b in good),
        "max_fidelity": max(fids.values()), "total_prob": sum(probs.values()),
        "conditional_norm_error": norm_err,
        "raw_total_relative_error": abs(total - z) / z,
        "complement_error": comp, "reverse_error": rev, "count_spread": spread,
    }
    return summary, probs, fids


def full_amplitudes(n, factors):
    st = {(2,) * n: 1 + 0j}
    for a, b in factors:
        nxt = {}
        for s, z in st.items():
            for i in range(n):
                if s[i] == 2:
                    for bit, amp in ((0, a), (1, b)):
                        t = s[:i] + (bit,) + s[i + 1:]
                        nxt[t] = nxt.get(t, 0j) + z * amp
        st = nxt
    return st


def full_space_check():
    records, pe, ae, se = 0, 0.0, 0.0, 0.0
    for n in (2, 3, 4):
        for settings in (ghz_settings(n), [(0.0, 0.0)] * n):
            for bits in itertools.product((0, 1), repeat=n):
                fac = [channel(*settings[m], bits[m], False) for m in range(n)]
                v, st = forward(n, fac), full_amplitudes(n, fac)
                pe = max(pe, abs(sum(abs(z) ** 2 for z in st.values()) - norm2(v)))
                byk = {}
                for s, z in st.items():
                    k = s.count(0)
                    ae = max(ae, abs(z - v[k] / math.sqrt(math.comb(n, k))))
                    byk.setdefault(k, []).append(z)
                for arr in byk.values():
                    se = max(se, max(abs(z - arr[0]) for z in arr))
                records += 1
    return {"n_range": [2, 4], "records": records, "max_prob_error": pe,
            "max_amplitude_error": ae, "max_symmetry_spread": se}


def build():
    rows = []
    for n in NS:
        target = [0j] * (n + 1)
        target[0] = target[n] = 1 / SQ2
        gs, gp, gf = evaluate(n, ghz_settings(n), target)
        bs, bp, bf = evaluate(n, [(0.0, 0.0)] * n, target)
        ps, pp, pf = evaluate(n, ghz_settings(n), target, printed=True)
        row = {"n": n}
        for pre, s in (("ghz", gs), ("baseline", bs)):
            row.update({pre + "_" + k: v for k, v in s.items()})
        row.update({
            "printed_prob_diff": max(abs(pp[b] - gp[b]) for b in gp),
            "printed_fidelity_diff": max(abs(pf[b] - gf[b]) for b in gf),
            "naive_independent_prob": 2.0 ** (-n),
            "delta_fixed_vs_baseline": gs["fixed_prob"] - bs["fixed_prob"],
            "delta_aggregate_vs_fixed": gs["aggregate_prob"] - gs["fixed_prob"],
            "expected_ghz_fixed_prob": 2.0 ** (1 - n) / (n + 1),
            "expected_baseline_fixed_prob": 1.0 / (n + 1),
            "expected_success_count": 2 ** (n // 2) if n % 2 == 0 else 1,
        })
        rows.append(row)
    conj_err = 0.0
    for n in NS:
        for theta, phi in ghz_settings(n):
            for mu in (0, 1):
                p = channel(theta, phi, mu, False)
                q = channel(theta, phi, mu, True)
                conj_err = max(conj_err, abs(q[0] - p[0].conjugate()),
                               abs(q[1] - p[1].conjugate()))
    full = full_space_check()
    maxes = {
        "total_prob_error": max(max(abs(r["ghz_total_prob"] - 1),
                                     abs(r["baseline_total_prob"] - 1)) for r in rows),
        "conditional_norm_error": max(max(r["ghz_conditional_norm_error"],
                                          r["baseline_conditional_norm_error"]) for r in rows),
        "raw_total_relative_error": max(max(r["ghz_raw_total_relative_error"],
                                            r["baseline_raw_total_relative_error"]) for r in rows),
        "complement_error": max(max(r["ghz_complement_error"],
                                    r["baseline_complement_error"]) for r in rows),
        "reverse_error": max(max(r["ghz_reverse_error"],
                                 r["baseline_reverse_error"]) for r in rows),
        "baseline_count_spread": max(r["baseline_count_spread"] for r in rows),
        "fixed_fidelity_error": max(abs(1 - r["ghz_fixed_fidelity"]) for r in rows),
        "max_fidelity_error": max(abs(1 - r["ghz_max_fidelity"]) for r in rows),
        "baseline_fidelity_error": max(max(abs(0.5 - r["baseline_fixed_fidelity"]),
                                           abs(0.5 - r["baseline_max_fidelity"])) for r in rows),
        "analytic_formula_error": max(max(
            abs(r["ghz_fixed_prob"] - r["expected_ghz_fixed_prob"]),
            abs(r["baseline_fixed_prob"] - r["expected_baseline_fixed_prob"]),
            abs(r["ghz_aggregate_prob"] - r["expected_success_count"] * r["expected_ghz_fixed_prob"]))
            for r in rows),
        "success_count_error": max(abs(r["ghz_success_count"] - r["expected_success_count"]) for r in rows),
        "printed_prob_diff": max(r["printed_prob_diff"] for r in rows),
        "printed_fidelity_diff": max(r["printed_fidelity_diff"] for r in rows),
        "conjugacy_error": conj_err,
    }
    checks = {
        "total_probability": maxes["total_prob_error"] <= TOL,
        "normalization": maxes["conditional_norm_error"] <= TOL and maxes["raw_total_relative_error"] <= TOL,
        "symmetry": maxes["complement_error"] <= TOL and maxes["reverse_error"] <= TOL and maxes["baseline_count_spread"] <= TOL,
        "target_fidelity": maxes["fixed_fidelity_error"] <= TOL and maxes["max_fidelity_error"] <= TOL and maxes["baseline_fidelity_error"] <= TOL and all(r["baseline_success_count"] == 0 for r in rows),
        "success_records_and_formulas": maxes["analytic_formula_error"] <= TOL and maxes["success_count_error"] == 0,
        "rotation_conjugacy": maxes["printed_prob_diff"] <= TOL and maxes["printed_fidelity_diff"] <= TOL and maxes["conjugacy_error"] <= TOL,
        "full_space": max(full["max_prob_error"], full["max_amplitude_error"], full["max_symmetry_spread"]) <= TOL,
    }
    return {
        "title": "Duan-Kimble 2003 single-cavity conditional click probabilities",
        "paper": "L.-M. Duan, H. J. Kimble, PRL 90, 253601 (2003), Eqs. (5)-(6), arXiv:quant-ph/0301164v1",
        "scope": "conditional on one photon from each of N distinct pulses; uniform lossless coupling; not an absolute source probability",
        "tolerance": TOL, "rows": rows, "full_space_check": full,
        "maxima": maxes, "checks": checks, "all_checks_passed": all(checks.values()),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True, help="path for metrics.json")
    out = ap.parse_args().output
    out.parent.mkdir(parents=True, exist_ok=True)
    metrics = build()
    out.write_text(json.dumps(metrics, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    with out.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(metrics["rows"][0]), lineterminator="\n")
        w.writeheader()
        w.writerows(metrics["rows"])


if __name__ == "__main__":
    main()
