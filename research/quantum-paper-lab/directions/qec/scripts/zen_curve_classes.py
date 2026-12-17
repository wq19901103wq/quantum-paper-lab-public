"""Exact polynomial identity classes among archived Zen Fig. 9 candidates."""

import argparse
import csv
import json
import math
from functools import lru_cache
from pathlib import Path

import zen_orders as zo
import zen_fault_orders as zf
import zen_surface17_lookup as audit

ROOT = Path(__file__).resolve().parents[1]
FIG = json.loads((ROOT / "references/zen-fig9.json").read_text())
TABLE = json.loads((ROOT / "references/zen-table1.json").read_text())
ARCHIVE = ROOT / "results/zen-joint-recovery-20261218/metrics.json"
GRID = ROOT / "results/zen-grid-20261215/comparison.csv"
ZS = [w for w in TABLE["code_generators"]["Surface-17"] if "Z" in w]


@lru_cache(maxsize=1024)
def _expanded(values):
    """Expand sum_k values[k] p^k (1-p)^(N-k), in integer monomials."""
    n = len(values) - 1
    out = [0] * (n + 1)
    for k, value in enumerate(values):
        for j in range(n - k + 1):
            out[k + j] += value * math.comb(n - k, j) * (-1 if j & 1 else 1)
    return tuple(out)


def _poly_by_order(values):
    return _expanded(tuple(values))


def _mul(a, b):
    out = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            out[i + j] += x * y
    return tuple(out)


@lru_cache(maxsize=2)
def _mass(gates, mode):
    return audit.signature_mass(gates, mode, ZS)[0]


def _curves(gates, mode, table):
    mass = _mass(tuple(gates), mode)
    n = len(gates)
    acc = [0] * (n + 1)
    fail = [0] * (n + 1)
    for k, row in enumerate(mass):
        for sig, count in enumerate(row):
            if mode == "flag" and ((sig >> 5) & 15):
                continue
            syn, logical = sig & 15, (sig >> 4) & 1
            acc[k] += count
            if logical != ((table >> syn) & 1):
                fail[k] += count
    return tuple(acc), tuple(fail)


def _same_ratio(a, b):
    aa, af = a
    ba, bf = b
    return _mul(_poly_by_order(af), _poly_by_order(ba)) == _mul(
        _poly_by_order(bf), _poly_by_order(aa)
    )


def _same_poly(a, b):
    return _poly_by_order(a) == _poly_by_order(b)


def _paper_rows():
    with GRID.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return {
        name: [r for r in rows if r["circuit"] == name] for name in ("flag", "msmt")
    }


def _probabilities(curve, p):
    accept, fail = curve
    weights = zf.weights(p, len(accept) - 1)
    a = math.fsum(x * w for x, w in zip(accept, weights))
    return a / accept[0], math.fsum(x * w for x, w in zip(fail, weights)) / a


def _check_points(curves, rows, expected, printed=False):
    probes = {}
    for mode, curve in curves.items():
        count = 0
        for row in rows[mode]:
            a, q = _probabilities(curve, float(row["p"]))
            lo, hi, _ = audit.tolerance_band(q, a)
            count += int(lo <= float(row["paper"]) <= hi)
            if printed and abs(q - float(row["exact"])) > 1e-12:
                raise ValueError("printed curve mismatch")
        q0, q1 = [_probabilities(curve, p)[1] for p in (1e-6, 1e-5)]
        probes[mode] = q0
        if (
            count != expected[mode + "_points"]
            or abs(math.log10(q1 / q0) - expected[mode + "_slope"]) > 1e-10
        ):
            raise ValueError("point count or slope mismatch")
    key = "low_noise_ratio_msmt_over_flag" if printed else "ratio"
    if abs(probes["msmt"] / probes["flag"] - expected[key]) > 1e-10:
        raise ValueError("low noise ratio mismatch")


def run():
    archive = json.loads(ARCHIVE.read_text())
    hits = archive["joint"]["hits"]
    classes = {x["class"] for x in hits}
    archived_classes = {x["class"]: x for x in archive["joint"]["per_class"]}
    orders = {}
    for cls in classes:
        saved = archived_classes[cls]
        gates, count = zo.schedules(
            tuple(map(int, saved["fan10"])),
            tuple(map(int, saved["fan11"])),
            tuple(saved["shared"]),
        )
        if not count:
            raise ValueError(f"archived class {cls} has no valid schedule")
        orders[cls] = gates
    rows = _paper_rows()
    expected = {(r["class"], int(r["table"], 16)): r for r in hits}
    representatives = []
    for cls in sorted(classes):
        gates = orders[cls]
        flag_cx = dict(FIG["flag"], cx=gates)
        for table in sorted({int(h["table"], 16) for h in hits if h["class"] == cls}):
            curves = {
                "flag": _curves(zf.build_circuit(flag_cx), "flag", table),
                "msmt": _curves(zf.build_circuit(FIG["msmt"]), "msmt", table),
            }
            _check_points(curves, rows, expected[(cls, table)])
            representatives.append({"class": cls, "table": table, "curves": curves})
    groups = []
    for rep in representatives:
        found = None
        for group in groups:
            other = group["rep"]
            if all(
                _same_ratio(rep["curves"][m], other["curves"][m])
                for m in ("flag", "msmt")
            ):
                found = group
                break
        if found is None:
            groups.append({"rep": rep, "members": [rep]})
        else:
            found["members"].append(rep)
    # Check acceptance separately from conditional errors.
    for group in groups:
        rep = group["rep"]
        group["acceptance_same_members"] = {
            m: sum(
                _same_poly(rep["curves"][m][0], x["curves"][m][0])
                for x in group["members"]
            )
            for m in ("flag", "msmt")
        }

    printed = archive["printed_order_original_table"]
    printed_table = int(printed["table"], 16)
    printed_cls = printed["class"]

    # Include printed pair even though it is not one of the 384 accepted hits.
    printed_curves = {
        "flag": _curves(zf.build_circuit(FIG["flag"]), "flag", printed_table),
        "msmt": _curves(zf.build_circuit(FIG["msmt"]), "msmt", printed_table),
    }
    _check_points(printed_curves, rows, printed, True)
    printed_same = []
    for grp in groups:
        if all(
            _same_ratio(printed_curves[m], grp["rep"]["curves"][m])
            for m in ("flag", "msmt")
        ):
            printed_same = grp["members"]
            break
    acceptance_signatures = {
        mode: {_poly_by_order(item["curves"][mode][0]) for item in representatives}
        for mode in ("flag", "msmt")
    }
    # Figure anchors, slopes and low-noise multiplier use existing exact archive rows.
    return {
        "scope": "exact integer-polynomial identity across the 384 archived qualifying class/table combinations",
        "paper_reproduced": False,
        "archived_candidate_pairs": len(hits),
        "candidate_curve_pair_classes": len(groups),
        "largest_exact_identity_class": max(len(g["members"]) for g in groups),
        "identity_class_size_distribution": {
            str(n): sum(len(g["members"]) == n for g in groups)
            for n in sorted({len(g["members"]) for g in groups})
        },
        "distinct_acceptance_polynomials_among_384": {
            mode: len(acceptance_signatures[mode]) for mode in ("flag", "msmt")
        },
        "identity_classes": [
            {
                "size": len(g["members"]),
                "members": [
                    {"class": x["class"], "table": f"0x{x['table']:04x}"}
                    for x in g["members"]
                ],
                "acceptance_equal_to_representative": g["acceptance_same_members"],
            }
            for g in groups
        ],
        "printed_combination": {
            "class": printed_cls,
            "table": printed["table"],
            "flag_points_20": printed["flag_points"],
            "msmt_points_20": printed["msmt_points"],
            "flag_slope": printed["flag_slope"],
            "msmt_slope": printed["msmt_slope"],
            "paper_fit_coefficients": {
                "flag": 2.98,
                "msmt": 15.1,
                "ratio": 15.1 / 2.98,
            },
            "local_low_noise_ratio": printed["low_noise_ratio_msmt_over_flag"],
            "point_comparison": [
                {
                    "circuit": mode,
                    "points": len(rows[mode]),
                    "within_original_tolerance": sum(
                        r["within"] == "True" for r in rows[mode]
                    ),
                    "rows": [
                        {
                            "p": float(r["p"]),
                            "paper": float(r["paper"]),
                            "local": float(r["exact"]),
                            "delta": float(r["exact"]) - float(r["paper"]),
                            "within_original_tolerance": r["within"] == "True",
                        }
                        for r in rows[mode]
                    ],
                }
                for mode in ("flag", "msmt")
            ],
        },
        "printed_curve_pair_matches_candidate_count": len(printed_same),
        "method": "Polynomial coefficients are integer fault-path counts. Conditional curves are identified only by exact cross multiplication of integer numerator/acceptance polynomials; no floating-point clustering.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    out = parser.parse_args().output
    data = run()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with out.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "curve_pair_id",
                "class",
                "table",
                "exact_class_size",
                "flag_acceptance_equal_count",
                "msmt_acceptance_equal_count",
            ]
        )
        for group_id, group in enumerate(data["identity_classes"], 1):
            for member in group["members"]:
                w.writerow(
                    [
                        group_id,
                        member["class"],
                        member["table"],
                        group["size"],
                        group["acceptance_equal_to_representative"]["flag"],
                        group["acceptance_equal_to_representative"]["msmt"],
                    ]
                )


if __name__ == "__main__":
    main()
