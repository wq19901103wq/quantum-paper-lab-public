#!/usr/bin/env python3
"""Amplitude-level audit of Shor–Smolin eqs. (4)–(7), k=4.

The Bell transfer is derived by applying physical bilateral CNOTs to four
computational-basis amplitudes and projecting the target pair's measurements.
"""
import argparse
import csv
from functools import cache
import itertools
import json
import math
from pathlib import Path

# Bell state vector indexed by computational bits 00,01,10,11.
BELLS = {
    "Phi+": (1/math.sqrt(2), 0j, 0j, 1/math.sqrt(2)),
    "Psi+": (0j, 1/math.sqrt(2), 1/math.sqrt(2), 0j),
    "Phi-": (1/math.sqrt(2), 0j, 0j, -1/math.sqrt(2)),
    "Psi-": (0j, 1/math.sqrt(2), -1/math.sqrt(2), 0j),
}
LABELS = {"Phi+": (0, 0), "Psi+": (1, 0), "Phi-": (0, 1), "Psi-": (1, 1)}
ORDER = ("Phi+", "Psi+", "Phi-", "Psi-")
TOL = 1e-12


@cache
def amplitude_cnot_mapping(source_name, target_name):
    """Return (measurement parity, source Bell label) probabilities by amplitudes."""
    s, t = BELLS[source_name], BELLS[target_name]
    # Four-qubit amplitudes indexed as (Alice source,target; Bob source,target).
    state = {}
    for a, b, c, d in itertools.product((0, 1), repeat=4):
        state[(a, b, c, d)] = s[2*a+c] * t[2*b+d]
    out = {}
    for (a, b, c, d), amp in state.items():
        # Local physical CNOT: source controls target, on Alice and Bob.
        key = (a, b ^ a, c, d ^ c)
        out[key] = out.get(key, 0j) + amp
    probs = {0: {name: 0.0 for name in ORDER},
             1: {name: 0.0 for name in ORDER}}
    for bt, dt in itertools.product((0, 1), repeat=2):
        parity = bt ^ dt
        vec = [out.get((a, bt, c, dt), 0j)
               for a, c in itertools.product((0, 1), repeat=2)]
        for name in ORDER:
            amp = sum(BELLS[name][i].conjugate() * vec[i] for i in range(4))
            probs[parity][name] += abs(amp) ** 2
    # Before measuring the targets, project on the full source-target
    # Bell basis. This also checks the target phase not seen by parity.
    pair = {}
    for sn, tn in itertools.product(ORDER, repeat=2):
        overlap = sum(amp * (BELLS[sn][2*a+c] * BELLS[tn][2*b+d]).conjugate()
                      for (a,b,c,d), amp in out.items())
        pair[sn,tn] = abs(overlap)**2
    return probs, pair


def label_prediction(source_name, target_name):
    xs, zs = LABELS[source_name]
    xt, zt = LABELS[target_name]
    # For bilateral CNOT, source phase ^= target phase; target amplitude ^= source.
    target_x = xt ^ xs
    source = (xs, zs ^ zt)
    name = next(n for n, lab in LABELS.items() if lab == source)
    return target_x, name


def audit_all_inputs():
    rows = []
    for sn, tn in itertools.product(ORDER, repeat=2):
        probs, pair = amplitude_cnot_mapping(sn, tn)
        predicted_branch, predicted_source = label_prediction(sn, tn)
        target_z = LABELS[tn][1]
        target = next(n for n in ORDER if LABELS[n] == (predicted_branch, target_z))
        deviation = max(abs(p - int(key == (predicted_source, target))) for key,p in pair.items())
        total = sum(sum(d.values()) for d in probs.values())
        branch = next(b for b in (0, 1) if sum(probs[b].values()) > .5)
        output = max(probs[branch], key=probs[branch].get)
        rows.append({
            "source_input": sn, "target_input": tn,
            "same_probability": sum(probs[0].values()),
            "different_probability": sum(probs[1].values()),
            "output_source_bell": output, "output_branch": branch,
            "amplitude_total_probability": total,
            "label_prediction_branch": predicted_branch,
            "label_prediction_source_bell": predicted_source,
            "output_target_bell": max(pair, key=pair.get)[1],
            "pair_error": deviation,
            "matches_label_rule": (branch == predicted_branch and output == predicted_source
                                   and deviation <= TOL and abs(probs[branch][output]-1)<=TOL),
        })
    return rows


def werner(f):
    g = (1-f)/3
    return [f, g, g, g]


def update(source, f, branch):
    """Physical target Bell pair W, bilateral CNOT, measure target parity."""
    target = werner(f)
    unnorm = [0.0]*4
    for si, sn in enumerate(ORDER):
        for ti, tn in enumerate(ORDER):
            mapping, _ = amplitude_cnot_mapping(sn, tn)
            for oi, on in enumerate(ORDER):
                unnorm[oi] += source[si] * target[ti] * mapping[branch][on]
    p = math.fsum(unnorm)
    if p <= 0:
        return p, [0.0]*4
    return p, [x/p for x in unnorm]


def entropy(probs):
    return -math.fsum(p*math.log2(p) for p in probs if p > 0)


def equations(state, f, b):
    """Compare unnormalized probabilities. Eq. 7 is read on the diagonal."""
    a, x, z, y = state
    g = (1-f)/3
    if b == 0:
        p = (f+g)*(a+z)+2*g*(x+y)
        fixed = [f*a+g*z, g*(x+y), g*a+f*z, g*(x+y)]
        printed = [f*a+g*z, g*(x+z), g*a+f*z, g*x+f*y]
        return p, fixed, printed
    return 2*g*(a+z)+(f+g)*(x+y), [g*(a+z), f*x+g*y, g*(a+z), g*x+f*y], None


def run(f=0.8):
    if not 0 < f < 1:
        raise ValueError('use an interior fidelity for all conditional branches')
    input_probs = werner(f)
    prefixes = [{"step": 0, "prefix": "", "probability": 1.0,
                 "conditional_bell_diagonal": input_probs,
                 "trace": math.fsum(input_probs)}]
    branches = [("", 1.0, input_probs)]
    for step in range(1, 4):
        nxt = []
        for prefix, weight, state in branches:
            for b in (0, 1):
                p, post = update(state, f, b)
                prob, fixed, printed = equations(state, f, b)
                diff = max(abs(p-prob), *(abs(p*v-t) for v,t in zip(post,fixed)))
                if diff > TOL:
                    raise ArithmeticError('equation and state vector disagree')
                newprefix = prefix + str(b)
                prefixes.append({"step": step, "prefix": newprefix,
                                 "probability": weight*p, "conditional_probability": p,
                                 "equation_max_error": diff,
                                 "printed_6_trace": sum(printed)/prob if printed else None,
                                 "conditional_bell_diagonal": post,
                                 "trace": math.fsum(post)})
                nxt.append((newprefix, weight*p, post))
        branches = nxt
    S = math.fsum(weight*entropy(state) for _, weight, state in branches)
    # The known symmetric-state purification threshold is the root S(k,W)=1.
    lo, hi = 0.5, 1.0
    for _ in range(70):
        mid = (lo+hi)/2
        if run_entropy_only(mid) < 1:
            hi = mid
        else:
            lo = mid
    return {
        "paper": "Shor & Smolin, arXiv:quant-ph/9604006v2",
        "source_url": "https://arxiv.org/pdf/quant-ph/9604006v2",
        "scope": "eqs. (4)-(7), Fig. 1-2, k=4; no threshold-table or Fig. 3 rerun",
        "f": f, "g": (1-f)/3, "k": 4, "target_cnot_steps": 3,
        "primary_metric": "S(4,W), branch-weighted conditional Bell entropy in bits",
        "S4_bits": S, "purification_condition": "S(4,W) < 1",
        "threshold_f_S_equals_1": (lo+hi)/2,
        "threshold_yield_at_boundary": 0.0,
        "threshold_table_II": 0.8101, "difference": (lo+hi)/2-0.8101,
        "threshold_tolerance": 5e-5, "initial_entropy": entropy(input_probs),
        "source_initial_diagonal_order": list(ORDER),
        "source_initial_diagonal": input_probs,
        "all_16_bell_input_amplitude_checks": audit_all_inputs(),
        "prefixes": prefixes,
        "tolerance": TOL,
    }


def run_entropy_only(f):
    states = [(1.0, werner(f))]
    for _ in range(3):
        nxt = []
        for weight, state in states:
            for b in (0, 1):
                p, post = update(state, f, b)
                nxt.append((weight*p, post))
        states = nxt
    return math.fsum(w*entropy(s) for w, s in states)


def write_outputs(output_path, result):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    csv_path = output_path.with_name("comparison.csv")
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        fields = ["record", "step", "prefix", "source_input", "target_input",
                  "branch", "probability", "conditional_bell_diagonal",
                  "trace", "amplitude_total_probability", "label_prediction",
                  "status", "difference", "tolerance"]
        fields.extend(["target_output", "conditional_probability", "equation_max_error",
                       "printed_6_trace", "paper_threshold", "local_threshold"])
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for row in result["all_16_bell_input_amplitude_checks"]:
            w.writerow({
                "record": "bell_input", "target_output": row["output_target_bell"], "source_input": row["source_input"],
                "target_input": row["target_input"], "branch": row["output_branch"],
                "probability": row["same_probability"] if row["output_branch"] == 0 else row["different_probability"],
                "amplitude_total_probability": row["amplitude_total_probability"],
                "label_prediction": f'{row["label_prediction_branch"]}:{row["label_prediction_source_bell"]}',
                "status": "PASS" if row["matches_label_rule"] and abs(row["amplitude_total_probability"]-1) <= TOL else "FAIL",
                "difference": abs(row["amplitude_total_probability"]-1), "tolerance": TOL})
        for row in result["prefixes"]:
            w.writerow({"record": "prefix", "step": row["step"], "prefix": row["prefix"],
                        "conditional_probability": row.get("conditional_probability"),
                        "equation_max_error": row.get("equation_max_error"),
                        "printed_6_trace": row.get("printed_6_trace"),
                        "probability": row["probability"],
                        "conditional_bell_diagonal": json.dumps(row["conditional_bell_diagonal"]),
                        "trace": row["trace"], "status": "PASS" if abs(row["trace"]-1)<=TOL else "FAIL",
                        "difference": abs(row["trace"]-1), "tolerance": TOL})

        w.writerow({"record": "threshold", "paper_threshold": result["threshold_table_II"],
                    "local_threshold": result["threshold_f_S_equals_1"], "difference": result["difference"],
                    "tolerance": result["threshold_tolerance"],
                    "status": "PASS" if abs(result["difference"]) <= result["threshold_tolerance"] else "FAIL"})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="metrics.json output path")
    parser.add_argument("--f", type=float, default=0.8, help="diagnostic Werner fidelity (default: 0.8)")
    args = parser.parse_args()
    write_outputs(args.output, run(args.f))


if __name__ == "__main__":
    main()
