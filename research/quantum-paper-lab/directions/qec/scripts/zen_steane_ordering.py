"""Diagnose the Steane layout ordering in Zen Fig. 21b from the published circuits."""

import argparse
import json
from collections import Counter
from itertools import combinations
from math import comb
from pathlib import Path

import numpy as np
import stim
from scipy.optimize import brentq

from zen_steane_verification import REFERENCE, decoder
from zen_table1 import possible_faults, signature

RESULTS = REFERENCE.parents[1] / "results/zen-steane-connectivity-20261213"
# Frame bits: three Z-checks, three X-checks, logical Z, and flag Z.
FRAME = np.arange(256)
PARITY = 64
FLAG = 128


def mask(error, checks):
    """Encode flipped checks in the same bit order as the fault counts."""
    return sum(bit << index for index, bit in enumerate(signature(error, checks)))


def propagated_faults(gates, checks):
    """Propagate each possible single gate fault through the remaining gates."""
    suffix = stim.Circuit()
    faults = []
    for gate in reversed(gates):
        op = stim.Circuit(gate)
        sites = [t.value for t in op[0].targets_copy()]
        faults.append([mask(error.after(suffix), checks) for error in possible_faults(8, sites)])
        suffix = op + suffix
    return faults[::-1]


def counts_by_order(faults):
    """Count equiprobable Pauli labels, using 15 labels per faulty gate."""
    # A single-qubit Pauli has five labels. Even the sum of all orders fits int64.
    assert 16 ** len(faults) <= np.iinfo(np.int64).max
    mass = np.zeros((len(faults) + 1, len(FRAME)), dtype=np.int64)
    mass[0, 0] = 1
    for signatures in faults:
        updated = mass.copy()
        for offset, count in Counter(signatures).items():
            updated[1:] += (15 // len(signatures)) * count * mass[:-1, FRAME ^ offset]
        mass = updated
    np.testing.assert_array_equal(
        mass.sum(axis=1), [15**k * comb(len(faults), k) for k in range(len(mass))]
    )
    return mass


def pair_counts(gates, faults, failed):
    """Split accepted double faults by gate type and individual flag response."""
    groups = Counter()
    flags = Counter()
    for i, j in combinations(range(len(gates)), 2):
        unit, remainder = divmod(225, len(faults[i]) * len(faults[j]))
        assert remainder == 0
        kinds = "+".join(gates[t].split()[0] for t in (i, j))
        for first in faults[i]:
            for second in faults[j]:
                if failed[first ^ second]:
                    assert (first & FLAG) == (second & FLAG)
                    groups[kinds] += unit
                    flags["both_trigger" if first & FLAG else "neither_triggers"] += unit
    return dict(
        gate_types=dict(sorted(groups.items())),
        flags=dict(flags),
        total=sum(groups.values()),
        denominator=225,
    )


def decoder_sensitivity(checks, masses, default):
    """Vary tied minimum-weight recoveries while preserving single-fault correction."""
    min_weight = {0: 0}
    choices = [set() for _ in range(PARITY)]
    choices[0].add(0)  # The identity is the unique weight-zero recovery.
    for weight in (1, 2):
        for sites in combinations(range(7), weight):
            for error in possible_faults(8, sites):
                if error.weight != weight:
                    continue
                bits = mask(error, checks)
                syndrome = bits % PARITY
                if min_weight.setdefault(syndrome, weight) == weight:
                    choices[syndrome].add(int(bool(bits & PARITY)))
    assert len(min_weight) == PARITY
    # Conditioning changes no quadratic coefficient when all accepted single faults decode.
    allowed = []
    for s, options in enumerate(choices):
        allowed.append(
            sorted(r for r in options if all(m[1, s + PARITY * (1 - r)] == 0 for m in masses.values()))
        )
        assert default[s] in allowed[-1]
    diff = masses["grid"][2] - masses["all"][2]
    extrema = {}
    for name, choose in [("minimum", min), ("maximum", max)]:
        correction = [
            choose(options, key=lambda r: diff[s + PARITY * (1 - r)])
            for s, options in enumerate(allowed)
        ]
        wrong = np.arange(PARITY) + PARITY * (1 - np.array(correction))
        coefficients = {key: float(m[2, wrong].sum()) for key, m in masses.items()}
        extrema[name] = dict(
            coefficients=coefficients,
            grid_minus_all=coefficients["grid"] - coefficients["all"],
            changed_syndromes=[s for s in range(PARITY) if correction[s] != default[s]],
        )
    # Test one lookup entry at a time, with the same correction for both circuits.
    baseline = np.arange(PARITY) + PARITY * (1 - default)
    reversals = []
    for s, options in enumerate(allowed):
        if len(options) < 2:
            continue
        wrong = baseline.copy()
        wrong[s] ^= PARITY
        alternate = {key: float(m[2, wrong].sum()) for key, m in masses.items()}
        if alternate["grid"] > alternate["all"]:
            reversals.append(dict(syndrome=s, **alternate))
    return dict(
        ambiguous_before_single_fault_check=sum(len(c) > 1 for c in choices),
        ambiguous_after_single_fault_check=sum(len(c) > 1 for c in allowed),
        extrema=extrema,
        one_entry_reversals=reversals,
    )


def crossing_sign_changes(counts):
    """Apply Descartes' rule to the exact conditional-rate difference on 0 < p < 1/3."""
    aa, fa = counts["all"].astype(object)
    ag, fg = counts["grid"].astype(object)
    # Polynomials in z=p/(15*(1-p)). Both acceptance denominators are positive.
    poly = np.convolve(fg, aa) - np.convolve(fa, ag)
    degree = len(poly) - 1
    # z=u/(30*(1+u)) maps positive u onto this interval. Clear the denominator.
    transformed = [
        sum(poly[k] * 30 ** (degree - k) * comb(degree - k, j - k) for k in range(j + 1))
        for j in range(degree + 1)
    ]
    signs = [int(np.sign(c)) for c in transformed if c]
    return sum(a != b for a, b in zip(signs, signs[1:]))


def run(metrics):
    """Reconstruct both rates and compare their ordering to the saved simulation and figure."""
    ref = json.loads(REFERENCE.with_name("zen-fig21-steane.json").read_text())
    words = json.loads(REFERENCE.read_text())["z_checks"]
    checks = [
        stim.PauliString(w + "I") for w in words + [w.replace("Z", "X") for w in words] + ["Z" * 7]
    ]
    checks.append(stim.PauliString("I" * 7 + "Z"))
    correction = (np.arange(PARITY) % 8 != 0).astype(int)
    failed = (FRAME < FLAG) & (((FRAME & PARITY) != 0) != correction[FRAME % PARITY])
    errors = [
        stim.PauliString("".join("X" if b & (1 << q) else "I" for q in range(7)) + "I")
        for b in range(128)
    ]
    np.testing.assert_array_equal(failed[[mask(e, checks) for e in errors]], decoder(words))
    layouts, masses, coefficients, counts = {}, {}, {}, {}
    for key, circuit in ref["circuits"].items():
        gates = circuit["gates"]
        faults = propagated_faults(gates, checks)
        raw = counts_by_order(faults)
        counts[key] = np.stack([raw[:, :FLAG].sum(axis=1), raw[:, failed].sum(axis=1)])
        mass = masses[key] = raw / np.array([15**k for k in range(len(raw))])[:, None]
        pairs = pair_counts(gates, faults, failed)
        accepted = mass[:, :FLAG].sum(axis=1)
        bad = mass[:, failed].sum(axis=1)
        assert bad[0] == bad[1] == 0
        np.testing.assert_allclose(bad[2], pairs["total"] / 225)
        coefficients[key] = np.stack([accepted, bad])
        layouts[key] = dict(
            accepted_weights=accepted.tolist(),
            accepted_error_weights=bad.tolist(),
            single_fault_accepted_errors=sum(int(failed[x]) for group in faults for x in group),
            single_fault_paulis=sum(map(len, faults)),
            pairs=pairs,
        )

    def rates(key, p):
        weights = coefficients[key]
        k = np.arange(weights.shape[1])
        a, f = weights @ (p**k * (1 - p) ** (k[-1] - k))
        return a, f, f / a

    def difference(p):
        return rates("grid", p)[2] - rates("all", p)[2]

    paper_ticks = ref["panels"]["21b"]["y_ticks_px_value"]
    pixels_per_decade = abs(
        (paper_ticks[-1][0] - paper_ticks[0][0]) / (paper_ticks[-1][1] - paper_ticks[0][1])
    )
    points = []
    errors = []
    for arow, grow in zip(metrics["all"]["points"], metrics["grid"]["points"], strict=True):
        p = arow["p"]
        assert p == grow["p"]
        aa, fa, qa = rates("all", p)
        ag, fg, qg = rates("grid", p)
        for row, a, q in ((arow, aa, qa), (grow, ag, qg)):
            errors.extend(
                [abs(row["acceptance"]["exact"] - a), abs(row["conditional_error"]["exact"] - q)]
            )
        delta = qg - qa
        joint_part = (fg - fa) / aa
        selection_part = fg * (aa - ag) / (ag * aa)
        np.testing.assert_allclose(joint_part + selection_part, delta, atol=1e-15)
        entry = dict(
            p=p,
            grid_minus_all=delta,
            joint_error_grid_minus_all=fg - fa,
            joint_part=joint_part,
            selection_part=selection_part,
            coefficient_difference=delta / p**2,
        )
        paper = [r["conditional_error"]["paper"] for r in (arow, grow)]
        if None not in paper:
            se = np.hypot(*(r["conditional_error"]["se"] for r in (arow, grow)))
            entry.update(
                paper_grid_minus_all=paper[1] - paper[0],
                paper_upward_pixels=pixels_per_decade * np.log10(paper[1] / paper[0]),
                model_upward_pixels=pixels_per_decade * np.log10(qg / qa),
                residual_in_independent_sampling_se=(paper[1] - paper[0] - delta) / se,
            )
        points.append(entry)
    assert max(errors) < 1e-12
    p = np.array([r["p"] for r in points])
    qs = {
        key: np.array([r["conditional_error"]["exact"] for r in metrics[key]["points"]])
        for key in layouts
    }
    fits = [
        dict(last_p=x, **{key: np.dot(p[:i] ** 2, q[:i]) / sum(p[:i] ** 4) for key, q in qs.items()})
        for i, x in enumerate(p, start=1)
    ]
    crossing = [
        brentq(difference, x, y) for x, y in zip(p[:-1], p[1:]) if difference(x) * difference(y) < 0
    ]
    variations = crossing_sign_changes(counts)
    assert variations == len(crossing) == 1
    gaps = [r["coefficient_difference"] for r in points]
    return dict(
        layouts=layouts,
        max_absolute_error_vs_saved_metrics=max(errors),
        crossings_between_sampled_points=crossing,
        positive_root_sign_changes_on_p_below_one_third=variations,
        points=points,
        pixels_per_decade=pixels_per_decade,
        unweighted_origin_fits_from_first_point=fits,
        common_weight_fit_gap_upper_bound=max(gaps),
        p_at_bound=float(p[np.argmax(gaps)]),
        minimum_weight_common_decoder=decoder_sensitivity(checks, masses, correction),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrics", type=Path, default=RESULTS / "metrics.json")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(
        json.dumps(run(json.loads(args.metrics.read_text())), indent=2, allow_nan=False) + "\n"
    )
