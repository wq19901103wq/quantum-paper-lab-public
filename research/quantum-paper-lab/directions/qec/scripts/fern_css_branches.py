"""Explicit syndrome branches for the Steane code under physical X rotations."""

import argparse
import csv
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fern_css_rotation as rotation

PAPER_ANGLE = 0.383572
TOL = 2e-12


def codewords():
    return [
        sum((bin(a & b).count("1") & 1) << (b - 1) for b in range(1, 8))
        for a in range(8)
    ]


WORDS = codewords()


def syndrome(mask):
    return tuple(bin(mask & WORDS[i]).count("1") & 1 for i in (1, 2, 4))


def recover(s):
    candidates = [0] + [1 << i for i in range(7)]
    matches = [m for m in candidates if syndrome(m) == s]
    return matches[0] if matches else 0


def branch_kraus(theta, s):
    c, q = math.cos(theta / 2), 1j * math.sin(theta / 2)
    rep = recover(s)
    ident, logical_x = 0j, 0j
    for e in range(128):
        if syndrome(e) != s:
            continue
        weight = bin(e).count("1")
        amp = q**weight * c ** (7 - weight)
        residual = e ^ rep
        if residual in WORDS:
            ident += amp
        elif residual ^ 127 in WORDS:
            logical_x += amp
        else:
            raise AssertionError((s, e, rep, residual))
    return ident, logical_x


def apply_kraus(k, rho):
    a, b = k
    # K = a I + b X, matrix multiplication in the logical computational basis.
    k00, k01, k10, k11 = a, b, b, a
    r00, r01, r10, r11 = rho
    return (
        k00 * (r00 * k00.conjugate() + r01 * k01.conjugate())
        + k01 * (r10 * k00.conjugate() + r11 * k01.conjugate()),
        k00 * (r00 * k10.conjugate() + r01 * k11.conjugate())
        + k01 * (r10 * k10.conjugate() + r11 * k11.conjugate()),
        k10 * (r00 * k00.conjugate() + r01 * k01.conjugate())
        + k11 * (r10 * k00.conjugate() + r11 * k01.conjugate()),
        k10 * (r00 * k10.conjugate() + r01 * k11.conjugate())
        + k11 * (r10 * k10.conjugate() + r11 * k11.conjugate()),
    )


def branch_prob(k, rho):
    out = apply_kraus(k, rho)
    return (out[0] + out[3]).real


def rho_from_bloch(x, y, z):
    return ((1 + z) / 2, complex(x, -y) / 2, complex(x, y) / 2, (1 - z) / 2)


def branch_data(theta):
    result = []
    for idx in range(8):
        s = tuple((idx >> j) & 1 for j in range(3))
        k = branch_kraus(theta, s)
        probs = [
            branch_prob(k, rho_from_bloch(*v))
            for v in ((0, 0, 1), (0, 0, -1), (1, 0, 0), (0, 1, 0))
        ]
        result.append(
            {
                "syndrome": "".join(map(str, s)),
                "kraus_I": [k[0].real, k[0].imag],
                "kraus_X": [k[1].real, k[1].imag],
                "probabilities_z_plus_z_minus_x_plus_y_plus": probs,
                "probability_input_spread": max(probs) - min(probs),
            }
        )
    return result


def channel_from_branches(branches, rho):
    total = [0j] * 4
    for row in branches:
        k = (complex(*row["kraus_I"]), complex(*row["kraus_X"]))
        out = apply_kraus(k, rho)
        total = [a + b for a, b in zip(total, out)]
    return total


def operator_ptm(k):
    basis = [(1, 0, 0, 1), (0, 1, 1, 0), (0, -1j, 1j, 0), (1, 0, 0, -1)]
    columns = []
    for p in basis:
        a, b, c, d = apply_kraus(k, [x / 2 for x in p])
        columns.append(((a + d).real, (b + c).real, (1j * (b - c)).real, (a - d).real))
    return list(zip(*columns))


def formal_terms(theta):
    # Each E column contains 64 signed strings. The old averaged recovery
    # weight does not appear in an individual term.
    ptm = rotation.rotation_ptm(theta)
    E = rotation.EXPANSIONS
    pieces = []
    for output in E:
        v = []
        for ow, os, _ in output:
            mask_x = sum(1 << i for i, q in enumerate(ow) if q in (1, 2))
            mask_z = sum(1 << i for i, q in enumerate(ow) if q in (2, 3))
            coeff = [
                os
                * math.fsum(
                    ins * math.prod(ptm[a][b] for a, b in zip(ow, iw))
                    for iw, ins, _ in inp
                )
                / 64
                for inp in E
            ]
            v.append((mask_x, mask_z, coeff))
        pieces.append(v)
    reps = [0] + [1 << i for i in range(7)]
    for x in reps:
        for z in reps:
            yield (
                x,
                z,
                [
                    [
                        math.fsum(
                            (-1) ** ((x & mz).bit_count() + (z & mx).bit_count()) * c[j]
                            for mx, mz, c in row
                        )
                        for j in range(4)
                    ]
                    for row in pieces
                ],
            )


def compare(theta, branches):
    total = [[0.0] * 4 for _ in range(4)]
    worst = dark = 0.0
    table = []
    for x, z, g in formal_terms(theta):
        k = (0j, 0j) if z else branch_kraus(theta, syndrome(x))
        diff = rotation.gap(g, operator_ptm(k))
        worst = max(worst, diff)
        if z:
            dark = max(dark, diff)
        for i in range(4):
            for j in range(4):
                total[i][j] += g[i][j]
        if not z:
            branches[sum(b << j for j, b in enumerate(syndrome(x)))][
                "formal_max_error"
            ] = diff
        table.append(dict(x=x, z=z, ptm=g, max_error=diff))
    return {
        "terms": table,
        "term_max_error": worst,
        "forbidden_max_error": dark,
        "sum_max_error": rotation.gap(
            total, rotation.apply_level(rotation.rotation_ptm(theta))
        ),
        "distance_after_120": rotation.distance(rotation.iter_ptm(theta)),
    }


def eval_at(theta):
    branches = branch_data(theta)
    test_states = [
        rho_from_bloch(*v)
        for v in ((0, 0, 1), (0, 0, -1), (1, 0, 0), (0, 1, 0), (-1, 0, 0))
    ]
    summed = [channel_from_branches(branches, rho) for rho in test_states]
    return {
        **compare(theta, branches),
        "theta_rad": theta,
        "branches": branches,
        "branch_probability_sum_max_error": max(
            abs(
                sum(
                    r["probabilities_z_plus_z_minus_x_plus_y_plus"][i] for r in branches
                )
                - 1
            )
            for i in range(4)
        ),
        "branch_sum_trace_preservation_error": max(
            abs((x[0] + x[3]) - 1) for x in summed
        ),
        "branch_sum_outputs": [[[z.real, z.imag] for z in out] for out in summed],
    }


def evaluate():
    angles = [
        0.0,
        PAPER_ANGLE - 1e-7,
        PAPER_ANGLE,
        PAPER_ANGLE + 1e-7,
        math.pi / 4,
        0.383571771271 - 1e-7,
        0.383571771271 + 1e-7,
    ]
    points = [eval_at(x) for x in angles]
    return {
        "source": "Fern et al., arXiv:quant-ph/0409084v2, §VI.A.1 and §VII, p.11",
        "source_url": "https://arxiv.org/pdf/quant-ph/0409084v2#page=11",
        "model": "[[7,1,3]] CSS Steane code; U=exp(i theta X/2)^tensor7; project measured X-error syndromes and apply minimum-weight X recovery",
        "tolerance": TOL,
        "points": points,
        "summary": {
            **{
                key: max(p[key] for p in points)
                for key in (
                    "term_max_error",
                    "forbidden_max_error",
                    "sum_max_error",
                    "branch_sum_trace_preservation_error",
                )
            },
            "nonzero_syndrome_branches_at_threshold": sum(
                any(
                    abs(x) > TOL
                    for x in r["probabilities_z_plus_z_minus_x_plus_y_plus"]
                )
                for r in points[2]["branches"]
            ),
            "max_branch_probability_input_spread": max(
                r["probability_input_spread"] for r in points[2]["branches"]
            ),
        },
        "limitations": ["Physical X rotations only. No author implementation located."],
    }


def run(path):
    data = evaluate()
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with path.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            (
                "theta_rad",
                "syndrome",
                "kraus_I_real",
                "kraus_I_imag",
                "kraus_X_real",
                "kraus_X_imag",
                "p_z_plus",
                "p_z_minus",
                "p_x_plus",
                "p_y_plus",
                "input_probability_spread",
                "formal_max_error",
            )
        )
        for point in data["points"]:
            for b in point["branches"]:
                w.writerow(
                    (
                        point["theta_rad"],
                        b["syndrome"],
                        *b["kraus_I"],
                        *b["kraus_X"],
                        *b["probabilities_z_plus_z_minus_x_plus_y_plus"],
                        b["probability_input_spread"],
                        b["formal_max_error"],
                    )
                )
    return data


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output", required=True)
    d = run(p.parse_args().output)
    print(json.dumps(d["summary"], ensure_ascii=False))
