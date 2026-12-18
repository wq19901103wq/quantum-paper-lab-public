"""Five physical teleportation links joined to the BDSW logical channel (stdlib)."""

import itertools, math
from functools import cache
import argparse
import csv
import json
from pathlib import Path
import bdsw_alice as alice
import bdsw_coherent as c
import bdsw_five as f
import bdsw_logical as logical
import bdsw_recovery as recovery

TOL = 1e-12


def dist(a, b):
    return max(abs(a[i][j] - b[i][j]) for i in range(2) for j in range(2))


def fe(ks):
    return sum(abs(k[0][0] + k[1][1]) ** 2 for k in ks) / 4


BELL = (c.I, c.X, c.Z, c.mm(c.X, c.Z))


def teleported_pauli(k, p):
    # Bell outcome Kraus: P^T K P / 2. The matched Pauli correction is P^T.
    pt = tuple(tuple(p[j][i] for j in range(2)) for i in range(2))
    # K P/2 is the uncorrected outcome. Apply P^T exactly once.
    return c.scaled(c.mm(pt, c.mm(k, p)), 0.5)


@cache
def encoded(a, bit):
    return alice.encode(a, bit)


OPS = dict(I=c.I, X=c.X, Y=c.Y, Z=c.Z)


def channel(a, terms):
    """Propagate one Kraus operator, adding amplitudes before measuring b."""
    cols = []
    for bit in range(2):
        v = [0j] * 32
        for amp, word in terms:
            w = encoded(a, bit)
            for q, ch in enumerate(word):
                if ch != "I":
                    w = c.local(w, OPS[ch], q)
            for i, x in enumerate(w):
                v[i] += amp * x
        cols.append(logical.bob(v))
    return [logical.matrix(cols, b) for b in range(16)]


def correct(ks, a, table, swap=False):
    return [
        c.mm(alice.pauli_label(table[a ^ b][::-1] if swap else table[a ^ b]), k)
        for b, k in enumerate(ks)
    ]


def teleport(ks):
    return [teleported_pauli(k, p) for k in ks for p in BELL]


def physical():
    # Each of the four branches below has probability 1/4.
    rows = []
    for name, k in OPS.items():
        residual = max(
            min(dist(teleported_pauli(k, p), c.scaled(k, s / 2)) for s in (-1, 1))
            for p in BELL
        )
        rows.append(dict(resource=name, resource_error=residual))
    if max(r["resource_error"] for r in rows) > TOL:
        raise ValueError("cannot combine physical Bell branches")
    return rows


def syndrome(ks):
    return [i for i, k in enumerate(ks) if any(abs(z) > TOL for r in k for z in r)]


def logical_resource(terms):
    # (U1 ⊗ U2 N)|Phi_32> = (I ⊗ U2 N U1^T)|Phi_32>.
    # Projecting Alice's four bits leaves sqrt(2/32) times the logical resource.
    for a in range(16):
        ks = channel(a, terms)
        yield a, [c.scaled(k, 0.25) for k in ks]


def paths(name, word, table, predicted):
    for lane in ("fig14", "fig15", "fig16"):
        terms = [(1, word)]
        if lane == "fig14":
            # Compress the verified 4^5 outcomes to the all-I outcome times sqrt(4^5).
            term = math.prod(
                2
                * next(
                    teleported_pauli(OPS[ch], BELL[0])[r][s] / OPS[ch][r][s]
                    for r in range(2)
                    for s in range(2)
                    if OPS[ch][r][s]
                )
                for ch in word
            )
            terms = [(term, word)]
        sources = (
            logical_resource(terms) if lane == "fig15" else [(0, channel(0, terms))]
        )
        raw, fixed, eq = [], [], []
        outcomes = []
        for a, ks in sources:
            outcomes.append([a ^ b for b in syndrome(ks)])
            raw.extend(ks)
            fixed.extend(correct(ks, a, table))
            eq.extend(correct(ks, a, table, True))
        if lane == "fig15":
            raw, fixed, eq = map(teleport, (raw, fixed, eq))
        yield dict(
            lane=lane,
            error=name,
            expected_xor=f"{predicted:04b}",
            ancillas=len(outcomes),
            actual_xor=sorted({f"{v:04b}" for obs in outcomes for v in obs}),
            unique=all(obs == [predicted] for obs in outcomes),
            table1_Fe=fe(fixed),
            delta=fe(fixed) - 1,
            eq73_Fe=fe(eq),
            unrecovered_Fe=fe(raw),
            identity_error=logical.channel_error(fixed),
        )


def choi(ks):
    vec = [
        [
            sum(
                complex(op[i][j]).conjugate() * k[i][j]
                for i in range(2)
                for j in range(2)
            )
            / 2
            for op in c.PAULIS
        ]
        for k in ks
    ]
    return [
        [sum(v[i] * v[j].conjugate() for v in vec) for j in range(4)] for i in range(4)
    ]


def controls(terms, table):
    full = []
    for a, ks in logical_resource(terms):
        full.extend(correct(ks, a, table))
    direct = [correct(channel(a, terms), a, table) for a in range(16)]
    # Compute all 4^5 physical Bell outcomes coherently, including the signs
    # of each physical Pauli word and the 1/sqrt(4^5) normalization.
    parts = [correct(channel(0, [(amp, word)]), 0, table) for amp, word in terms]
    active = [b for b in range(16) if any(b in syndrome(group) for group in parts)]
    signs = {}
    for ch, k in OPS.items():
        for idx, p in enumerate(BELL):
            out = teleported_pauli(k, p)
            signs[ch, idx] = 1 if dist(out, c.scaled(k, 0.5)) < TOL else -1
    phys = []
    for readings in itertools.product(range(4), repeat=5):
        factors = [
            math.prod(signs[ch, i] for ch, i in zip(word, readings)) / 32
            for _, word in terms
        ]
        for b in active:
            phys.append(
                [
                    [
                        sum(v * part[b][i][j] for v, part in zip(factors, parts))
                        for j in range(2)
                    ]
                    for i in range(2)
                ]
            )
    fixed = [choi(ks) for ks in direct]
    matrices = dict(
        fig14=choi(phys),
        fig15_resource=choi(full),
        fig15=choi(teleport(full)),
        fig16_0000=fixed[0],
        fig16_1000=fixed[8],
        fig16_average=[
            [sum(m[i][j] for m in fixed) / 16 for j in range(4)] for i in range(4)
        ],
    )
    return {
        k: dict(Fe=m[0][0].real, IX_im=m[0][1].imag, choi=logical.pack(m))
        for k, m in matrices.items()
    }


def evaluate():
    phys = physical()
    table = {int(r["measurement"], 2): r["final"][:2] for r in f.references()}
    predicted = {r["initial"]: int(r["measurement"], 2) for r in f.references()}
    rows = []
    for name, q, _ in alice.errors():
        word = ["I"] * 5
        if q is not None:
            word[q] = name[0]
        label = "".join(map(str, recovery.word_bits(word)))
        rows.extend(paths(name, word, table, predicted[label]))
    t = math.sqrt(0.5)
    joint = [
        ((1 + t) / 2, "IIIII"),
        ((t - 1) / 2, "XZIZX"),
        (0.5j * t, "XIZZI"),
        (0.5j * t, "IZZIX"),
    ]
    rotations = [
        ((-1j) ** (x + y + z) * t**3, "IX"[x] + "I" + "IZ"[y] + "IZ"[z] + "I")
        for x, y, z in itertools.product((0, 1), repeat=3)
    ]
    return dict(
        source="quant-ph/9604024v2 Figures 14–16, Table 1, Table 3, Eq. (73)",
        tolerance=TOL,
        physical_outcome_phase_checks=phys,
        passed=len(rows) == 48
        and all(
            r["unique"] and abs(r["delta"]) <= TOL and r["identity_error"] <= TOL
            for r in rows
        ),
        coherent_joint=controls(joint, table),
        independent_rotations=controls(rotations, table),
        rows=rows,
    )


def run(output):
    m = evaluate()
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(m, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    with path.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as fp:
        w = csv.DictWriter(fp, fieldnames=list(m["rows"][0]), lineterminator="\n")
        w.writeheader()
        w.writerows(dict(r, actual_xor=",".join(r["actual_xor"])) for r in m["rows"])
    return m


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", required=True)
    run(p.parse_args().output)
