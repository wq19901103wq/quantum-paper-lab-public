"""Exhaustive one-endpoint rewiring of printed MEK Fig. 8b circuit 3."""

import argparse
import csv
import json
from pathlib import Path
import mek_identities as m


def columns_with_edit(columns, col, gate_i, endpoint, wire):
    out = [[g for g in c] for c in columns]
    g = list(out[col][gate_i])
    g[endpoint] = wire
    out[col][gate_i] = tuple(g)
    return out


def restrict(a, basis):
    if not a or not basis or any(len(row) != len(basis) for row in a):
        raise ValueError("operator and basis dimensions disagree")
    return m.multiply(a, basis)


def maps(u, code, ancilla_code):
    kp, km = m.kraus(u, 1), m.kraus(u, -1)
    return {
        "U": u,
        "K+": kp,
        "K-": km,
        "code_U": restrict(u, ancilla_code),
        "code_K+": restrict(kp, code),
        "code_K-": restrict(km, code),
    }


def build():
    ref2, ref4 = (m.circuit(5, m.B[i]) for i in (1, 3))
    code = m.code_basis()
    # All ancilla inputs tensor the four-dimensional code, with ancilla as MSB.
    ancilla_code = [row + [0j] * 4 for row in code] + [[0j] * 4 + row for row in code]
    refs = [maps(u, code, ancilla_code) for u in (ref2, ref4)]
    base = m.circuit(5, m.B[2])
    candidates = []
    for ci, col in enumerate(m.B[2]):
        for gi, gate in enumerate(col):
            for ep in range(1, len(gate)):
                occupied = {
                    g[j]
                    for oi, g in enumerate(col)
                    if oi != gi
                    for j in range(1, len(g))
                }
                occupied.update(gate[j] for j in range(1, len(gate)) if j != ep)
                for wire in range(5):
                    if wire == gate[ep] or wire in occupied:
                        continue
                    edited = columns_with_edit(m.B[2], ci, gi, ep, wire)
                    u = m.circuit(5, edited)
                    checks = {
                        key: max(
                            m.compare(value, ref[key])["max_error"] for ref in refs
                        )
                        for key, value in maps(u, code, ancilla_code).items()
                    }
                    candidates.append(
                        {
                            "id": f"c{ci + 1}g{gi + 1}e{ep}:{gate[ep]}->{wire}",
                            "checks": checks,
                        }
                    )
    tol = m.TOL
    groups = {
        k: [c["id"] for c in candidates if c["checks"][k] <= tol]
        for k in next(iter(candidates))["checks"]
    }
    known = [c for c in candidates if c["id"] == "c4g1e1:3->2"]
    return {
        "source": "arXiv:1204.4221v1 Fig. 8b",
        "tolerance": tol,
        "candidate_count": len(candidates),
        "interpretation": "One endpoint of one gate is replaced by another of the five circuit wires; gate type, column/order, and control/target role are preserved. Candidates causing endpoint collision are excluded.",
        "groups_common_equal_to_b2_and_b4": groups,
        "known_CZ_repair": known[0] if known else None,
        "printed_counterexample": {
            "U_vs_b2": m.compare(base, ref2)["max_error"],
            "U_vs_b4": m.compare(base, ref4)["max_error"],
            "Kplus_vs_b2": m.compare(m.kraus(base, 1), m.kraus(ref2, 1))["max_error"],
            "Kminus_vs_b2": m.compare(m.kraus(base, -1), m.kraus(ref2, -1))[
                "max_error"
            ],
        },
        "candidate_metrics_file": "comparison.csv",
        "candidates": candidates,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", required=True, type=Path)
    a = p.parse_args()
    r = build()
    a.output.parent.mkdir(parents=True, exist_ok=True)
    compact = {k: v for k, v in r.items() if k != "candidates"}
    a.output.write_text(
        json.dumps(compact, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with (a.output.parent / "comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["candidate", "U", "K+", "K-", "code_U", "code_K+", "code_K-"])
        for c in r["candidates"]:
            w.writerow([c["id"], *(f"{v:.17g}" for v in c["checks"].values())])


if __name__ == "__main__":
    main()
