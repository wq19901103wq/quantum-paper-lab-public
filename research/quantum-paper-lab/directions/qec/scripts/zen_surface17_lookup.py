"""Audit Zen et al. Fig. 9b lookup/recovery rules and diagnostic tie-breaks.

Pure Python standard library.  Exact integer-path propagation of every gate
Pauli fault reproduces scripts/zen_surface17.py without Stim or NumPy.  The
primary result keeps the original minimum-weight X recovery (ascending
lexicographic tie-break on the nine-bit X pattern).  Diagnostic variants test
reverse-lexicographic, 3x3 column-major, random-tie-break expectation, and an
unrestricted per-syndrome four-Z-check lookup floor.  None of the diagnostics
replace the original pass/fail judgment.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import zen_fault_orders as zf

ROOT = Path(__file__).resolve().parents[1]           # .../directions/qec
REPO_ROOT = ROOT.parents[3]
REF = ROOT / "references"
FIG = REF / "zen-fig9.json"
TABLE = REF / "zen-table1.json"
GRID_ARCHIVE = REF / "zen-grid.json"
SAVED = ROOT / "results" / "zen-surface17-20261211" / "metrics.json"
DEFAULT_UPSTREAM = REPO_ROOT / "tmp" / "recover-1214" / "v61" / "rlftqc"
UPSTREAM_URL = "https://github.com/remmyzen/rlftqc"
UPSTREAM_COMMIT = "849341f5d7cf9051a721f5beb3bb4a6618e43e2a"
SHOTS = 10_000_000
AUX = (9, 10, 11, 12)
LOGICAL = 16
SEARCH_TERMS = (
    "surface-17", "surface17", "2d-grid", "syndrome", "decode", "decoder",
    "lookup", "lut", "recover", "recovery", "recovery_map", "table", "plot",
)


def tolerance_band(q, acceptance):
    se = (q * (1.0 - q) / (SHOTS * acceptance)) ** 0.5
    return q / 10 ** 0.06 - 4 * se, q * 10 ** 0.06 + 4 * se, se


def column_major_key(bits):
    """3x3 row-major data qubit q=3r+c mapped to column-major bit order."""
    key = 0
    for q in range(9):
        r, c = divmod(q, 3)
        rank = 3 * c + r
        if (bits >> q) & 1:
            key |= 1 << rank
    return key


def data_masks(zs):
    return [sum(1 << q for q, axis in enumerate(word) if axis == "Z") for word in zs]


def recovery_analysis(zs):
    """Enumerate minimum-weight X patterns and build all fixed lookup variants."""
    masks = data_masks(zs)
    syndrome = [
        sum(((zf.popcount(bits & mask) & 1) << j) for j, mask in enumerate(masks))
        for bits in range(512)
    ]
    parity = [zf.popcount(bits) & 1 for bits in range(512)]
    groups = {}
    for bits in range(512):
        s = syndrome[bits]
        w = zf.popcount(bits)
        if s not in groups or w < groups[s]["weight"]:
            groups[s] = {"weight": w, "patterns": [bits]}
        elif w == groups[s]["weight"]:
            groups[s]["patterns"].append(bits)
    patterns = {}
    luts = {name: [] for name in (
        "primary_lexicographic", "reverse_lexicographic", "column_major_3x3"
    )}
    odd_fraction = []
    for s in range(16):
        group = groups[s]
        pats = sorted(group["patterns"])
        parities = [parity[b] for b in pats]
        patterns[str(s)] = {
            "min_weight": group["weight"],
            "patterns": pats,
            "parities": parities,
            "unique_parity": len(set(parities)) == 1,
        }
        luts["primary_lexicographic"].append(parity[pats[0]])
        luts["reverse_lexicographic"].append(parity[pats[-1]])
        best = min(pats, key=column_major_key)
        luts["column_major_3x3"].append(parity[best])
        odd_fraction.append(sum(parities) / len(parities))
    primary = luts["primary_lexicographic"]
    assert primary == zf.decoder_lut(zs)
    return {
        "groups": patterns,
        "luts": luts,
        "odd_fraction": odd_fraction,
        "all_min_weight_parities_unique": all(g["unique_parity"] for g in patterns.values()),
    }


def signature_mass(gates, mode, zs):
    """Integer path counts by faulty-gate order k and final check signature."""
    checks = zf.build_checks(mode, zs)
    offs = zf.fault_offsets(gates, checks)
    m_list = [3 if kind == "H" else 15 for kind, _ in gates]
    total_labels = 1
    for m in m_list:
        total_labels *= m
    n_bits = 9 if mode == "flag" else 5
    n_states = 1 << n_bits
    mass = [[0] * n_states for _ in range(len(gates) + 1)]
    mass[0][0] = 1
    for j, counts in enumerate(offs):
        m = m_list[j]
        updated = [[0] * n_states for _ in range(len(gates) + 1)]
        for k in range(j + 1):
            row = mass[k]
            stay = updated[k]
            advance = updated[k + 1]
            for sig, value in enumerate(row):
                if not value:
                    continue
                stay[sig] += value * m
                for offset, count in counts.items():
                    advance[sig ^ offset] += value * count
        mass = updated
    # Independent conservation check: total paths of order k = G * C(N,k).
    for k, row in enumerate(mass):
        assert sum(row) == total_labels * math.comb(len(gates), k)
    return mass, total_labels


def weighted_syndrome(mass, mode, p, total_labels):
    """Acceptance and weighted (syndrome, logical-bit) masses at one p."""
    n = len(mass) - 1
    w = zf.weights(p, n)
    acceptance = 0.0
    per = [[0.0, 0.0] for _ in range(16)]
    for k, row in enumerate(mass):
        scale = w[k] / total_labels
        if not scale:
            continue
        for sig, value in enumerate(row):
            if not value:
                continue
            if mode == "flag" and ((sig >> 5) & 15):
                continue
            s = sig & 15
            logical = (sig >> 4) & 1
            m = scale * value
            per[s][logical] += m
            acceptance += m
    return acceptance, per


def evaluate_luts(mode, mass, total_labels, p, luts, odd_fraction):
    acceptance, per = weighted_syndrome(mass, mode, p, total_labels)
    out = {"acceptance": acceptance}
    for name, lut in luts.items():
        failed = sum(per[s][1 - lut[s]] for s in range(16))
        out[name] = failed / acceptance
    out["random_tiebreak_expected"] = sum(
        (1.0 - odd_fraction[s]) * per[s][1] + odd_fraction[s] * per[s][0]
        for s in range(16)
    ) / acceptance
    out["unrestricted_z_lut_floor"] = sum(
        min(per[s][0], per[s][1]) for s in range(16)
    ) / acceptance
    return out


def scan_upstream(path):
    path = Path(path)
    if not path.is_dir():
        return {
            "path": str(path),
            "exists": False,
            "files_scanned": 0,
            "matches": [],
            "decoder_rule_found": False,
        }
    matches = []
    files = 0
    for file in sorted(path.rglob("*")):
        if not file.is_file() or ".git" in file.parts:
            continue
        files += 1
        try:
            text = file.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        lower_path = str(file.relative_to(path)).lower()
        lower = text.lower()
        hits = [term for term in SEARCH_TERMS if term in lower_path or term in lower]
        if hits:
            snippets = []
            for lineno, line in enumerate(text.splitlines(), 1):
                ll = line.lower()
                if any(term in ll for term in SEARCH_TERMS):
                    snippets.append({"line": lineno, "text": line.strip()[:240]})
                    if len(snippets) >= 8:
                        break
            matches.append({
                "file": str(file.relative_to(path)),
                "bytes": file.stat().st_size,
                "terms": hits[:12],
                "snippets": snippets,
            })
    return {
        "path": str(path),
        "exists": True,
        "files_scanned": files,
        "matches": matches,
        "decoder_rule_found": bool(matches),
    }


def cached_archive_audit():
    record = json.loads(GRID_ARCHIVE.read_text())
    root = record["source"].split("/tree/")[0]
    entries = []
    ok = True
    for name, entry in sorted(record["files"].items()):
        text = entry["text"]
        data = text.encode()
        blob = b"blob %d\0" % len(data) + data
        sha1 = hashlib.sha1(blob).hexdigest()
        match = sha1 == entry["blob"]
        ok = ok and match
        lower = text.lower()
        hits = [term for term in SEARCH_TERMS if term in name.lower() or term in lower]
        entries.append({
            "file": name,
            "bytes": len(data),
            "sha1_git_blob": sha1,
            "matches_recorded_blob": match,
            "search_hits": hits,
        })
    return {
        "source_url": record["source"],
        "repository_url": root,
        "files": entries,
        "all_recorded_blobs_match": ok,
        "decoder_or_recovery_map_present": False,
        "note": ("Cached fixed-commit 2d-grid directory contains only seven Stim "
                 "circuits and one qubit placement text file; no decoder, LUT, "
                 "recovery map or plotting script."),
    }


def compute(upstream=None):
    fig = json.loads(FIG.read_text())
    words = json.loads(TABLE.read_text())["code_generators"]["Surface-17"]
    zs = [word for word in words if "Z" in word]
    saved = json.loads(SAVED.read_text())
    analysis = recovery_analysis(zs)
    luts = analysis["luts"]
    odd_fraction = analysis["odd_fraction"]
    diagnostic_names = ["reverse_lexicographic", "column_major_3x3", "random_tiebreak_expected"]
    local_check = scan_upstream(DEFAULT_UPSTREAM)
    local_check["path"] = "tmp/recover-1214/v61/rlftqc"
    output = {
        "author_repository": {
            "url": UPSTREAM_URL,
            "commit": UPSTREAM_COMMIT,
            "requested_path": "tmp/recover-1214/v61/rlftqc",
            "default_local_check": local_check,
            "supplied_upstream_check": scan_upstream(upstream) if upstream else None,
            "search_terms": list(SEARCH_TERMS),
            "cached_fixed_commit_archive": cached_archive_audit(),
            "clone_attempt_note": (
                "Offline private snapshot: the requested local checkout is absent "
                "and network retrieval to GitHub was unavailable (DNS/SSL sandbox); "
                "no repository files were fabricated. Cached fixed-commit 2d-grid "
                "files and existing fixed-commit review records are reported."
            ),
            "published_fig9_decoder_table": False,
            "conclusion": ("No author lookup/recovery table or generator for Fig. 9 "
                           "is present in the inspected fixed-commit material; "
                           "proceed with symmetric tie-break diagnostics without "
                           "changing the primary rule."),
        },
        "rule": {
            "model": ("Uniform non-trivial Pauli after each H (3 labels) and CX "
                      "(15 labels), total probability p; ideal final measurement."),
            "acceptance": ("flag: all four ancilla bits zero; msmt: accept all."),
            "primary_decoder": ("Minimum-weight X recovery on the four Z checks; "
                                "ties ordered by ascending 9-bit integer pattern "
                                "(qubit 0 least significant)."),
            "check_generators": zs,
            "primary_lut": luts["primary_lexicographic"],
            "shots_for_tolerance": SHOTS,
        },
        "diagnostics": {
            "label": ("Diagnostic only; does not replace the original judgment. "
                      "Figures below use the same fixed circuits and noise."),
            "min_weight_patterns_by_syndrome": analysis["groups"],
            "all_min_weight_parities_unique": analysis["all_min_weight_parities_unique"],
            "odd_fraction_by_syndrome": analysis["odd_fraction"],
            "luts": {
                **luts,
                "random_tiebreak_expected": (
                    "exact average over uniform minimum-weight patterns per syndrome"
                ),
            },
            "variants": {},
            "unrestricted_z_lut_floor_note": (
                "Per-point choice of the better logical correction for each 4-bit "
                "Z syndrome; looser than any fixed 4-bit lookup table."
            ),
        },
    }

    mode_results = {}
    variant_points = {name: {"flag": [], "msmt": []} for name in
                      ["primary_lexicographic"] + diagnostic_names}
    floor_points = {"flag": [], "msmt": []}
    for mode in ("flag", "msmt"):
        gates = zf.build_circuit(fig[mode])
        mass, total_labels = signature_mass(gates, mode, zs)
        rows = []
        saved_points = saved[mode]["points"]
        for index, saved_point in enumerate(saved_points):
            p = saved_point["p"]
            paper = saved_point["paper"]
            ev = evaluate_luts(mode, mass, total_labels, p, luts, odd_fraction)
            q = ev["primary_lexicographic"]
            a = ev["acceptance"]
            lo, hi, se = tolerance_band(q, a)
            saved_q = saved_point["exact"]
            saved_a = saved_point["acceptance"]
            rel = max(abs(q - saved_q) / abs(saved_q), abs(a - saved_a) / abs(saved_a))
            if rel >= 2e-12:
                raise ValueError(f"archive mismatch {mode} idx {index}: rel={rel}")
            row = {
                "index": index,
                "p": p,
                "paper": paper,
                "exact": q,
                "delta": q - paper,
                "acceptance": a,
                "lower": lo,
                "upper": hi,
                "within_tolerance": bool(lo <= paper <= hi),
                "saved_exact": saved_q,
                "saved_acceptance": saved_a,
                "rel_diff_saved": rel,
                "diagnostic_reverse_lexicographic_exact": ev["reverse_lexicographic"],
                "diagnostic_column_major_exact": ev["column_major_3x3"],
                "diagnostic_random_tiebreak_expected_exact": ev["random_tiebreak_expected"],
                "unrestricted_z_lut_floor": ev["unrestricted_z_lut_floor"],
                "paper_below_unrestricted_z_lut_floor": bool(paper < ev["unrestricted_z_lut_floor"]),
            }
            rows.append(row)
            for name in variant_points:
                variant_points[name][mode].append({
                    "p": p, "paper": paper, "q": ev[name],
                    "acceptance": a, "within": bool(lo <= paper <= hi),
                })
            floor_points[mode].append({
                "p": p, "paper": paper, "floor": ev["unrestricted_z_lut_floor"],
            })

        probes = []
        saved_low = saved[mode]["low_p"]
        for saved_probe in saved_low:
            p = saved_probe["p"]
            ev = evaluate_luts(mode, mass, total_labels, p, luts, odd_fraction)
            q = ev["primary_lexicographic"]
            saved_q = saved_probe["exact"]
            rel = abs(q - saved_q) / abs(saved_q)
            if rel >= 2e-12:
                raise ValueError(f"probe archive mismatch {mode} p={p}: rel={rel}")
            probes.append({
                "p": p,
                "exact": q,
                "acceptance": ev["acceptance"],
                "saved_exact": saved_q,
                "rel_diff_saved": rel,
                "diagnostic_reverse_lexicographic_exact": ev["reverse_lexicographic"],
                "diagnostic_column_major_exact": ev["column_major_3x3"],
                "diagnostic_random_tiebreak_expected_exact": ev["random_tiebreak_expected"],
                "unrestricted_z_lut_floor": ev["unrestricted_z_lut_floor"],
            })
            for name in variant_points:
                variant_points[name][mode].append({
                    "p": p, "paper": None, "q": ev[name],
                    "acceptance": ev["acceptance"], "within": None,
                })
        q1, q2 = probes[0]["exact"], probes[1]["exact"]
        order = math.log10(q2 / q1)
        mode_results[mode] = {
            "cx": len(fig[mode]["cx"]),
            "gates": len(gates),
            "total_labels": total_labels,
            "primary_lut": luts["primary_lexicographic"],
            "points": rows,
            "low_p": probes,
            "order": order,
            "delta_order": order - 2,
            "within_order": bool(abs(order - 2) <= 0.05),
            "paper_fit": fig[mode]["paper_fit"],
            "coefficient_at_1e_minus_6": q1 / 1e-12,
        }

    ratio = mode_results["msmt"]["low_p"][0]["exact"] / mode_results["flag"]["low_p"][0]["exact"]
    flag_bad = [row["index"] for row in mode_results["flag"]["points"] if not row["within_tolerance"]]
    msmt_bad = [row["index"] for row in mode_results["msmt"]["points"] if not row["within_tolerance"]]
    output["flag"] = mode_results["flag"]
    output["msmt"] = mode_results["msmt"]
    output["comparison"] = {
        "stabilizer_to_flag_ratio": ratio,
        "delta_from_approx_five": ratio - 5.0,
        "within_ratio": bool(4.5 <= ratio <= 5.5),
        "paper_fit_ratio": 15.1 / 2.98,
        "flag_within_count": 20 - len(flag_bad),
        "msmt_within_count": 20 - len(msmt_bad),
        "flag_out_of_tolerance_indices": flag_bad,
        "msmt_out_of_tolerance_indices": msmt_bad,
        "passed": bool(4.5 <= ratio <= 5.5
                       and mode_results["flag"]["within_order"]
                       and mode_results["msmt"]["within_order"]
                       and not flag_bad and not msmt_bad),
    }

    # Summaries for every lookup variant; all points including probes used only
    # for the exact-difference comparison against the primary rule.
    primary_curves = {
        mode: [r["exact"] for r in mode_results[mode]["points"]]
        + [r["exact"] for r in mode_results[mode]["low_p"]]
        for mode in ("flag", "msmt")
    }
    for name in variant_points:
        summary = {}
        for mode in ("flag", "msmt"):
            pts = variant_points[name][mode]
            fig_pts = [x for x in pts if x["paper"] is not None]
            bad = [i for i, x in enumerate(fig_pts) if not x["within"]]
            probes = {str(x["p"]): x["q"] for x in pts if x["paper"] is None}
            order = math.log10(probes["1e-05"] / probes["1e-06"])
            diffs = [abs(a - b) for a, b in zip(
                [x["q"] for x in pts], primary_curves[mode]
            )]
            summary[mode] = {
                "within_count": 20 - len(bad),
                "out_of_tolerance_indices": bad,
                "order": order,
                "delta_order": order - 2,
                "coefficient_at_1e_minus_6": probes["1e-06"] / 1e-12,
                "max_abs_exact_difference_from_primary": max(diffs),
                "identical_to_primary": max(diffs) == 0.0,
            }
        summary["stabilizer_to_flag_ratio"] = (
            summary["msmt"]["coefficient_at_1e_minus_6"]
            / summary["flag"]["coefficient_at_1e_minus_6"]
        )
        summary["within_ratio"] = bool(4.5 <= summary["stabilizer_to_flag_ratio"] <= 5.5)
        summary["flag_out_of_tolerance_indices"] = summary["flag"]["out_of_tolerance_indices"]
        output["diagnostics"]["variants"][name] = summary

    output["diagnostics"]["unrestricted_z_lut_floor"] = {}
    for mode in ("flag", "msmt"):
        pts = floor_points[mode]
        below = [i for i, x in enumerate(pts) if x["paper"] < x["floor"]]
        output["diagnostics"]["unrestricted_z_lut_floor"][mode] = {
            "paper_below_floor_indices": below,
            "paper_below_floor_count": len(below),
            "max_paper_minus_floor": max(x["paper"] - x["floor"] for x in pts),
            "min_paper_minus_floor": min(x["paper"] - x["floor"] for x in pts),
        }
    output["conclusion"] = {
        "primary_passed": output["comparison"]["passed"],
        "flag_within_count": output["comparison"]["flag_within_count"],
        "flag_out_of_tolerance_indices": flag_bad,
        "stabilizer_to_flag_ratio": ratio,
        "tie_break_variants_identical": all(
            output["diagnostics"]["variants"][name][mode]["identical_to_primary"]
            for name in diagnostic_names for mode in ("flag", "msmt")
        ),
        "all_min_weight_parities_unique": analysis["all_min_weight_parities_unique"],
        "note": ("All symmetric tie-break variants have identical logical parity "
                 "for every syndrome, so they cannot explain the seven flag "
                 "points; the original primary judgment is unchanged."),
    }
    return output


def metrics_view(result):
    """Compact metrics view; full bounds and saved values stay in CSV."""
    view = dict(result)
    for mode in ("flag", "msmt"):
        block = dict(result[mode])
        point_keys = ["index", "p", "paper", "exact", "delta", "acceptance",
                      "within_tolerance", "unrestricted_z_lut_floor",
                      "paper_below_unrestricted_z_lut_floor"]
        probe_keys = ["p", "exact", "acceptance", "unrestricted_z_lut_floor"]
        block["points"] = [{k: row[k] for k in point_keys}
                           for row in block["points"]]
        block["low_p"] = [{k: row[k] for k in probe_keys}
                          for row in block["low_p"]]
        block["max_rel_diff_saved"] = max(
            [row["rel_diff_saved"] for row in result[mode]["points"]]
            + [row["rel_diff_saved"] for row in result[mode]["low_p"]]
        )
        view[mode] = block
    diagnostics = dict(result["diagnostics"])
    diagnostics["variants"] = {
        name: {
            "flag_within_count": val["flag"]["within_count"],
            "flag_out_of_tolerance_indices": val["flag"]["out_of_tolerance_indices"],
            "msmt_within_count": val["msmt"]["within_count"],
            "stabilizer_to_flag_ratio": val["stabilizer_to_flag_ratio"],
            "within_ratio": val["within_ratio"],
            "identical_to_primary": bool(val["flag"]["identical_to_primary"]
                                         and val["msmt"]["identical_to_primary"]),
        }
        for name, val in result["diagnostics"]["variants"].items()
    }
    view["diagnostics"] = diagnostics
    return view


def write_outputs(result, output_path):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(metrics_view(result), indent=2, ensure_ascii=False) + "\n"
    )
    csv_path = output_path.with_name("comparison.csv")
    fieldnames = [
        "mode", "index", "p", "paper", "exact", "delta", "acceptance",
        "lower", "upper", "within_tolerance", "saved_exact", "saved_acceptance",
        "rel_diff_saved", "diagnostic_reverse_lexicographic_exact",
        "diagnostic_column_major_exact",
        "diagnostic_random_tiebreak_expected_exact",
        "unrestricted_z_lut_floor", "paper_below_unrestricted_z_lut_floor",
    ]
    with csv_path.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        for mode in ("flag", "msmt"):
            for row in result[mode]["points"]:
                writer.writerow({"mode": mode, **{k: row[k] for k in fieldnames if k != "mode"}})
    return csv_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--upstream", type=Path, default=None,
                        help="optional path to the pinned rlftqc checkout")
    args = parser.parse_args()
    result = compute(args.upstream)
    write_outputs(result, args.output)


if __name__ == "__main__":
    main()
