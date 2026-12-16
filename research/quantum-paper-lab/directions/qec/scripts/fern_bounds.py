"""Offline Table VII/VIII comparison from existing Fern--Whaley thresholds.

No roots or old experiments are recomputed.  Table VIII is the physical Pauli
channel entropy at each selected unrounded local threshold, not the entropy at
the paper's printed threshold and not a concatenated logical entropy.
"""

import argparse
import csv
import json
import math
from pathlib import Path

import fern_whaley as fw


QEC = Path(__file__).resolve().parents[1]
CHANNELS = ("depolarizing", "independent", "two_pauli")
METHODS = ("Hashing", "Bit flip", "Bit/phase")
TABLE_VII = (
    (6.30965616, 11.00278644, 11.35460976),
    (6.34520294, 11.21074102, 11.33392680),
    (6.37338273, 11.27458434, 11.39425214),
)
TABLE_VIII = (
    (1.0, 1.0, 1.0),
    (1.00392304, 1.01248000, 0.99885469),
    (1.00702529, 1.01628620, 1.00219124),
)
THRESHOLD_TOLERANCE = 5e-9  # percentage points
HASHING_ENTROPY_TOLERANCE = 1e-12  # bits: theoretical equality
ENTROPY_TOLERANCE = 5e-9  # bits
SOURCE_URL = "https://arxiv.org/pdf/0708.1597v3#page=7"


def read_comparison(run):
    """Read an archived CSV without executing its producing script."""
    path = QEC / "results" / (run + "-20261217") / "comparison.csv"
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def physical_shannon_entropy(channel, p):
    """Return H(pI,pX,pY,pZ) in bits at probability p (not percent)."""
    probabilities = fw.channel_probs(channel, p)
    return entropy_bits(probabilities)


def entropy_bits(probabilities):
    return -math.fsum(x * math.log2(x) for x in probabilities if x > 0)


def selection(method, channel, threshold_percent, code, run, source_row, scope,
              table_iii_paper=None):
    return dict(method=method, channel=channel, channel_index=CHANNELS.index(channel),
                threshold_percent=threshold_percent, code=code,
                source_run="results/" + run + "-20261217/comparison.csv",
                source_row=source_row, selection_scope=scope,
                table_iii_paper_percent=table_iii_paper)


def choose_thresholds():
    """Select exactly the archived candidates fixed in protocol.md."""
    whaley = read_comparison("fern-whaley")
    selected = []
    for index, channel in enumerate(CHANNELS):
        name = fw.COLUMNS[index][0]
        rows = [r for r in whaley if r["column"] == name]
        direct = next(r for r in rows if r["n"] == "1")
        finite = [r for r in rows if r["n"].isdigit() and 2 <= int(r["n"]) <= 9]
        if {int(r["n"]) for r in finite} != set(range(2, 10)):
            raise ValueError(f"incomplete Table III column: {name}")
        best = max(finite, key=lambda r: float(r["calculated"]))
        selected.extend((
            selection("Hashing", channel, float(direct["calculated"]), "n=1",
                      "fern-whaley", "Table III, n=1", "n=1 only",
                      float(direct["paper"])),
            selection("Bit flip", channel, float(best["calculated"]),
                      "n=" + best["n"], "fern-whaley",
                      "Table III, n=" + best["n"],
                      "independent maximum over n=2..9", float(best["paper"])),
        ))

    depol = [r for r in read_comparison("fern-depolarizing") if r["inner"] == "5" and (
        (r["kind"] == "table_V" and int(r["outer"]) in (1, 5, 16, 51)) or
        (r["kind"] == "figure_2" and 20 <= int(r["outer"]) <= 100))]
    best = max(depol, key=lambda r: float(r["calculated_p"]))
    selected.append(selection(
        "Bit/phase", "depolarizing", 100 * float(best["calculated_p"]),
        f"n1=5,n2={best['outer']}", "fern-depolarizing",
        f"{best['kind']}, method={best['method']}",
        "inner=5; Table V outer=1,5,16,51 and Fig.2 outer=20..100"))

    independent = [r for r in read_comparison("fern-independent")
                   if r["scan_best_percent"] and 1 <= int(r["n1"]) <= 8
                   and 1 <= int(r["scan_best_n2"]) <= 256]
    best = max(independent, key=lambda r: float(r["scan_best_percent"]))
    selected.append(selection(
        "Bit/phase", "independent", float(best["scan_best_percent"]),
        f"n1={best['n1']},n2={best['scan_best_n2']}", "fern-independent",
        f"per-inner maximum, n1={best['n1']}",
        "maximum of eight per-n1 maxima; n1=1..8, each n2=1..256"))

    two_pauli = [r for r in read_comparison("fern-two-pauli")
                 if r["kind"] == "figure_4" and r["n1"] == "5"
                 and 51 <= int(r["n2"]) <= 100]
    best = max(two_pauli, key=lambda r: float(r["calculated_p"]))
    selected.append(selection(
        "Bit/phase", "two_pauli", 100 * float(best["calculated_p"]),
        f"n1=5,n2={best['n2']}", "fern-two-pauli",
        f"Fig.4, method={best['method']}",
        "maximum over existing Fig.4 integer points n2=51..100"))

    if ({int(r["outer"]) for r in depol} != {1, 5, 16, *range(20, 101)}
            or {int(r["n1"]) for r in independent} != set(range(1, 9))
            or {int(r["n2"]) for r in two_pauli} != set(range(51, 101))):
        raise ValueError("incomplete set of archived concatenated thresholds")
    expected = {(method, channel) for method in METHODS for channel in CHANNELS}
    if {(s["method"], s["channel"]) for s in selected} != expected:
        raise ArithmeticError("selection does not contain exactly nine cells")
    return selected


def result_row(table, metric, selected, paper, calculated, tolerance):
    delta = calculated - paper
    row = dict(table=table, metric=metric, method=selected["method"],
               channel=selected["channel"], code=selected["code"],
               paper=paper, calculated=calculated, delta=delta,
               tolerance=tolerance, passed=abs(delta) <= tolerance,
               conclusion="达标" if abs(delta) <= tolerance else "超差",
               source_run=selected["source_run"], source_row=selected["source_row"],
               selection_scope=selected["selection_scope"])
    return row


def calculate():
    selected = choose_thresholds()
    by_cell = {(s["method"], s["channel"]): s for s in selected}
    comparisons = []
    for i, method in enumerate(METHODS):
        for j, channel in enumerate(CHANNELS):
            chosen = by_cell[method, channel]
            threshold = chosen["threshold_percent"]
            row = result_row("VII", "threshold_percent", chosen,
                             TABLE_VII[i][j], threshold, THRESHOLD_TOLERANCE)
            row.update(threshold_percent=threshold)
            comparisons.append(row)

            probabilities = fw.channel_probs(j, threshold / 100)
            entropy = entropy_bits(probabilities)
            tolerance = (HASHING_ENTROPY_TOLERANCE if method == "Hashing"
                         else ENTROPY_TOLERANCE)
            printed_entropy = physical_shannon_entropy(j, TABLE_VII[i][j] / 100)
            row = result_row("VIII", "physical_shannon_entropy_bits", chosen,
                             TABLE_VIII[i][j], entropy, tolerance)
            row.update(threshold_percent=threshold,
                       pI=probabilities[0], pX=probabilities[1],
                       pY=probabilities[2], pZ=probabilities[3],
                       printed_threshold_entropy=printed_entropy,
                       printed_back_substitution_delta=printed_entropy - TABLE_VIII[i][j],
                       printed_value_is_diagnostic_only=True)
            comparisons.append(row)

    single_layer = []
    for method in ("Hashing", "Bit flip"):
        for channel in CHANNELS:
            chosen = by_cell[method, channel]
            vii = TABLE_VII[METHODS.index(method)][CHANNELS.index(channel)]
            iii = chosen["table_iii_paper_percent"]
            single_layer.append(dict(
                method=method, channel=channel, code=chosen["code"],
                table_iii_paper_percent=iii, table_vii_paper_percent=vii,
                table_vii_minus_table_iii=vii - iii,
                local_threshold_percent=chosen["threshold_percent"],
                local_minus_table_iii=chosen["threshold_percent"] - iii,
                local_minus_table_vii=chosen["threshold_percent"] - vii))

    seven = [r for r in comparisons if r["table"] == "VII"]
    eight = [r for r in comparisons if r["table"] == "VIII"]
    return dict(
        paper="Fern and Whaley, New lower bounds on the non-zero capacity of Pauli channels",
        paper_version="arXiv:0708.1597v3", source_url=SOURCE_URL,
        source_pages="Table VII and Table VIII, PDF p.7",
        scope="nine thresholds and nine physical-channel Shannon entropies only",
        model=("iid Pauli channels (p,p,p), (p-p^2,p^2,p-p^2), (p,0,p); "
               "Table VIII H=-sum_j p_j log2(p_j) at the selected local threshold"),
        baseline="Hashing n=1 direct physical-channel hashing",
        threshold_units="percent; differences in percentage points",
        entropy_units="bits", threshold_tolerance=THRESHOLD_TOLERANCE,
        hashing_entropy_tolerance=HASHING_ENTROPY_TOLERANCE,
        entropy_tolerance=ENTROPY_TOLERANCE,
        selection="maximize archived unrounded thresholds independently in each fixed scope",
        training_steps=0, sampling_shots=0, new_root_calculations=0,
        old_experiments_rerun=0, lower_upper_included=False,
        selected=selected, comparisons=comparisons,
        table_VII_cells=len(seven), table_VII_passed=sum(r["passed"] for r in seven),
        table_VIII_cells=len(eight), table_VIII_passed=sum(r["passed"] for r in eight),
        table_VII_reproduced=all(r["passed"] for r in seven),
        table_VIII_reproduced=all(r["passed"] for r in eight),
        single_layer_table_III_VII=single_layer,
        printed_back_substitution="diagnostic only; never used as local Table VIII values",
        paper_reproduced=False,
    )


CSV_FIELDS = (
    "table", "metric", "method", "channel", "code", "paper", "calculated",
    "delta", "tolerance", "passed", "conclusion", "threshold_percent",
    "pI", "pX", "pY", "pZ", "printed_threshold_entropy",
    "printed_back_substitution_delta", "source_run", "source_row", "selection_scope",
)


def write_results(output, result):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False,
                                 allow_nan=False) + "\n")
    with output.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=CSV_FIELDS,
                                extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["comparisons"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True,
                        help="metrics.json path; comparison.csv is written beside it")
    args = parser.parse_args()
    result = calculate()
    write_results(args.output, result)
    print(json.dumps({key: result[key] for key in (
        "table_VII_passed", "table_VIII_passed", "table_VII_reproduced",
        "table_VIII_reproduced", "paper_reproduced")}, indent=2))


if __name__ == "__main__":
    main()
