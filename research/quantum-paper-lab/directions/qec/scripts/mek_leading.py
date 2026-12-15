"""MEK Table I cross-check: exact polynomials vs leading-error-term models.

arXiv:1204.4221v1, Section III gives u(p)=9p^2-56p^3+... for the 10->2 code
(A) and e=u/a.  The leading-error hypothesis replaces each round's error map
by its leading term (9 p^2 for A, 35 p^3 for the 15->1 code B), keeps the
exact acceptance rates and the shared cost rule, and is compared row by row
against the fixed ten rows of Table I at p=0.01 (baseline: the shortest pure-B
sequence whose output error is <= the row's, as the protocol specifies).

Five pre-specified variants (no per-row rule choice):
  exact        A and B error maps exact.
  lead         A and B error maps replaced by their leading terms.
  a_lead       A leading, B exact.
  b_lead       A exact, B leading.
  err_col_lead only the reported error column uses the unified leading values;
               cost, baseline selection and factor stay exact.

Cross-check of the same hypothesis against the recovered original Fig. 5 and
Fig. 6 curves (archived coordinates): counts how many points fall within the
same half-line-width tolerances under the exact and the leading error maps.

Pure Python 3 standard library.  Writes metrics.json and comparison.csv into
--outdir; no network, no third-party modules.
"""
import argparse
import csv
import json
from math import comb
from decimal import Decimal, getcontext, ROUND_HALF_UP
from pathlib import Path

getcontext().prec = 70

DATA = Path(__file__).resolve().parents[1] / "results/mek-20261214"
P0 = Decimal("0.01")
COST_TOL = Decimal("0.05")
MAX_B = 4

SEQ_ORDER = ["A", "B", "AA", "BA", "AAA", "BB", "BAA", "AAAA", "BBA", "BAAA"]

# Exact polynomial coefficients in p.
A_ACCEPT = [1, -10, 58, -192, 400, -544, 480, -256, 64]
A_WRONG = [0, 0, 9, -56, 160, -256, 240, -128, 32]
LEAD_COEFF = {"A": (Decimal(9), 2), "B": (Decimal(35), 3)}

# Variants: (label_in_report, a_model, b_model), model is "exact" or "lead".
# err_col_lead additionally drives the display error from the unified leading
# recursion while cost/factor/baseline stay exact.
VARIANTS = [
    ("exact", "exact", "exact"),
    ("lead", "lead", "lead"),
    ("a_lead", "lead", "exact"),
    ("b_lead", "exact", "lead"),
    ("err_col_lead", "exact", "exact"),
]

# Fig. 5 linear axis and Fig. 6 log axis scales from the archived protocol.
FIG5_SCALE = Decimal("442.502")
FIG5_TOL = Decimal("0.9325")
FIG6_SCALE = Decimal("15.6995")
FIG6_TOL = Decimal("0.2")


def poly(coeffs, x):
    acc = Decimal(0)
    for c in reversed(coeffs):
        acc = acc * x + Decimal(c)
    return acc


def bwracc(p):
    z = 1 - 2 * p
    wrong = (1 - 15 * z ** 7 + 15 * z ** 8 - z ** 15) / 32
    accept = (1 + 15 * z ** 8) / 16
    return wrong, accept


def error_map(letter, model, p):
    """Output conditional error of one round given input error p."""
    if model == "lead":
        c, d = LEAD_COEFF[letter]
        return c * p ** d
    if letter == "A":
        return poly(A_WRONG, p) / poly(A_ACCEPT, p)
    wrong, accept = bwracc(p)
    return wrong / accept


def acceptance(letter, p):
    a = poly(A_ACCEPT, p) if letter == "A" else bwracc(p)[1]
    if a <= 0:
        raise AssertionError(letter, p)
    return a


def schedule(seq, a_model, b_model):
    """Return (final_error, cost).

    Cost always uses the exact acceptance evaluated at the input error of each
    round; the error stream is exact/lead per the variant.
    """
    e = P0
    cost = Decimal(1)
    for letter in seq:
        model = a_model if letter == "A" else b_model
        cost *= Decimal(5 if letter == "A" else 15) / acceptance(letter, e)
        e = error_map(letter, model, e)
    return e, cost


def display_error(e):
    """One significant figure, round half up (protocol display rule)."""
    if e == 0:
        return e
    return round_sig(e, 1)


def round_sig(x, n):
    q = Decimal(1).scaleb(x.adjusted() - n + 1)
    return (x / q).to_integral_value(rounding=ROUND_HALF_UP) * q


def half_unit(v):
    return Decimal("0.5").scaleb(v.as_tuple().exponent)


def load_paper():
    rows = {}
    with open(DATA / "table1.csv", newline="") as stream:
        for r in csv.DictReader(stream):
            rows[r["sequence"]] = dict(paper_cost=Decimal(r["paper_cost"]),
                                       paper_error=Decimal(r["paper_error"]),
                                       paper_factor=Decimal(r["paper_factor"]))
    # Table I prints 9.0 (the numeric CSV may omit its trailing zero).
    rows["BAA"]["paper_factor"] = rows["BAA"]["paper_factor"].quantize(Decimal(".1"))
    return rows


def baseline(error, a_model, b_model):
    for i in range(1, MAX_B + 1):
        be, bc = schedule("B" * i, a_model, b_model)
        if be <= error:
            return "B" * i, bc
    return None, None


def evaluate(seq, paper, a_model, b_model, err_col=False):
    """Row comparison for one variant.

    err_col=True (err_col_lead): the reported error column is driven by the
    unified leading recursion, while cost, baseline selection and factor stay
    on the exact model.  All other variants use one error model throughout.
    """
    if err_col:
        e, cost = schedule(seq, "exact", "exact")
        blab, bcost = baseline(e, "exact", "exact")
        e_report, _ = schedule(seq, "lead", "lead")
    else:
        e, cost = schedule(seq, a_model, b_model)
        blab, bcost = baseline(e, a_model, b_model)
        e_report = e
    factor = bcost / cost if bcost is not None else None
    err_ok = display_error(e_report) == paper["paper_error"]
    cost_ok = abs(cost - paper["paper_cost"]) <= COST_TOL
    fac_ok = (factor is not None
              and abs(factor - paper["paper_factor"]) <= half_unit(paper["paper_factor"]))
    return dict(sequence=seq, error=e_report, cost=cost, display=display_error(e_report),
                baseline=blab, factor=factor, err_ok=err_ok, cost_ok=cost_ok,
                fac_ok=fac_ok, passed=err_ok and cost_ok and fac_ok)


def figure_crosscheck():
    """Exact vs leading error maps against the archived Fig. 5/6 values."""
    def run(fname, logaxis):
        rows = []
        with open(DATA / (fname + ".csv"), newline="") as stream:
            for r in csv.DictReader(stream):
                rows.append(dict(seq="" if r["sequence"] == "none"
                                 else r["sequence"],
                                 p=Decimal(r["p"]), paper=Decimal(r["paper"])))
        out = {"total": len(rows), "checked": 0, "skipped": 0,
               "exact_pass": 0, "lead_pass": 0}
        for r in rows:
            paper, p = r["paper"], r["p"]
            if logaxis and paper <= 0:
                out["skipped"] += 1
                continue
            exact = p
            lead = p
            for letter in r["seq"]:
                exact = error_map(letter, "exact", exact)
                lead = error_map(letter, "lead", lead)
            if logaxis and (exact <= 0 or lead <= 0):
                out["skipped"] += 1
                continue
            out["checked"] += 1
            if logaxis:
                de = decimal_log10(exact / paper) * FIG6_SCALE
                dl = decimal_log10(lead / paper) * FIG6_SCALE
                tol = FIG6_TOL
            else:
                de = (exact - paper) * FIG5_SCALE
                dl = (lead - paper) * FIG5_SCALE
                tol = FIG5_TOL
            out["exact_pass"] += abs(de) <= tol
            out["lead_pass"] += abs(dl) <= tol
            counts = out.setdefault("by_sequence", {}).setdefault(r["seq"] or "none", [0, 0, 0])
            counts[0] += 1
            counts[1] += abs(de) <= tol
            counts[2] += abs(dl) <= tol
        return out
    return {"figure5": run("figure5", False), "figure6": run("figure6", True)}


def decimal_log10(x):
    return x.ln() / Decimal(10).ln()


def leading_witnesses():
    """Leading coefficient of u_A and u_B from the exact polynomials."""
    p = Decimal(10) ** -30
    ua = poly(A_WRONG, p) / (p * p)
    # Extract the low powers directly, avoiding cancellation at small p.
    c0 = [((-2)**i * ((i == 0) - 15*comb(7,i) + 15*comb(8,i) - comb(15,i))) // 32
          for i in range(4)]
    return {"A_u_over_p2_at_1e-30": str(ua),
            "A_expected": 9,
            "B_p3_coeff": c0[3],
            "B_wrong_series_p_through_p3": c0}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--outdir", type=Path, required=True,
                    help="directory where metrics.json and comparison.csv are written")
    args = ap.parse_args()
    out = args.outdir
    out.mkdir(parents=True, exist_ok=True)

    paper = load_paper()

    rows = []
    summary = {}
    for label, a_model, b_model in VARIANTS:
        err_col = label == "err_col_lead"
        res = []
        for seq in SEQ_ORDER:
            rec = evaluate(seq, paper[seq], a_model, b_model, err_col)
            flt = dict(sequence=seq, variant=label,
                       paper_cost=float(paper[seq]["paper_cost"]),
                       cost=float(rec["cost"]),
                       cost_delta=float(rec["cost"] - paper[seq]["paper_cost"]),
                       cost_ok=rec["cost_ok"],
                       paper_error=float(paper[seq]["paper_error"]),
                       error=float(rec["error"]),
                       error_delta=float(rec["error"] - paper[seq]["paper_error"]),
                       error_display=float(rec["display"]),
                       error_ok=rec["err_ok"],
                       baseline=rec["baseline"] or "",
                       paper_factor=float(paper[seq]["paper_factor"]),
                       factor=float(rec["factor"]) if rec["factor"] is not None else "",
                       factor_delta=float(rec["factor"] - paper[seq]["paper_factor"])
                       if rec["factor"] is not None else "",
                       factor_ok=rec["fac_ok"],
                       passed=rec["passed"])
            res.append(flt)
        rows.extend(res)
        summary[label] = {
            "passed": sum(r["passed"] for r in res),
            "failed": [r["sequence"] for r in res if not r["passed"]],
            "error_column_passed": sum(r["error_ok"] for r in res),
            "error_column_failed": [r["sequence"] for r in res if not r["error_ok"]],
        }

    with (out / "comparison.csv").open("w", newline="") as stream:
        fieldnames = list(rows[0])
        w = csv.DictWriter(stream, fieldnames=fieldnames, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    figures = figure_crosscheck()
    metrics = {
        "protocol": {
            "source": "Meier, Eastin & Knill, arXiv:1204.4221v1 Sections III-V, Table I",
            "model": "independent Y errors p=0.01; ideal Clifford and measurement; "
                     "A=10->2 (u=9p^2-56p^3+..., e=u/a), B=15->1 (u=35p^3+...); "
                     "per-round conditional single-output error; large-batch "
                     "grouping; cost=(inputs/outputs)/accept per round with "
                     "exact acceptance (5/acc for A, 15/acc for B).",
            "p": str(P0),
            "rows": len(SEQ_ORDER),
            "baseline": "shortest pure-B prefix with error <= row error (same "
                        "error model), cost of that prefix / cost of the row",
            "selection": "fixed ten rows of Table I; no per-row rule choice",
            "tolerances": {"cost": str(COST_TOL),
                           "error_display": "round half up to one significant figure",
                           "factor": "half of last printed digit"},
        },
        "leading_terms": leading_witnesses(),
        "variants": summary,
        "figure_crosscheck": figures,
        "findings": {
            "exact_passed": summary["exact"]["passed"],
            "unified_lead_passed": summary["lead"]["passed"],
            "unified_lead_error_column": summary["lead"]["error_column_passed"],
            "a_lead_passed": summary["a_lead"]["passed"],
            "b_lead_passed": summary["b_lead"]["passed"],
            "err_col_lead_passed": summary["err_col_lead"]["passed"],
            "aaaa_cost_fails_in_all_variants": all(
                "AAAA" in summary[v]["failed"] for v in
                ("exact", "lead", "a_lead", "b_lead", "err_col_lead")),
            "a_lead_error_column_matches_all_rows": (
                summary["a_lead"]["error_column_passed"] == len(SEQ_ORDER)),
            "figures_need_exact_polynomials": (
                figures["figure5"]["exact_pass"] > figures["figure5"]["lead_pass"]
                and figures["figure6"]["exact_pass"] > figures["figure6"]["lead_pass"]),
        },
    }
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")


if __name__ == "__main__":
    main()
