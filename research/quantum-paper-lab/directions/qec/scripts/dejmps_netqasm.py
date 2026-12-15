"""Offline third-party single-round comparison; Python standard library only.

Usage: python3 -B scripts/dejmps_netqasm.py --data total_combined.json --outdir DIR
No simulator, training, figure adjustment, or multi-round inference is performed.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import fmean

SOURCE = "https://github.com/zizzkata/bbpssw-vs-dejmps/blob/72cab77f372ae628f0554dee33f6fdc7a0fd8747/dejmps/total_combined.json"
SHA256 = "cc5cad4a28b22098cf95d9d907396e2c6c719a06b750d16dfc298b245b1873f9"
LAMBDAS = (1.0, .9, .8, .7, .6, .5)
EXPECTED_SUCCESSES = (100, 88, 81, 77, 68, 59)
TOLERANCE = 1e-3


def probability(value):
    """Missing, nonnumeric, nonfinite, and out-of-range values stay unknown."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(value) and 0 <= value <= 1 else None


def theory(fidelity):
    """Deutsch quant-ph/9604039v1 pp. 7–8, Eqs. (7),(10), Werner input.

    Bell order Phi+, Psi-, Psi+, Phi-. Returns acceptance N and A'.
    """
    r = (1 - fidelity) / 3
    n = (fidelity + r) ** 2 + (2 * r) ** 2
    return n, (fidelity ** 2 + r ** 2) / n


def wilson(successes, trials):
    """Two-sided 95% binomial Wilson score interval, without correction."""
    if trials == 0:
        return None, None
    z = 1.959963984540054
    p = successes / trials
    denominator = 1 + z * z / trials
    center = (p + z * z / (2 * trials)) / denominator
    radius = z * math.sqrt(p * (1 - p) / trials + z * z / (4 * trials ** 2)) / denominator
    return max(0., center - radius), min(1., center + radius)


def compare(data):
    if not isinstance(data, list):
        raise ValueError("archive must be a list")
    selected = {}
    for index, entry in enumerate(data):
        if not isinstance(entry, dict):
            raise ValueError(f"entry {index}: expected object")
        conf = entry.get("conf", {})
        nodes = conf.get("nodes", [])
        if not (isinstance(nodes, list) and len(nodes) == 2
                and all(isinstance(n, dict) and n.get("gate_fidelity") == 1 for n in nodes)):
            continue
        links = conf.get("links", [])
        if not isinstance(links, list) or not links or not isinstance(links[0], dict):
            raise ValueError(f"entry {index}: missing link configuration")
        lam = probability(links[0].get("fidelity"))
        if lam not in LAMBDAS:
            continue
        if lam in selected:
            raise ValueError(f"duplicate ideal-gate configuration for lambda={lam}")
        selected[lam] = (index, entry)
    if set(selected) != set(LAMBDAS):
        raise ValueError(f"missing selected lambda values: {sorted(set(LAMBDAS) - set(selected))}")

    rows = []
    configurations = []
    for lam in LAMBDAS:
        index, entry = selected[lam]
        groups = []
        for name in ("success_f", "failed_f"):
            group = entry.get(name)
            if not isinstance(group, list):
                raise ValueError(f"entry {index}: {name} must be a list (including when empty)")
            groups.append(group)
        success, failure = groups
        trials = len(success) + len(failure)
        f = (1 + 3 * lam) / 4
        p, output = theory(f)
        input_errors = []
        missing_inputs = 0
        invalid_outputs = 0
        outputs = []
        for group in groups:
            for record in group:
                if not isinstance(record, dict):
                    record = {}
                for field in ("or_fidelity1", "or_fidelity2"):
                    value = probability(record.get(field))
                    if value is None:
                        missing_inputs += 1
                    else:
                        input_errors.append(abs(value - f))
                # Failed outputs are not part of the conditional fidelity mean.
                if group is success:
                    value = probability(record.get("fidelity"))
                    if value is None:
                        invalid_outputs += 1
                    else:
                        outputs.append(value)
        low, high = wilson(len(success), trials)
        observed_p = len(success) / trials if trials else None
        # Do not silently use a smaller denominator for the successful outputs.
        observed_f = fmean(outputs) if outputs and not invalid_outputs else None
        input_ok = trials > 0 and missing_inputs == 0 and max(input_errors, default=0) <= TOLERANCE
        difference = observed_f - output if observed_f is not None else None
        row = dict(
            lambda_depolarizing=lam, input_fidelity_theory=f,
            trials=trials, successes=len(success), failures=len(failure),
            success_probability=observed_p, success_wilson95_low=low,
            success_wilson95_high=high, success_probability_theory=p,
            success_probability_difference=observed_p - p if observed_p is not None else None,
            theory_probability_in_wilson95=low <= p <= high if trials else None,
            successful_output_fidelity=observed_f, output_fidelity_theory=output,
            output_fidelity_difference=difference,
            successful_fidelity_valid_count=len(outputs),
            successful_fidelity_missing_or_invalid=invalid_outputs,
            input_values_checked=len(input_errors),
            input_values_missing_or_invalid=missing_inputs,
            input_max_abs_difference=max(input_errors, default=None),
            input_fidelity_within_1e3=input_ok,
            output_fidelity_within_1e3=abs(difference) <= TOLERANCE if difference is not None else None,
            third_party_fidelity_check_passed=input_ok and difference is not None and abs(difference) <= TOLERANCE,
        )
        rows.append(row)
        configurations.append(dict(archive_index=index, conf=entry["conf"]))
    return dict(
        scope="third-party archived single-round NetQASM simulation; not a new simulation or whole-paper reproduction",
        source_url=SOURCE, expected_sha256=SHA256,
        theory_source="Deutsch et al., quant-ph/9604039v1 pp. 7–8 Eqs. (7),(10)",
        selection="both nodes gate_fidelity == 1; fixed six link depolarizing lambda values; no outcome-based selection",
        model="two independent identical Werner inputs, F=(1+3*lambda)/4; ideal local operations",
        training="none; all selected trials retained; no tuning or candidate search",
        confidence_interval="two-sided 95% Wilson for successes/(successes+failures); independent Bernoulli assumption",
        fidelity_absolute_tolerance=TOLERANCE,
        limitations=[
            "Finite simulated coherence times are retained in archived configurations; ideal-gate selection does not remove memory or timing noise.",
            "Scalar original fidelities alone cannot establish Werner structure or independence.",
            "Missing/invalid trial fields are counted, never replaced by lambda; incomplete successful outputs suppress the conditional mean.",
            "The 1e-3 fidelity check is a third-party cross-check, not a revised tolerance for the original figures.",
            "Single-round data provide neither multi-round stopping rules nor a BBPSSW yield comparison; the approximately thousandfold claim remains separate and unresolved.",
            "Archive provenance and expected counts do not establish statistical independence; no fidelity confidence interval is inferred.",
        ],
        archive_record_count=len(data),
        expected_layout_matches=(len(data) == 216 and all(
            r["trials"] == 100 and r["successes"] == count
            for r, count in zip(rows, EXPECTED_SUCCESSES))),
        selected_configurations=configurations, comparison=rows,
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("inputs/dejmps/total_combined.json"))
    dest = parser.add_mutually_exclusive_group(required=True)
    dest.add_argument("--outdir", type=Path)
    dest.add_argument("--output", type=Path, help="Path ending in metrics.json")
    args = parser.parse_args(argv)
    if args.output:
        if args.output.name != "metrics.json":
            parser.error("--output must end in metrics.json")
        args.outdir = args.output.parent
    raw = args.data.read_bytes()
    metrics = compare(json.loads(raw))
    digest = hashlib.sha256(raw).hexdigest()
    metrics.update(data_sha256=digest, expected_sha256_matches=digest == SHA256)
    args.outdir.mkdir(parents=True, exist_ok=True)
    (args.outdir / "metrics.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    with (args.outdir / "comparison.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, lineterminator="\n", fieldnames=list(metrics["comparison"][0]))
        writer.writeheader()
        writer.writerows(metrics["comparison"])
    print(json.dumps({"data_sha256": digest, "expected_sha256_matches": digest == SHA256,
                      "expected_layout_matches": metrics["expected_layout_matches"]}))


if __name__ == "__main__":
    main()
