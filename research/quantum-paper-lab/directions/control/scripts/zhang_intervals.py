#!/usr/bin/env python3
"""Fig.19: propagate Fig.10 reading intervals; test joint (q,t). Stdlib only."""
import argparse, csv, json, math
from dataclasses import replace
from pathlib import Path
import zhang_joint as base
from zhang_teleport import Optics, fidelity, linear, victor_variance

ERR = 0.05329922183
LOF, HIF = 10**(-ERR / 10), 10**(ERR / 10)
TOL, C, QMAX = base.TOL, base.C, .988
OPT = Optics()
D0 = 2 + 2 / (OPT.xi2**2 * OPT.alpha_ax)
A0 = OPT.xi1
BETA = math.sqrt(OPT.reflectivity) * OPT.xi4 * OPT.xi5
BOB_B = math.sqrt(OPT.reflectivity) * OPT.xi4
FIELDS = ["series", "model", "power_mw", "paper", "calculated", "delta",
          "tolerance", "passed", "fig10_error_db", "interval_f_lo",
          "interval_f_hi", "interval_overlaps_paper"]


def load_fig10():
    data = base.load()
    pairs = {}
    for name, labels in (("square", ("observed_s", "observed_a")),
                         ("triangle", ("squeezed", "anti"))):
        maps = [{round(x): linear(y) for x, y in data[10, lab]}
                for lab in labels]
        pairs[name] = {p: (maps[0][p], maps[1][p])
                       for p in maps[0] if p in maps[1]}
    return data, pairs


def make_points(data, pairs):
    out = []
    for name in ("square", "triangle"):
        for x, paper in data[19, name]:
            if not round(x):
                continue
            nom = pairs[name][round(x)]
            L, U = 2 / (paper + TOL), 2 / (paper - TOL)
            lo, hi = (nom[0] * LOF, nom[1] * LOF), (nom[0] * HIF, nom[1] * HIF)
            out.append(dict(key="%s@%d" % (name, round(x)), series=name,
                            power=x, paper=paper, nominal=nom, lo=lo, hi=hi,
                            L=L, U=U, A=L - D0, B=U - D0,
                            qphys=base.physical_lower(lo)))
    return out


def coef(pr, bc):
    s, a = pr[0] - 1., pr[1] - 1.
    return (C * A0 * A0 * (s + a) / 2, C * A0 * bc * (s - a),
            C * bc * bc * (s + a) / 2)


def prepare(points, bc):
    return [dict(p, nlo=coef(p["lo"], bc), nhi=coef(p["hi"], bc))
            for p in points]


def ev(c, t):
    return c[0] + c[1] * t + c[2] * t * t


def qspan(points, t, qphys):
    ql, qh, kl, kh = qphys, QMAX, "physical", "q_max"
    for p in points:
        lo, hi = ev(p["nhi"], t) / p["A"], ev(p["nlo"], t) / p["B"]
        if lo > ql:
            ql, kl = lo, p["key"]
        if hi < qh:
            qh, kh = hi, p["key"]
    return ql, qh, kl, kh


def model_fidelity(pr, q, bob, t, optics=None):
    if optics is None:
        optics = (replace(Optics(), xi5=1., alpha_v=1.) if bob
                  else replace(Optics(), alpha_v=t * t))
    s, a = 1 + C * (pr[0] - 1) / q, 1 + C * (pr[1] - 1) / q
    return fidelity(victor_variance(s, a, optics, 1., "x"),
                    victor_variance(s, a, optics, 1., "p"))


def witness(points, q, bob, t):
    optics = (replace(Optics(), xi5=1., alpha_v=1.) if bob
              else replace(Optics(), alpha_v=t * t))
    fval = lambda v: model_fidelity(v, q, bob, t, optics)
    rows = []
    for p in points:
        f_lo, f_hi = fval(p["hi"]), fval(p["lo"])
        target = min(max(p["paper"], f_lo), f_hi)
        left, right = 0., 1.
        for _ in range(80):
            mid = (left + right) / 2
            v = tuple(p["hi"][i] + mid * (p["lo"][i] - p["hi"][i]) for i in (0, 1))
            if fval(v) < target:
                left = mid
            else:
                right = mid
        mid = (left + right) / 2
        vs, va = (p["hi"][i] + mid * (p["lo"][i] - p["hi"][i]) for i in (0, 1))
        f = fval((vs, va))
        ds = 10 * math.log10(vs / p["nominal"][0])
        da = 10 * math.log10(va / p["nominal"][1])
        s, a = 1 + C * (vs - 1) / q, 1 + C * (va - 1) / q
        rows.append(dict(key=p["key"], power_mw=p["power"], paper=p["paper"],
                         Vs=vs, Va=va, dev_s_db=ds, dev_a_db=da, fidelity=f,
                         delta=f - p["paper"], S=s, A=a, SA=s * a,
                         physical=(s > 0 and a > 0 and s * a >= 1),
                         within_band=abs(f - p["paper"]) <= TOL + 1e-12,
                         within_inputs=all(lo <= value <= hi for lo, value, hi
                                           in zip(p["lo"], (vs, va), p["hi"]))))
    return dict(q=q, t=t, bob=bob, all_verified=all(
        r["physical"] and r["within_band"] and r["within_inputs"] for r in rows),
        max_abs_delta=max(abs(r["delta"]) for r in rows),
        max_abs_input_deviation_db=max(max(abs(r["dev_s_db"]),
                                           abs(r["dev_a_db"])) for r in rows),
        min_SA=min(r["SA"] for r in rows), points=rows)


def bob_case(points, qphys):
    pts = prepare(points, BOB_B)
    ql, qh, kl, kh = qspan(pts, 1., qphys)
    rl, rh, _, _ = qspan(pts, 1., 0.)
    out = dict(t=1., feasible=ql <= qh, q_lo=ql, q_hi=qh, binding_lower=kl,
               binding_upper=kh, feasible_without_physical=max(1e-15, rl) <= rh,
               witness=None)
    if out["feasible"]:
        out["witness"] = witness(points, (ql + qh) / 2, True, 1.)
    return out


def victor_case(points, qphys, n=20000):
    pts = prepare(points, BETA)
    def at(t):
        ql, qh, kl, kh = qspan(pts, t, qphys)
        return qh - ql, t, ql, qh, kl, kh
    best = (-1e100, None)
    for k in range(1, n + 1):
        cand = at(k / n)
        if cand[0] > best[0]:
            best = cand
    t0, rad = best[1], 1. / n
    for k in range(2001):
        t = max(1e-12, min(1., t0 - rad + 2 * rad * k / 2000.))
        cand = at(t)
        if cand[0] > best[0]:
            best = cand
    gap, tstar, ql, qh, kl, kh = best
    rl, rh, _, _ = qspan(pts, tstar, 0.)
    out = dict(t_domain="(0,1]", feasible=gap >= 0, max_gap=gap,
               t_max_gap=tstar, q_lo=ql, q_hi=qh, binding_lower=kl,
               binding_upper=kh,
               feasible_without_physical=max(1e-15, rl) <= rh,
               witness=None, interior_t095=None)
    if out["feasible"]:
        out["witness"] = witness(points, (ql + qh) / 2, False, tstar)
        iql, iqh, _, _ = qspan(pts, .95, qphys)
        if iql <= iqh:
            out["interior_t095"] = witness(points, (iql + iqh) / 2, False, .95)
    return out


def calculate():
    jm, rows = base.calculate()
    data, pairs = load_fig10()
    points = make_points(data, pairs)
    for r in rows:
        r.update(fig10_error_db=None, interval_f_lo=None,
                 interval_f_hi=None, interval_overlaps_paper=None)
        if r["model"] == "offline" or not round(r["power_mw"]):
            continue
        vs, va = pairs[r["series"]][round(r["power_mw"])]
        corners = ((vs * LOF, va * LOF), (vs * LOF, va * HIF),
                   (vs * HIF, va * LOF), (vs * HIF, va * HIF))
        xi, bob = float(r["model"].split("-")[1]), r["model"].startswith("Bob")
        vals = [base.propagate(c, xi, bob) for c in corners]
        lo, hi = min(vals), max(vals)
        r.update(fig10_error_db=ERR, interval_f_lo=lo, interval_f_hi=hi,
                 interval_overlaps_paper=(lo <= r["paper"] + TOL
                                          and hi >= r["paper"] - TOL))
    for s in jm["baseline"]:
        if s["model"] != "offline":
            g = [r for r in rows if round(r["power_mw"]) and r["series"] == s["series"]
                 and r["model"] == s["model"]]
            s["interval_overlaps_paper"] = sum(bool(r["interval_overlaps_paper"])
                                               for r in g)
            s["interval_total"] = len(g)
    qphys = max(p["qphys"] for p in points)
    metrics = dict(
        source="https://arxiv.org/pdf/quant-ph/0207076v1",
        doi="10.1103/PhysRevA.67.033802", input_sha256=base.DIGEST,
        tolerance=TOL, fig10_error_db=ERR,
        parameters=dict(c=C, D0=D0, a=A0, bob_b=BOB_B, victor_beta=BETA,
                        q_max=QMAX, q_physical_min=qphys),
        baseline=jm["baseline"],
        unified=dict(Bob=bob_case(points, qphys),
                     Victor=victor_case(points, qphys)),
        paper_reproduced=False,
        scope=("Fig.19 only; Fig.10 input intervals +/-0.05329922183 dB; "
               "baseline passed uses nominal inputs; feasibility is sensitivity, not acceptance"),
        limitations=[
            "No raw experimental arrays or independent author code",
            "Only Fig.10 y-reading error propagated; x-error, phases and non-unity normalized gains omitted",
            "Windowed feasibility uses input extrema, not a full uncertainty model",
            "Fig.10 physical model still not reproduced under original conditions",
            "No claim that the paper is reproduced"])
    for case in metrics["unified"].values():
        if case["feasible"] and not case["witness"]["all_verified"]:
            raise ArithmeticError("Candidate violates input or output constraints")
    return metrics, rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    metrics, rows = calculate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2,
                                      allow_nan=False) + "\n", encoding="utf-8")
    with args.output.with_name("comparison.csv").open("w", encoding="utf-8",
                                                       newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=FIELDS, extrasaction="ignore",
                           lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    u = metrics["unified"]
    print(json.dumps({"baseline_passed": [s["passed"] for s in metrics["baseline"]],
                      "bob_feasible": u["Bob"]["feasible"],
                      "bob_q": [u["Bob"]["q_lo"], u["Bob"]["q_hi"]],
                      "victor_feasible": u["Victor"]["feasible"],
                      "victor_t_max_gap": u["Victor"]["t_max_gap"],
                      "victor_interior_ok": bool(u["Victor"]["interior_t095"]
                                                 and u["Victor"]["interior_t095"]["all_verified"])},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
