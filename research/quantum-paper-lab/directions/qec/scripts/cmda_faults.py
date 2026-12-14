"""Single-window Bayes error from a flat, single-logical-observable Stim DEM.

Each error line is a single Bernoulli event. The ^ annotations describe
a decomposition for graph decoders, without adding independent draws.
For truncation we merge events sharing the same detector mask, keeping
both logical parities. For the full distribution we transform raw events.
What the numbers mean
---------------------
For a syndrome s and logical label l in {0,1}, P(s,l) is the total mass of all
independent-error configurations whose XOR is (s,l).  A single-window decoder
sees s and must output one label; the Bayes-optimal choice costs
min(P(s,0),P(s,1)) on that s, so

    E* = sum_s min(P(s,0), P(s,1))

is the minimum error rate any single-window decoder can reach under the model.
Enumerating all configurations of at most K simultaneously firing sources gives
a partial mass d_K(s,l) <= P(s,l), hence

    LB_K = sum_s min(d_K(s,0), d_K(s,1))  <=  E*

is a lower bound.  With M_K the enumerated total mass the leaked mass
R_K = 1 - M_K bounds the residual: the truncated-ML decoder
D(s) = argmax_l d_K(s,l) has true error <= LB_K + R_K, so

    LB_K <= E* <= LB_K + R_K

is a rigorous sandwich.  The exact "always predict the trivial label" rate
P(flip=1), from the label-parity generating function, is reported as a looser
exact upper bound together with the per-order label-mass convergence.

This is the floor of the *DEM-as-local-noise-model*: it is not a measurement of
CMDA's error, not a physical fault-order decomposition, and it makes no claim
that the independent DEM model equals the unpublished original circuit.
"""
import argparse
import math

import numpy as np
import csv
import hashlib
import json
import re
from collections import defaultdict
from itertools import combinations, product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DEM = ROOT / "results" / "adaptive-rl-stationary-20261102" / "detector_error_model.dem"

# Fixed references for this comparison (all from the tracked baseline run and
# the paper's Table 1; do not tune them here).
LOCAL_MWPM_MEAN = 0.0116
LOCAL_MWPM_T95 = (0.011133271959858684, 0.012066728040141315)
PAPER_MWPM = 0.0114
PAPER_MWPM_T95 = (0.0111, 0.0117)
PAPER_CMDA = 0.0111
PAPER_CMDA_T95 = (0.0106, 0.0116)
NO_DECODER_CIRCUIT = 25361 / 300000.0  # raw observable flip rate, circuit samples


def parse_dem(text):
    """Read flat error instructions with a single L0 and zero detector shifts."""
    events = []
    for raw in text.splitlines():
        line = raw.partition("#")[0].strip()
        if not line or line.startswith("detector(") or re.fullmatch(
                r"shift_detectors(?:\([^)]*\))?\s+0", line):
            continue
        match = re.fullmatch(r"error\(([^)]+)\)\s*(.*)", line)
        if not match:
            raise ValueError("unsupported DEM line: %r" % line)
        p = float(match.group(1))
        if not 0 <= p < 0.5:
            raise ValueError("log spectrum requires 0 <= p < 1/2")
        mask = label = 0
        for tok in match.group(2).split():
            if tok == "^":
                continue
            if tok == "L0":
                label ^= 1
            elif re.fullmatch(r"D[0-9]+", tok):
                mask ^= 1 << int(tok[1:])
            else:
                raise ValueError("unexpected DEM token %r" % tok)
        events.append((mask, label, p))
    return events


def walsh(values):
    """Unnormalized, in-place Walsh-Hadamard transform on binary masks."""
    step = 1
    while step < values.size:
        block = values.reshape(-1, 2, step)
        left = block[:, 0, :].copy()
        block[:, 0, :] += block[:, 1, :]
        np.subtract(left, block[:, 1, :], out=block[:, 1, :])
        del left
        step *= 2


def bayes_error(events, *, return_table=False):
    """Recover P(s,0)-P(s,1) for every syndrome without truncation.

    In the Walsh basis, event i contributes (1-2p_i) if dot(k,mask_i)
    XOR label_i is 1, and 1 otherwise. Compute the log product for all k
    by one transform, then invert the spectrum by a second transform.
    """
    bits = max((mask.bit_length() for mask, _, _ in events), default=0)
    if bits > 24:
        raise ValueError("expected at most 24 detectors")
    values = np.zeros(1 << bits)
    total = 0.0
    for mask, label, p in events:
        weight = math.log1p(-2*p)
        total += weight
        values[mask] += (-1 if label else 1)*weight
    walsh(values)
    values -= total
    values *= -0.5
    np.exp(values, out=values)
    if abs(values[0] - (1 - 2*exact_flip1(events))) > 1e-10:
        raise ArithmeticError("incorrect logical marginal")
    walsh(values)
    decisions = values < 0 if return_table else None
    np.abs(values, out=values)
    risk = (1 - float(values.mean()))/2
    return (risk, decisions) if return_table else risk


def replay(table, expected_risk):
    """Score the fixed likelihood table on the original ten held-out streams."""
    import pymatching
    import stim
    base = DEFAULT_DEM.parent
    circuit = stim.Circuit.from_file(base / 'circuit.stim')
    archive = json.loads((base / 'metrics.json').read_text())
    dem = circuit.detector_error_model(decompose_errors=True)
    if str(dem).strip() != DEFAULT_DEM.read_text().strip():
        raise ValueError("detector model has changed")
    plain = parse_dem(str(circuit.detector_error_model(decompose_errors=False)))
    if abs(bayes_error(plain) - expected_risk) > 1e-10:
        raise ArithmeticError("inconsistent DEM decomposition")
    matcher = pymatching.Matching.from_detector_error_model(dem)
    cases = []
    if (sum(row["no_decoder_errors"] for row in archive["records"])/300000 != NO_DECODER_CIRCUIT
            or archive["summary"]["mean_ler_percent"] != 100 * LOCAL_MWPM_MEAN):
        raise ValueError("archived reference mismatch")
    if [row['seed'] for row in archive['records']] != list(range(10)):
        raise ValueError("unexpected seed list")
    for row in archive['records']:
        seed = row["seed"]
        warm = row["warmup"]
        count = row["scored_windows"]
        if (warm, count) != (2000, 30000):
            raise ValueError("unexpected evaluation budget")
        det, obs = circuit.compile_detector_sampler(seed=seed).sample(
            warm + count, separate_observables=True)
        if hashlib.sha256(det.tobytes() + obs.tobytes()).hexdigest() != row["sample_sha256"]:
            raise ValueError("sample mismatch: verify Stim version, SIMD support and batch size")
        det = det[warm:]
        truth = obs[warm:, 0]
        index = det @ (1 << np.arange(det.shape[1], dtype=np.int64))
        ml = table[index] != truth
        mw = matcher.decode_batch(det)[:, 0] != truth
        if int(mw.sum()) != row['logical_errors'] or int(truth.sum()) != row['no_decoder_errors']:
            raise ValueError("archived baseline changed")
        cases.append(dict(seed=seed, windows=count, ml_errors=int(ml.sum()),
                          mwpm_errors=int(mw.sum()), mwpm_only_wrong=int((mw & ~ml).sum()),
                          ml_only_wrong=int((ml & ~mw).sum())))
    ml = np.array([r['ml_errors'] for r in cases]) / 300
    mw = np.array([r['mwpm_errors'] for r in cases]) / 300
    def interval(x):
        radius = 2.2621571628540993 * x.std(ddof=1) / math.sqrt(len(x))
        return [float(x.mean()-radius), float(x.mean()+radius)]
    return dict(non_decomposed_events=len(plain), per_seed=cases,
                mean_percent=float(ml.mean()), t95_percent=interval(ml),
                paired_delta_pp=float((ml-mw).mean()), paired_t95_pp=interval(ml-mw))


def merge_sources(events):
    """XOR-merge events sharing a detector mask into multi-outcome sources.

    Returns a list of (fill, branches) where fill is the probability of the
    harmless (0,0) outcome and branches is a tuple of (mask, label, q).  For a
    mask != 0 group with label-0 events p0 and label-1 events p1:

        X = prod_{p0}(1-2p)      Y = prod_{p1}(1-2p)
        Pa0=(1+X)/2 Pa1=(1-X)/2  Pb0=(1+Y)/2 Pb1=(1-Y)/2
        q00=Pa0 Pb0  qm0=Pa1 Pb0  qm1=Pa0 Pb1  q01=Pa1 Pb1

    (mask,0) gets qm0, (mask,1) gets qm1, (0,1) gets q01, (0,0) gets q00.
    A zero mask collapses: (mask,0) becomes (0,0) (into the fill), (mask,1)
    becomes a (0,1) logical toggle and (0,1) stays a toggle, so the label-1
    toggle probability is Pb1 regardless of the harmless label-0 group.
    """
    by_mask = defaultdict(lambda: ([], []))
    for mask, label, p in events:
        by_mask[mask][label].append(p)
    sources = []
    for mask in sorted(by_mask):
        p0, p1 = by_mask[mask]
        x = 1.0
        for p in p0:
            x *= 1 - 2 * p
        y = 1.0
        for p in p1:
            y *= 1 - 2 * p
        a0, a1 = (1 + x) / 2, (1 - x) / 2
        b0, b1 = (1 + y) / 2, (1 - y) / 2
        q00, qm0, qm1, q01 = a0 * b0, a1 * b0, a0 * b1, a1 * b1
        if mask == 0:
            fill = q00 + qm0
            toggle = q01 + qm1
            branches = [(0, 1, toggle)] if toggle > 0 else []
        else:
            fill = q00
            branches = []
            if qm0 > 0:
                branches.append((mask, 0, qm0))
            if qm1 > 0:
                branches.append((mask, 1, qm1))
            if q01 > 0:
                branches.append((0, 1, q01))
        total = fill + sum(q for _m, _l, q in branches)
        if abs(total - 1.0) > 1e-9:
            raise AssertionError("source probability does not sum to 1: %.15f" % total)
        if fill == 1.0 and not branches:
            continue  # entirely harmless
        sources.append((fill, tuple(branches)))
    return sources


def exact_flip1(events):
    """Exact P(label=1) of the independent model.

    Only the parity of the label-1 subgroup matters: a same-mask source toggles
    the label with probability (1 - prod(1-2p))/2 over its label-1 events.
    """
    by_mask = defaultdict(lambda: ([], []))
    for mask, label, p in events:
        by_mask[mask][label].append(p)
    prod = 1.0
    for mask in sorted(by_mask):
        _p0, p1 = by_mask[mask]
        y = 1.0
        for p in p1:
            y *= 1 - 2 * p
        prod *= 1 - 2 * ((1 - y) / 2)
    return (1 - prod) / 2


def label_marginal_by_weight(sources, max_order):
    """Exact per-weight (label0, label1) masses via the t,y generating function.

    H(t,y) = prod_i (1 + t * sum_b r_b y^label_b), r_b = q_b / fill_i; the
    coefficient of t^k split by y parity, times Q0 = prod fill_i, is the exact
    mass of configurations with exactly k firing sources carrying label 0/1.
    """
    coeff = [(1.0, 0.0)]  # degree -> (even parity, odd parity)
    for fill, branches in sources:
        a_even = a_odd = 0.0
        for _m, lab, q in branches:
            r = q / fill
            if lab:
                a_odd += r
            else:
                a_even += r
        new_len = min(len(coeff) + 1, max_order + 1)
        new = [(0.0, 0.0) for _ in range(new_len)]
        for j in range(min(len(coeff), new_len)):
            new[j] = coeff[j]  # the "1" term of the factor
        for j in range(min(len(coeff), new_len - 1)):
            e, o = coeff[j]
            new[j + 1] = (new[j + 1][0] + e * a_even + o * a_odd,
                          new[j + 1][1] + e * a_odd + o * a_even)
        coeff = new
    q0 = 1.0
    for fill, _branches in sources:
        q0 *= fill
    out = []
    for j, (e, o) in enumerate(coeff):
        out.append({"order": j, "mass": q0 * (e + o),
                    "label0": q0 * e, "label1": q0 * o})
    return out


def accumulate(sources, max_order):
    """Enumerate configurations of up to max_order firing sources.

    Returns (orders, dist).  dist maps syndrome int -> [label0, label1] mass.
    Each order record carries mass (added at that order), cumulative mass,
    leakage 1 - cumulative, lower/upper bounds and partial label masses.
    """
    n = len(sources)
    single = all(len(br) == 1 for _f, br in sources)
    if single:
        base = [(m, l, q / f) for f, br in sources for (m, l, q) in br]
    q0 = 1.0
    for fill, _br in sources:
        q0 *= fill
    dist = defaultdict(lambda: [0.0, 0.0])
    dist[0][0] += q0
    orders = []
    for k in range(max_order + 1):
        inc = [q0 if k == 0 else 0.0, 0.0]
        if k == 0:
            mass = q0
            configs = 1
        else:
            mass = 0.0
            configs = 0
            if single:
                for idx in combinations(range(n), k):
                    s = 0
                    lab = 0
                    v = q0
                    for i in idx:
                        m, l, r = base[i]
                        s ^= m
                        lab ^= l
                        v *= r
                    cell = dist[s]
                    cell[lab] += v
                    mass += v
                    inc[lab] += v
                    configs += 1
            else:
                for idx in combinations(range(n), k):
                    chosen = [sources[i] for i in idx]
                    for brs in product(*(c[1] for c in chosen)):
                        s = 0
                        lab = 0
                        v = q0
                        for (m, l, q), (_f, _b) in zip(brs, chosen):
                            s ^= m
                            lab ^= l
                            v *= q / _f
                        cell = dist[s]
                        cell[lab] += v
                        mass += v
                        inc[lab] += v
                        configs += 1
        cum = 0.0
        cum_m0 = 0.0
        cum_m1 = 0.0
        lb = 0.0
        for cell in dist.values():
            c0, c1 = cell[0], cell[1]
            cum += c0 + c1
            cum_m0 += c0
            cum_m1 += c1
            lb += c0 if c0 < c1 else c1
        if cum > 1 + 1e-10:
            raise ArithmeticError("total mass exceeds one")
        leakage = max(0.0, 1.0 - cum)
        orders.append({
            "order": k, "configs": configs, "mass": mass,
            "cumulative_mass": cum, "leakage": leakage,
            "lower_bound_percent": 100.0 * lb,
            "upper_bound_percent": 100.0 * (lb + leakage),
            "upper_bound_always_label_percent": 100.0 * (min(cum_m0, cum_m1) + leakage),
            "partial_label0_mass": cum_m0, "partial_label1_mass": cum_m1,
            "inc_label0_mass": inc[0], "inc_label1_mass": inc[1],
            "syndromes": len(dist),
        })
    return orders, dist


def compute(events, max_order):
    sources = merge_sources(events)
    orders, dist = accumulate(sources, max_order)
    margin = label_marginal_by_weight(sources, max_order)
    flip1 = exact_flip1(events)
    last = orders[-1]
    if abs(sum(r["mass"] for r in margin) - last["cumulative_mass"]) > 1e-9:
        raise AssertionError("probability conservation failed")
    for k, row in enumerate(orders):
        mm = margin[k]
        if abs(row["inc_label0_mass"] - mm["label0"]) > 1e-9 or \
           abs(row["inc_label1_mass"] - mm["label1"]) > 1e-9:
            raise AssertionError("label-marginal cross-check failed at order %d" % k)
    return {
        "n_sources": len(sources),
        "orders": orders,
        "margin": margin,
        "dist_size": len(dist),
        "flip1_exact": flip1,
    }


def run(dem_path, max_order, *, score=False):
    text = dem_path.read_text()
    events = parse_dem(text)
    detectors = max((m.bit_length() for m, _l, _p in events), default=0)
    comp = compute(events, max_order)
    orders = comp["orders"]
    last = orders[-1]
    lb = last["lower_bound_percent"]
    ub = last["upper_bound_percent"]
    flip1 = comp["flip1_exact"]
    risk, table = bayes_error(events, return_table=True)
    optimal = 100 * risk
    if not lb - 1e-8 <= optimal <= ub + 1e-8:
        raise ArithmeticError("full distribution outside partial-mass bounds")
    return {
        "paper": "doi:10.34218/ijcet_17_05_007",
        "paper_reproduced": False,
        "scope": ("Minimum single-window decoder error rate of the tracked "
                  "detector_error_model.dem interpreted as an independent "
                  "multi-outcome error model; not a CMDA reproduction, not a "
                  "physical fault-order count."),
        "input": {
            "dem": str(DEFAULT_DEM.relative_to(ROOT)) if dem_path == DEFAULT_DEM else dem_path.name,
            "dem_sha256": hashlib.sha256(text.encode()).hexdigest(),
            "error_events": len(events),
            "detectors": detectors,
            "logical_labels": ["L0"],
        },
        "model": {
            "dem_interpretation": "One joint XOR event per error instruction, including all ^ components.",
            "full_distribution": "Walsh inversion of signed syndrome probabilities from raw events",
            "merged_sources": comp["n_sources"],
            "max_order": max_order,
            "min_decoder_error": "E* = sum_s min(P(s,0), P(s,1)) over the DEM model",
            "lower_bound": "LB_K = sum_s min(d_K(s,0), d_K(s,1)), d_K the <=K-source partial mass",
            "upper_bound": "LB_K + R_K with R_K = 1 - M_K the leaked mass",
        },
        "references": {
            "local_mwpm_mean_percent": 100.0 * LOCAL_MWPM_MEAN,
            "local_mwpm_t95_percent": [100.0 * v for v in LOCAL_MWPM_T95],
            "paper_mwpm_percent": 100.0 * PAPER_MWPM,
            "paper_mwpm_t95_percent": [100.0 * v for v in PAPER_MWPM_T95],
            "paper_cmda_percent": 100.0 * PAPER_CMDA,
            "paper_cmda_t95_percent": [100.0 * v for v in PAPER_CMDA_T95],
            "circuit_no_decoder_flip_percent": 100.0 * NO_DECODER_CIRCUIT,
            "dem_model_flip_percent": 100.0 * flip1,
        },
        "replay": replay(table, risk) if score else None,
        "orders": orders,
        "label_margins_by_order": comp["margin"],
        "result": {
            "bayes_error_percent": optimal,
            "syndrome_space_size": 1 << detectors,
            "lower_bound_percent": lb,
            "upper_bound_percent": ub,
            "leakage": last["leakage"],
            "cumulative_mass": last["cumulative_mass"],
            "sandwich_percent": [lb, ub],
            "dem_model_flip_exact_percent": 100.0 * flip1,
            "distinct_syndromes": comp["dist_size"],
        },
        "differences": {
            "optimal_minus_local_mwpm_pp": optimal - 100 * LOCAL_MWPM_MEAN,
            "optimal_minus_paper_mwpm_pp": optimal - 100 * PAPER_MWPM,
            "optimal_minus_paper_cmda_pp": optimal - 100 * PAPER_CMDA,
            "lb_minus_local_mwpm_pp": lb - 100.0 * LOCAL_MWPM_MEAN,
            "ub_minus_local_mwpm_pp": ub - 100.0 * LOCAL_MWPM_MEAN,
            "lb_minus_paper_mwpm_pp": lb - 100.0 * PAPER_MWPM,
            "ub_minus_paper_cmda_pp": ub - 100.0 * PAPER_CMDA,
            "dem_model_flip_minus_circuit_no_decoder_pp": 100.0 * (flip1 - NO_DECODER_CIRCUIT),
        },
        "limitations": [
            ("The independent DEM model is the tracked matching representation, "
             "not the unpublished original circuit; its raw flip rate "
             "(%.4f%%) differs from the circuit-sampled no-decoder rate "
             "(%.4f%%)." % (100.0 * flip1, 100.0 * NO_DECODER_CIRCUIT)),
            "Results are the floor of the DEM-as-noise-model, not CMDA's error "
            "and not a physical fault-order decomposition.",
            "Enumeration is truncated at concurrent-firing order %d; the "
            "remaining leaked mass is used for the upper bound." % max_order,
            "Only the stationary window (d=3, three rounds, p0=0.004) DEM is "
            "used; drift conditions and CMDA training are out of scope.",
        ],
    }


def write_output(result, output):
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    csv_path = output.with_name("comparison.csv")
    header = ["order", "configurations", "mass", "cumulative_mass", "leakage",
              "lower_bound_percent", "upper_bound_percent",
              "upper_bound_always_label_percent", "partial_label0_mass",
              "partial_label1_mass", "syndrome_count"]
    with open(csv_path, "w", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(header)
        for row in result["orders"]:
            writer.writerow([
                row["order"], row["configs"], row["mass"],
                row["cumulative_mass"], row["leakage"],
                row["lower_bound_percent"], row["upper_bound_percent"],
                row["upper_bound_always_label_percent"],
                row["partial_label0_mass"], row["partial_label1_mass"],
                row["syndromes"],
            ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True,
                        help="where to write metrics.json (comparison.csv beside it)")
    parser.add_argument("--dem", type=Path, default=None,
                        help="detector_error_model.dem path (default: tracked baseline DEM)")
    parser.add_argument("--max-order", type=int, default=3, dest="max_order",
                        help="highest concurrent-firing order to enumerate (default 3)")
    parser.add_argument("--replay", action="store_true", help="also score the ten archived streams")
    args = parser.parse_args()
    dem = args.dem
    if dem is None:
        dem = DEFAULT_DEM
    elif not dem.is_absolute():
        dem = ROOT / dem
    if not dem.exists():
        raise SystemExit("DEM input not found: %s" % dem)
    if not (0 <= args.max_order <= 3):
        raise SystemExit("--max-order must be 0..3")
    if args.replay and dem != DEFAULT_DEM:
        parser.error("--replay requires the archived DEM")
    result = run(dem, args.max_order, score=args.replay)
    write_output(result, args.output)
    print("input:", dem)
    print("merged sources:", result["model"]["merged_sources"])
    print("final sandwich [LB, UB] percent:", result["result"]["sandwich_percent"])
    print("optimal %:", result["result"]["bayes_error_percent"])
    print("leakage:", result["result"]["leakage"])
    print("DEM-model raw flip percent:", result["result"]["dem_model_flip_exact_percent"])


if __name__ == "__main__":
    main()
