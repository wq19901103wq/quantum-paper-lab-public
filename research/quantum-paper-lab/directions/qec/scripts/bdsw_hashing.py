#!/usr/bin/env python3
"""Bennett-DiVincenzo-Smolin-Wootters (quant-ph/9604024), Figs. 7-9, Tables 1, 2, 4.

Werner-state bilateral-XOR recurrence followed by one-way hashing: net ebit
yield per input pair and the optimal number of recurrence rounds before
switching, checked against (a) the analytic hashing onset F = 0.8107, (b) the
recurrence identities, and (c) the companion BBPSSW archived values for the
standard (twirled, DR) and full-spectrum modified (Bx-rotated, DM) recurrences.

The improved rule (companion bbpssw ROTATIONS[0]) applies the deterministic
bilateral rotation Bx = exp(i(pi/4)(X@I + I@X)) at the end of every full
recurrence round; in the Bell-label order SINGLET, PHIP, PHIM, PSIP this swaps
the PHIP and PSIP labels and fixes SINGLET and PHIM.  The recurrence does NOT
commute with that swap, so faithful multi-round simulation must re-apply it.

The state-vector checks require NumPy. Plotting requires Matplotlib.

Usage:
    python3 bdsw_hashing.py --output /tmp/out/metrics.json
Writes metrics.json, tables.json, comparison CSV files and a plot.
"""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np

import bbpssw
import bdsw_gates
import bdsw_twirl

PAPER_ID = "quant-ph/9604024"
PAPER_REF = ("C. H. Bennett, D. P. DiVincenzo, J. A. Smolin, W. K. Wootters, "
             "Phys. Rev. A 54, 3824 (1996)")
SECTION = "2, 3.1, 3.2.1, 3.2.3, Eq. 48, Figs. 7-9, Tables 1, 2, 4, Appendix"
HASHING_THRESHOLD_DOC = 0.8107          # text value quoted for the hashing onset
THRESHOLD_TOL = 5e-5
IDENTITY_TOL = 1e-9
COMPOSITE_TOL = 1e-6

# Bell-basis order (companion bbpssw.py): SINGLET, PHIP, PHIM, PSIP.
# Companion BBPSSW archived composite values (results/bbpssw-20261214/examples.csv):
#   DR = standard (twirled) recurrence then breeding,
#   DM = modified (Bx-rotated) recurrence then breeding.
# Both use the same asymptotic terminal rate 1-S(rho) as hashing, so these are
# the correct cross-checks for recurrence->hashing with the same kernels.
COMBINED_REF = {  # (F, mode) -> (yield, rounds)
    (0.6, "standard"): (0.00003093, 8),
    (0.8, "standard"): (0.04027361, 1),
    (0.9, "standard"): (0.37250816, 0),
    (0.6, "full"):     (0.00200807, 5),
    (0.8, "full"):     (0.09318941, 1),
    (0.9, "full"):     (0.37250816, 0),
}


def werner_bell(f):
    """Bell probabilities of an isotropic (Werner) state with singlet fraction f."""
    if not 0.0 <= f <= 1.0:
        raise ValueError("F must lie in [0, 1]")
    x = (1.0 - f) / 3.0
    return (f, x, x, x)


def entropy(p):
    return -sum(pi * math.log2(pi) for pi in p if pi > 0.0)


def d0_formula(f):
    """Unclamped direct hashing/breeding net yield D0 = 1 - S(rho_F)."""
    if not 0.5 < f <= 1.0:
        raise ValueError("Use the distillable range 1/2 < F <= 1")
    if f == 1.0:
        return 1.0
    x = (1.0 - f) / 3.0
    return 1.0 + f * math.log2(f) + (1.0 - f) * math.log2(x)


def hashing_yield(f):
    """Clamped hashing yield for a Werner state (0 below the onset)."""
    return max(0.0, 1.0 - entropy(werner_bell(f)))


def bx_rotate(p):
    """Deterministic bilateral Bx rotation at the end of a modified round.

    Swaps the PHIP and PSIP labels, fixing SINGLET and PHIM (companion
    ROTATIONS[0] = kron(r,r) with r = (I+1j*X)/sqrt(2)).
    """
    a, b, c, d = p
    return (a, d, c, b)


def recurrence_full(p, improved=False):
    """One bilateral recurrence round on a 4-Bell probability vector.

    Returns (acceptance probability, new Bell vector). The pre-rotation vector
    is the plain bilateral-XOR map; with improved=True the deterministic Bx is
    appended, which is the improved rule used by the 1996 paper's Bell-frame
    picture and by the companion BBPSSW 'modified' step.
    """
    a, b, c, d = p
    # Companion BBPSSW code order is (SINGLET, PHIP, PHIM, PSIP); deriving the
    # 4-bit map CHANGE->BXOR+keep(00/11)->CHANGE on a Bell-diagonal vector gives
    # keep = (a+d)^2 + (b+c)^2 and the plain map below.  This exactly reproduces
    # the companion modified step spectrum (41,9,1,1)/52 at F=3/4 and the
    # archived DM trajectory at F=0.6.
    keep = (a + d) * (a + d) + (b + c) * (b + c)
    ap = (a * a + d * d) / keep
    bp = 2.0 * b * c / keep
    cp = (b * b + c * c) / keep
    dp = 2.0 * a * d / keep
    out = (ap, bp, cp, dp)
    return keep, (bx_rotate(out) if improved else out)


def recurrence_standard(p):
    """Twirled (standard) round: keep only the new singlet fraction, re-twirl."""
    keep, full = recurrence_full(p, improved=False)
    return keep, werner_bell(full[0])


def composite(f, mode="full", max_rounds=64, one_step=False):
    """Best net yield over integer stopping rounds, then return (net, rounds).

    Direct hashing below threshold gives zero, but extra rounds may
    enable hashing. Stop early only if the next round cannot improve the yield.
    """
    if mode == "standard":
        step = recurrence_standard
    elif mode == "full":
        step = lambda p: recurrence_full(p, improved=True)
    else:
        raise ValueError(mode)
    state = werner_bell(f)
    remaining = 1.0
    best = (0.0, -1)
    for m in range(max_rounds + 1):
        net = remaining * (1.0 - entropy(state))
        if net > best[0]:
            best = (net, m)
        if remaining / 2.0 <= best[0]:
            break
        keep, state = step(state)
        remaining *= keep / 2.0
        if one_step and net > remaining * (1-entropy(state)) and net > 0:
            return net, m
    else:
        raise RuntimeError("switch not certified within round budget")
    return max(0.0, best[0]), max(0, best[1])


def hashing_threshold():
    """Bisect the smallest F whose clamped hashing yield is positive."""
    lo, hi = 0.5, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2.0
        if hashing_yield(mid) > 0.0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2.0


def recurrence_identity(f):
    """Closed-form standard-round acceptance and new singlet fraction."""
    x = (1.0 - f) / 3.0
    keep = f * f + 2.0 * f * x + 5.0 * x * x
    fp = (f * f + x * x) / keep
    return keep, fp


def build_items():
    items = []

    def add(iid, description, paper, calculated, tol=None, reference=None):
        def norm(v):
            return tuple(v) if isinstance(v, (tuple, list)) else float(v)

        p = norm(paper) if paper is not None else None
        c = norm(calculated) if calculated is not None else None
        if p is not None and c is not None:
            delta = (max(abs(ci - pi) for pi, ci in zip(p, c)) if isinstance(p, tuple)
                     else c - p)
        else:
            delta = None
        passed = None
        if p is not None and tol is not None and delta is not None:
            passed = bool(abs(delta) <= tol)
        items.append({
            "id": iid,
            "description": description,
            "reference": reference,
            "paper": paper,
            "calculated": calculated,
            "delta": delta,
            "tolerance": tol,
            "pass": passed,
        })

    # (A) Analytic results stated by the paper / companion text.
    thr = hashing_threshold()
    add("threshold_hashing", "Hashing onset singlet fraction F for Werner states",
        HASHING_THRESHOLD_DOC, thr, THRESHOLD_TOL,
        reference="Sec. 3.2.3 text; same root as companion BBPSSW eq. (8)")

    keep_half, fp_half = recurrence_identity(0.5)
    add("recurrence_keep_F05", "Acceptance probability one round at F = 1/2 (lower bound 5/9)",
        5.0 / 9.0, keep_half, 1e-12, reference="companion BBPSSW erratum")
    add("recurrence_Fp_F05", "New singlet fraction after one round at F = 1/2 (fixed point)",
        0.5, fp_half, 1e-12)

    keep_34, fp_34 = recurrence_identity(0.75)
    add("recurrence_Fp_F075", "New singlet fraction after one standard round at F = 3/4",
        41.0 / 52.0, fp_34, 1e-12, reference="companion bbpssw test value (41,9,1,1)/52")

    # Full-spectrum companion checks at F=3/4 (plain pre-Bx and Bx-rotated).
    keep_34full, plain_34 = recurrence_full(werner_bell(0.75))
    improved_34 = bx_rotate(plain_34)
    add("full_plain_F075_singlet", "Plain recurrence singlet at F = 3/4",
        41.0 / 52.0, plain_34[0], 1e-12, reference="companion modified spectrum (41,9,1,1)/52")
    add("full_improved_F075_spectrum",
        "Improved (Bx) recurrence spectrum F = 3/4 in Bell order SINGLET,PHIP,PHIM,PSIP",
        (41.0, 9.0, 1.0, 1.0), tuple(improved_34[i] * 52.0 for i in range(4)), 1e-9,
        reference="companion bbpssw test spectrum")
    add("full_keep_F075", "Full acceptance probability at F = 3/4",
        13.0 / 18.0, keep_34full, 1e-12, reference="companion bbpssw test value")

    for f in (0.6, 0.8, 0.9):
        add(f"d0_formula_F{f:.1f}", "Direct hashing yield identity D0 = 1 - S(rho_F)",
            d0_formula(f), 1-entropy(werner_bell(f)), IDENTITY_TOL, reference="Sec. 3.2.3 hashing rate formula")
        add(f"d0_clamped_F{f:.1f}", "Clamped direct hashing yield",
            None, hashing_yield(f), None, reference="see separate EPS anchors")

    # (B) Composite recurrence -> hashing at example F.
    for mode in ("standard", "full"):
        for f in (0.6, 0.8, 0.9):
            net, rounds = composite(f, mode=mode)
            ref = COMBINED_REF[(f, mode)]
            add(f"composite_{mode}_F{f:.1f}",
                f"{mode} recurrence -> hashing net yield",
                ref[0], net, COMPOSITE_TOL,
                reference="companion BBPSSW archived value (identical kernel)")
            add(f"composite_{mode}_F{f:.1f}_rounds",
                f"{mode} recurrence -> hashing optimal switch round",
                ref[1], rounds, 0.0, reference="companion BBPSSW archived rounds")

    return items


def comparison_rows():
    """Grid of F with both composite curves and the direct hashing yield."""
    fs = [0.5 + 0.01 * i for i in range(51)]
    fs += [0.6, 0.8, 0.9]
    rows = []
    for f in sorted(set(fs)):
        if f <= 0.5:
            continue
        y0 = hashing_yield(f)
        ys, rs = composite(f, "standard")
        yf, rf = composite(f, "full")
        rows.append({
            "F": f"{f:.6g}",
            "d0_hashing": f"{y0:.12g}",
            "standard_yield": f"{ys:.12g}",
            "standard_rounds": rs,
            "full_yield": f"{yf:.12g}",
            "full_rounds": rf,
            "standard_one_step_rounds": composite(f, "standard", one_step=True)[1],
            "full_one_step_rounds": composite(f, "full", one_step=True)[1],
        })
    return rows


def write_csv(path, rows):
    with path.open("w", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


# One Excel chart segment per sample interval. Only M and the very last
# L of each series are data anchors; intermediate L commands smooth the line.
SOURCES = {
    7: ("recur", "a7f299328db07256617c100ee1d14e6fb647f5c028a8f24935990b0e3ce68d1d",
        ("Fprime", "retained", "identity"), (160, 769, 1379, 1979)),
    8: ("dchart", "c87b1a717d6f0bfa4e46228dfaf85fba84e7821d0355df7c91ed149ee6e86ee5",
        ("DH", "DM", "DR", "E", "DCS", "BKL"), (102, 417, 741, 1063, 1366, 1427, 1731)),
    9: ("logchart", "b5da22138b89aeee1302c10b954ba200ac5a615fe373a6f143b6091e487d0a9f",
        ("DH", "DM", "DR", "DCS", "E", "BKL"), (84, 272, 563, 889, 1000, 1268, 1485)),
}


def digest(path, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"unexpected input: {path.name}")
    return raw.decode("latin1")


def extract(source):
    rows = []
    for fig, (name, sha, labels, starts) in SOURCES.items():
        lines = digest(source / (name + ".eps"), sha).splitlines()
        for label, first, stop in zip(labels, starts, starts[1:]):
            commands = [line.split() for line in lines[first-1:stop-1]
                        if line.endswith((" M", " L"))]
            anchors = [p for p in commands if p[2] == "M"] + [commands[-1]]
            for x, y, _ in anchors:
                rows.append(dict(figure=fig, curve=label, x=x, y=y))
    return rows


def model(f, label):
    if label == "Fprime":
        return recurrence_standard(werner_bell(f))[1][0]
    if label == "retained":
        return recurrence_standard(werner_bell(f))[0]/2
    if label == "identity":
        return f
    if label == "DH":
        return hashing_yield(f)
    if label in ("DR", "DM"):
        return composite(f, "standard" if label == "DR" else "full")[0]
    if label == "BKL":
        return max(0, 4*f-3)
    if label == "E":
        r = 0.5+math.sqrt(f*(1-f))
        return entropy((r, 1-r))
    if label == "DCS":
        r = 2*(1-f)
        return max(0, 1-2*entropy((r, 1-r))) if r <= 0.5 else 0
    raise ValueError(label)


def werner_example():
    """BDSW pp. 10-11, 16, 19-20, 42. Eq. (48) is a bound, not a rate target."""
    f = 5 / 8
    target = bbpssw.werner(f)
    analytic = model(f, "E")
    tol = 1e-12

    def ensemble(costs, mixture):
        error = float(np.max(np.abs(mixture - target)))
        spread = float(np.max(np.abs(costs - analytic)))
        return dict(costs=costs.tolist(), max_matrix_error=error,
                    max_entropy_error=spread, matches=max(error, spread) <= tol)

    eight = ensemble(*bbpssw.formation(f))
    # Local four-state construction: keep signs (a,b,a*b) in the eight-state
    # ensemble. All cross terms still cancel when the projectors are averaged.
    costs = []
    mix = np.zeros_like(target, dtype=complex)
    for a in (-1, 1):
        for b in (-1, 1):
            psi = math.sqrt(f) * bbpssw.SINGLET + math.sqrt((1-f)/3) * (
                a * bbpssw.PSIP + b * bbpssw.PHIM + 1j*a*b * bbpssw.PHIP)
            mix += bbpssw.projector(psi) / 4
            amplitudes = psi.reshape(2, 2)
            costs.append(bbpssw.entropy(amplitudes @ amplitudes.conj().T))
    four = ensemble(np.array(costs), mix)
    rates = {}
    for method, mode in (("DR", "standard"), ("DM", "full")):
        rate, rounds = composite(f, mode)
        independent, stop = bbpssw.optimal(f, modified=method == "DM")
        rates[method] = dict(rate=rate, rounds=rounds, density_rate=float(independent),
                             density_rounds=stop,
                             matches=bool(rounds == stop and abs(rate-independent) <= tol))
    margin = rates["DM"]["rate"] - 0.00457
    direct = (4*f-1)/3
    return {
        "F": f, "tolerance": tol,
        "direct_cost": {"paper": 0.5, "actual": direct, "delta": direct - 0.5},
        "formation": {"paper": 0.117, "actual": analytic, "delta": analytic - 0.117,
                      "tolerance": 0.0005, "matches": abs(analytic - 0.117) <= 0.0005},
        "eq30_eight_states": eight, "local_four_states": four,
        "DH": hashing_yield(f), **rates,
        "eq48": {"paper_strict_lower_bound": 0.00457, "DM_margin": margin,
                 "exceeds_bound": margin > 0},
    }


def compare_anchors(rows):
    results, totals = [], {}
    for row in rows:
        fig, label = int(row["figure"]), row["curve"]
        x, y = int(row["x"]), int(row["y"])
        if fig == 7:
            f = round((x-601)/1350, 2)
            dx, paper = 601+1350*f-x, (1843-y)/1079
            tol, scale, bottom = (4 if label == "identity" else 6), 1079, 1843
        elif fig == 8:
            f = round(0.5+(x-379)/3428, 2)
            dx, paper = 379+3428*(f-0.5)-x, (1910-y)/1093
            tol, scale, bottom = 4, 1093, 1910
        else:
            f = round(0.5+0.1*5**((x-978)/1109), 2)
            dx = 978+1109*math.log(10*(f-0.5), 5)-x
            paper = 10**((477-y)*5/1244)
            tol, scale, bottom = 6, 1244/5, 1721
        value = model(f, label)
        delta = value-paper
        error = (scale*math.log10(value/paper) if value > 0 else None) if fig == 9 else scale*delta
        outside = y > bottom or (fig == 9 and x < 978)
        passed = None if outside else (error is not None and max(abs(dx), abs(error)) <= tol)
        results.append(dict(figure=fig, curve=label, x=str(x), y=str(y), F=f, paper=paper, calculated=value, delta=delta,
                            dx=dx, dy=error, half_width=tol, outside=outside, passed=passed))
        stat = totals.setdefault(f"{fig}_{label}", dict(anchors=0, within=0, outside=0))
        if outside:
            stat["outside"] += 1
            continue
        stat["anchors"] += 1
        stat["within"] += int(passed)
        previous = stat.get("worst", {}).get("dy", 0)
        if "worst" not in stat or error is None or (previous is not None and abs(error) > abs(previous)):
            stat["worst"] = results[-1]
    return results, totals


def plot(points, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.6), layout="constrained")
    for ax, (num, (_, _, labels, _)) in zip(axes, SOURCES.items()):
        for i, label in enumerate(labels):
            rows = [r for r in points if int(r["figure"]) == num and
                    r["curve"] == label and not r["outside"]]
            xx = [r["F"]-0.5 if num == 9 else r["F"] for r in rows]
            ax.plot(xx, [r["calculated"] for r in rows], label=label, color=f"C{i}")
            ax.scatter(xx, [r["paper"] for r in rows], s=13, facecolors="none",
                       edgecolors=f"C{i}", linewidths=.8)
        if num == 9:
            ax.set_xscale("log")
            ax.set_yscale("log")
            ax.set_ylim(1e-5, 1.2)
        ax.set(title=f"Fig. {num}", xlabel="F - 0.5" if num == 9 else "F",
               ylabel="Fidelity / fraction" if num == 7 else "ebits per pair")
        ax.legend(fontsize=8)
        ax.grid(alpha=0.18)
    fig.suptitle("Werner pairs   |   lines: simulation     open circles: paper anchors")
    fig.savefig(path, dpi=145)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True,
                        help="Path to metrics.json (parent dirs are created)")
    parser.add_argument("--source", type=Path, help="unpacked quant-ph/9604024v2")
    args = parser.parse_args()

    out = args.output
    out.parent.mkdir(parents=True, exist_ok=True)

    reference = Path(__file__).resolve().parents[1]/"results/bdsw-hashing-20261214/reference.csv"
    if args.source:
        # Table entries are transcribed from this TeX version, curves from EPS.
        digest(args.source / "EPP30.tex",
               "f0c0bed6a67adacd94b49a731429e493f4ee93fbaeb560a8182303bdb2c52ecf")
        anchors = extract(args.source)
    else:
        anchors = list(csv.DictReader(digest(reference, "2f2ff3cace4e6c599f4ed7c6e2319fb993cd2bcec1155fc5e9e6e7121709311f").splitlines()))
    if (out.parent/"reference.csv").resolve() != reference.resolve():
        write_csv(out.parent/"reference.csv", anchors)
    points, totals = compare_anchors(anchors)
    write_csv(out.parent/"figures.csv", points)
    plot(points, out.parent/"yields.png")
    items = build_items()
    comparison = comparison_rows()
    write_csv(args.output.parent / "comparison.csv", comparison)

    present = [it for it in items if it["paper"] is not None and it["pass"] is not None]
    n_present = len(present)
    n_pass = sum(1 for it in present if it["pass"])
    ids = {it["id"]: it["pass"] for it in items}
    threshold_pass = ids.get("threshold_hashing") is True
    section_formulas = [
        "recurrence_keep_F05", "recurrence_Fp_F05", "recurrence_Fp_F075",
        "full_improved_F075_spectrum", "full_keep_F075",
        "d0_formula_F0.6", "d0_formula_F0.8", "d0_formula_F0.9",
    ]
    section_formulas_pass = all(ids.get(i) is True for i in section_formulas)
    composite_ids = [f"composite_{mode}_F{f:.1f}" for mode in ("standard", "full")
                     for f in (0.6, 0.8, 0.9)]
    composite_ids += [f"composite_{mode}_F{f:.1f}_rounds" for mode in ("standard", "full")
                      for f in (0.6, 0.8, 0.9)]
    composite_consistent = all(ids.get(i) is True for i in composite_ids)

    tables = {"gates": bdsw_gates.simulate(), "twirl": bdsw_twirl.simulate()}
    out.with_name("tables.json").write_text(json.dumps(tables, indent=2, allow_nan=False) + "\n")
    checks = {key: {k: v for k, v in block.items() if k != "rows"}
              for group in tables.values() for key, block in group.items()
              if isinstance(block, dict) and "rows" in block}
    metrics = {
        "paper": PAPER_REF,
        "paper_id": PAPER_ID,
        "section": SECTION,
        "protocol_file": "results/bdsw-hashing-20261214/protocol.md",
        "items": items,
        "threshold": {"doc": HASHING_THRESHOLD_DOC,
                      "calculated": hashing_threshold(),
                      "delta": hashing_threshold() - HASHING_THRESHOLD_DOC,
                      "tolerance": THRESHOLD_TOL},
        "comparison_csv": "comparison.csv",
        "reference_csv": "reference.csv",
        "figures": totals,
        "werner_5_8": werner_example(),
        "tables_json": "tables.json",
        "tables_and_appendix": checks,
        "paper_reproduced": False,
        "summary": {
            "reference_present": n_present,
            "reference_passed": n_pass,
            "all_reference_pass": n_pass == n_present,
            "paper_reproduced": False,
            "section_formulas_pass": bool(section_formulas_pass),
            "threshold_pass": bool(threshold_pass),
            "composite_consistent_with_companion": bool(composite_consistent),
        },
        "scope": "Werner formation and asymptotic rates, EPS anchors, Bell gates and twirling. Finite blocks excluded.",
    }

    out.write_text(json.dumps(metrics, indent=2, allow_nan=False) + "\n")
    print(json.dumps(metrics["summary"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
