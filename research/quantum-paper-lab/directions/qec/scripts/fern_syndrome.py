"""Exact Fern–Whaley page-4 examples; Python standard library only."""

import argparse
import csv
import itertools
import json
import math
from pathlib import Path

PAULIS = ("I", "X", "Y", "Z")
BITS = {"I": (0, 0), "X": (1, 0), "Y": (1, 1), "Z": (0, 1)}
PROBES = (0.01, 0.05, 0.1, 0.2)
STABILIZERS = ("ZZIIII", "IIZZII", "IIIIZZ", "XXXXII", "IIXXXX")
LOGICAL_X, LOGICAL_Z = "XXIIII", "IZIZIZ"
TOLERANCE = 1e-12


def mul(a, b):
    out = []
    for x, y in zip(a, b):
        xb, zb = BITS[x]
        xc, zc = BITS[y]
        out.append(next(p for p, v in BITS.items() if v == (xb ^ xc, zb ^ zc)))
    return "".join(out)


def anti(a, b):
    return (
        sum((BITS[x][0] * BITS[y][1]) ^ (BITS[x][1] * BITS[y][0]) for x, y in zip(a, b))
        % 2
    )


def strings(n):
    return map("".join, itertools.product(PAULIS, repeat=n))


def syndrome(e):
    return tuple(anti(e, g) for g in STABILIZERS)


def logical(e):
    return (anti(e, LOGICAL_Z), anti(e, LOGICAL_X))


def recovery_table():
    # Decode directly from the five measured stabilizer syndromes.
    table = {}
    for s0, s1, s2, o0, o1 in itertools.product((0, 1), repeat=5):
        z = (0, o0, o0 ^ o1)
        if sum(z) > 1:
            z = tuple(v ^ 1 for v in z)
        rec = ["I"] * 6
        for i, s in enumerate((s0, s1, s2)):
            if s:
                rec[2 * i + 1] = "X"
        for i, v in enumerate(z):
            if v:
                rec[2 * i + 1] = mul(rec[2 * i + 1], "Z")
        table[(s0, s1, s2, o0, o1)] = "".join(rec)
    return table


def recovery_example(table):
    # The paper gives recoveries. Infer the corresponding checks in our basis.
    s = (0, 1, 1, 0, 1)
    inner = table[s[:3] + (0, 0)]
    lifted = table[(0, 0, 0) + s[3:]]
    product = mul(inner, lifted)
    if product != table[s] or syndrome(product) != s:
        raise ValueError("composed recovery has the wrong syndrome")
    return dict(
        syndrome=s,
        inner_recovery=inner,
        outer_recovery=lifted[1::2],
        lifted_outer=lifted,
        combined=product,
    )


def layered(e):
    xb = [BITS[v][0] for v in e]
    si = tuple(xb[2 * i] ^ xb[2 * i + 1] for i in range(3))
    ri = ["I"] * 6
    for i, s in enumerate(si):
        if s:
            ri[2 * i + 1] = "X"
    corrected = mul(e, "".join(ri))
    blocks = []
    for i in range(3):
        a, b = corrected[2 * i : 2 * i + 2]
        blocks.append((BITS[a][0], BITS[a][1] ^ BITS[b][1]))
    so = (blocks[0][1] ^ blocks[1][1], blocks[1][1] ^ blocks[2][1])
    rz = [v[1] for v in blocks]
    if sum(rz) == 2:
        idx = rz.index(0)
        ro = ["I", "I", "I"]
        ro[idx] = "Z"
    elif sum(rz) == 1:
        idx = rz.index(1)
        ro = ["I", "I", "I"]
        ro[idx] = "Z"
    else:
        ro = ["I", "I", "I"]
    final = [rz[i] ^ (ro[i] == "Z") for i in range(3)]
    return dict(
        inner_syndrome=si,
        inner_recovery="".join(ri),
        corrected=corrected,
        outer_syndrome=so,
        outer_recovery="".join(ro),
        logical=(blocks[0][0] ^ blocks[1][0] ^ blocks[2][0], int(sum(final) >= 2)),
    )


def direct(e, table):
    r = table[syndrome(e)]
    residual = mul(e, r)
    return dict(
        syndrome=syndrome(e), recovery=r, logical=logical(residual), residual=residual
    )


def pair_clusters():
    masses = {}
    for a, b in itertools.product(PAULIS, repeat=2):
        key = (BITS[a][0] ^ BITS[b][0], BITS[a][0], BITS[a][1] ^ BITS[b][1])
        poly = [1]
        for symbol in (a, b):
            fac = [1, -3] if symbol == "I" else [0, 1]
            new = [0] * (len(poly) + 1)
            for i, c in enumerate(poly):
                for j, d in enumerate(fac):
                    new[i + j] += c * d
            poly = new
        acc = masses.setdefault(key, [0, 0, 0])
        for i, c in enumerate(poly):
            acc[i] += c
    return {",".join(map(str, k)): v for k, v in sorted(masses.items())}


def val(c, p):
    return sum(a * p**i for i, a in enumerate(c))


def weighted_entropy(p, clusters, selected_syndrome=None):
    by_s = {}
    for label, c in clusters.items():
        s, x, z = map(int, label.split(","))
        if selected_syndrome is None or s == selected_syndrome:
            by_s.setdefault(s, [0.0] * 4)[2 * x + z] += val(c, p)
    ans = 0.0
    for ms in by_s.values():
        total = math.fsum(ms)
        if total:
            ans += total * -math.fsum(
                (v / total) * math.log2(v / total) for v in ms if v > 0
            )
    return ans


def run():
    table = recovery_table()
    clusters = pair_clusters()
    example = recovery_example(table)
    total = matches = 0
    for e in strings(6):
        a = layered(e)
        b = direct(e, table)
        r = mul(a["inner_recovery"], "".join("I" + c for c in a["outer_recovery"]))
        total += 1
        matches += (
            a["logical"] == b["logical"]
            and a["inner_syndrome"] + a["outer_syndrome"] == b["syndrome"]
            and r == b["recovery"]
            and not any(syndrome(b["residual"]))
        )
    example.update(errors=total, all_checks_matched=matches)
    points = []
    for p in PROBES:
        h = weighted_entropy(p, clusters, 1)
        formula = 8 * p - 16 * p * p
        points.append(
            dict(
                p=p,
                enumerated_weighted_entropy=h,
                analytic_weighted_entropy=formula,
                delta=h - formula,
            )
        )
    # Extract coefficients from the four enumerated logical classes at syndrome s=1.
    lsigma = {k: v for k, v in clusters.items() if k.startswith("1,")}
    if len(lsigma) != 4 or len(set(map(tuple, lsigma.values()))) != 1:
        raise ValueError("conditional distribution is not uniform")
    l = [sum(cs) for cs in zip(*lsigma.values())]
    entropy = [int(math.log2(len(lsigma))) * v for v in l]
    return dict(
        paper="Fern & Whaley, New lower bounds on the non-zero capacity of Pauli Channels",
        paper_version="arXiv:0708.1597v3",
        source_url="https://arxiv.org/pdf/0708.1597v3#page=4",
        tolerance=TOLERANCE,
        model=dict(
            channel="iid Pauli, pI=1-3p and pX=pY=pZ=p",
            code="two-bit bit-flip inner code concatenated with three-block phase-flip outer code",
            physical_stabilizers=list(STABILIZERS),
            logical_X=LOGICAL_X,
            logical_Z=LOGICAL_Z,
        ),
        example_one=example,
        example_two=dict(
            n=2,
            k=1,
            equation="(1)",
            k_equals_n_over_2_factor="1/2",
            clusters=clusters,
            l_sigma_coefficients=lsigma,
            l_coefficients=l,
            weighted_entropy_coefficients=entropy,
            expected_l_sigma_coefficients=[0, 1, -2],
            expected_l_coefficients=[0, 4, -8],
            local_points=points,
            note="Enumerated values come from all 16 Pauli errors; formulas are comparison targets only.",
        ),
    )


def write_results(path, result):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    rows = []
    for metric, expected in [
        ("inner_recovery", "IIIXIX"),
        ("outer_recovery", "IIZ"),
        ("lifted_outer", "IIIIIZ"),
        ("combined", "IIIXIY"),
    ]:
        got = result["example_one"][metric]
        rows.append(
            dict(
                example="2 in 3 recovery",
                metric=metric,
                tag="Pauli",
                enumerated=got,
                paper_value=expected,
                delta=int(got != expected),
                tolerance=0,
                passed=got == expected,
            )
        )
    e2 = result["example_two"]
    polynomials = [
        ("l_sigma " + label, cs, [0, 1, -2])
        for label, cs in e2["l_sigma_coefficients"].items()
    ]
    polynomials.extend(
        [
            ("l polynomial", e2["l_coefficients"], [0, 4, -8]),
            ("weighted entropy", e2["weighted_entropy_coefficients"], [0, 8, -16]),
        ]
    )
    for metric, observed, expected in polynomials:
        for power, (got, want) in enumerate(zip(observed, expected)):
            rows.append(
                dict(
                    example="n=2,k=1 depolarizing",
                    metric=metric,
                    tag=f"p^{power}",
                    enumerated=got,
                    paper_value=want,
                    delta=got - want,
                    tolerance=0,
                    passed=got == want,
                )
            )
    for m in e2["local_points"]:
        rows.append(
            dict(
                example="n=2,k=1 depolarizing",
                metric="weighted conditional entropy s=1",
                tag=f"p={m['p']}",
                enumerated=m["enumerated_weighted_entropy"],
                paper_value=m["analytic_weighted_entropy"],
                delta=m["delta"],
                tolerance=TOLERANCE,
                passed=abs(m["delta"]) <= TOLERANCE,
            )
        )
    with (path.parent / "comparison.csv").open("w", encoding="utf-8", newline="") as f:
        fields = [
            "example",
            "metric",
            "tag",
            "enumerated",
            "paper_value",
            "delta",
            "tolerance",
            "passed",
        ]
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args()
    write_results(args.output, run())


if __name__ == "__main__":
    main()
