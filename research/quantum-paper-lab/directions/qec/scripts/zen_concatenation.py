"""GF(2) check of Zen et al. PRX 15, 041012 Fig. 24: [[49,1,9]] Steane |0>_L.

Standard library only. Paulis are (x mask, z mask, i^phase). Eight inner Steane
blocks use the Fig. 8(a) circuit (seven data wires plus its flag); the outer
transversal gates use the same 14 gates, with block 7 as the outer alarm block.
"""

import argparse
import csv
import io
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "references" / "zen-fig21-steane.json"
ROWS = (0x55, 0x66, 0x78)


def load_base():
    out = []
    for s in json.loads(REF.read_text(encoding="utf-8"))["circuits"]["all"]["gates"]:
        op, *q = s.split()
        out.append((op, tuple(map(int, q))))
    return out


BASE = load_base()


def syn(v):
    return sum(((v & ROWS[r]).bit_count() & 1) << r for r in range(3))


W3 = next(v for v in range(128) if v.bit_count() == 3 and syn(v) == 0)


def log(v):
    return (v & W3).bit_count() & 1


SPACE = sorted({(a & 1) * ROWS[0] ^ ((a >> 1) & 1) * ROWS[1] ^ ((a >> 2) & 1) * ROWS[2]
                for a in range(8)})
OUTER = [(a, b) for a in SPACE for b in SPACE]
MINW = [99] * 256
for _x in range(128):
    _hx = syn(_x) | (log(_x) << 6)
    for _z in range(128):
        _i = _hx | (syn(_z) << 3) | (log(_z) << 7)
        _w = (_x | _z).bit_count()
        if _w < MINW[_i]:
            MINW[_i] = _w


def build_gates():
    g = []
    for b in range(8):
        o = 8 * b
        g += [(op, tuple(o + i for i in q)) for op, q in BASE]
    for op, q in BASE:
        g += [(op, tuple(8 * i + p for i in q)) for p in range(7)]
    return g


def conj(p, op, q):
    x, z, ph = p
    if op == "H":
        b = 1 << q[0]
        xb, zb = bool(x & b), bool(z & b)
        if xb and zb:
            ph = (ph + 2) & 3
        elif xb != zb:
            x ^= b
            z ^= b
    else:
        c, t = q
        bc, bt = 1 << c, 1 << t
        if x & bc:
            x ^= bt
        if z & bt:
            z ^= bc
    return x, z, ph


def evolve(gens, gates):
    for op, q in gates:
        gens = [conj(p, op, q) for p in gens]
    return gens


def pmul(a, b):
    return (a[0] ^ b[0], a[1] ^ b[1],
            (a[2] + b[2] + 2 * ((a[1] & b[0]).bit_count() & 1)) & 3)


def make_basis(gens, n=64):
    piv = {}
    for g in gens:
        v = g[0] | (g[1] << n)
        while v:
            i = v.bit_length() - 1
            if i in piv:
                g = pmul(g, piv[i])
                v = g[0] | (g[1] << n)
            else:
                piv[i] = g
                break
    return piv


def expect(gens, bas, p, n=64):
    for g in gens:
        if (((p[0] & g[1]) ^ (p[1] & g[0])).bit_count() & 1):
            return 0
    v = p[0] | (p[1] << n)
    while v:
        i = v.bit_length() - 1
        if i not in bas:
            return 0
        p = pmul(p, bas[i])
        v = p[0] | (p[1] << n)
    return 1 if p[2] == 0 else -1 if p[2] == 2 else 0


def pl(x, z):
    return x, z, (x & z).bit_count() & 3


def rank(vs):
    bas = {}
    for v in vs:
        while v:
            i = v.bit_length() - 1
            if i in bas:
                v ^= bas[i]
            else:
                bas[i] = v
                break
    return len(bas)


def block_index(x, z):
    return syn(x) | (syn(z) << 3) | (log(x) << 6) | (log(z) << 7)


def min_weight(bases, state=False):
    best = 99
    for ox, oz in OUTER:
        for az in ((0, 1) if state else (0,)):
            t = 0
            for j, b in enumerate(bases):
                t += MINW[b ^ (((ox >> j) & 1) << 6) ^ ((((oz >> j) & 1) ^ az) << 7)]
            best = min(best, t)
    return best


def conj_err(x, z, op, q):
    if op == "H":
        b = 1 << q[0]
        if bool(x & b) != bool(z & b):
            x ^= b
            z ^= b
    else:
        c, t = q
        bc, bt = 1 << c, 1 << t
        if x & bc:
            x ^= bt
        if z & bt:
            z ^= bc
    return x, z


def after_hamming(v):
    """Each nonzero Steane syndrome is the binary index of a bit (1..7)."""
    index = syn(v)
    corrected = v ^ (1 << (index-1) if index else 0)
    return log(corrected)


def two_level(v):
    outer = sum(after_hamming((v >> (8*b)) & 127) << b for b in range(7))
    return after_hamming(outer)


def single_fault(gates):
    flags = [8 * b + 7 for b in range(8)]
    alarm_mask = sum(1 << (56 + p) for p in range(7))
    C, ws_hist, wc_hist = Counter(), Counter(), Counter()
    for idx, (op, q) in enumerate(gates):
        if op == "H":
            b = 1 << q[0]
            opts = ((b, 0), (0, b), (b, b))
        else:
            c, t = q
            bc, bt = 1 << c, 1 << t
            opts = [(((m & 1) * bc) | (((m >> 1) & 1) * bt),
                     (((m >> 2) & 1) * bc) | (((m >> 3) & 1) * bt)) for m in range(1, 16)]
        for x, z in opts:
            for op2, q2 in gates[idx + 1:]:
                x, z = conj_err(x, z, op2, q2)
            C["cases"] += 1
            pa = any((x >> p) & 1 for p in flags)
            oa = ((x & alarm_mask).bit_count() & 1) == 1
            C["alarm_inner_flags"] += pa
            C["alarm_outer_block"] += oa
            if pa or oa:
                C["alarmed"] += 1
                continue
            C["unflagged"] += 1
            C["residual_logical_X"] += two_level(x)
            C["residual_logical_Z"] += two_level(z)
            bases = [block_index((x >> (8 * b)) & 127, (z >> (8 * b)) & 127)
                     for b in range(7)]
            ws, wc = min_weight(bases, True), min_weight(bases, False)
            ws_hist[ws] += 1
            wc_hist[wc] += 1
            C["unflagged_state_weight_le1"] += ws <= 1
            C["unflagged_state_weight_le4"] += ws <= 4
            C["unflagged_code_weight_le4"] += wc <= 4
            C["unflagged_state_weight_lt_code"] += ws < wc
            C["unflagged_state_le4_code_gt4"] += ws <= 4 < wc
            C["unflagged_inner_single_error_decodable"] += all(MINW[b] <= 1 for b in bases)
    return {
        "assumptions": [
            "one nonidentity physical Pauli after one elementary H or CX among all 210 gates",
            "ideal state initialization and measurement; no multi-fault or 4-fault enumeration",
            "alarm = inner Fig.8(a) flag Z flip or odd X/Y parity in outer block 7",
            "state_weight minimises modulo <code stabilizers, Z_L>; code_weight modulo code stabilizers",
            "distance-9 guarantee: code_weight <= 4; larger weights may still be decodable",
        ],
        "cases": C["cases"], "alarmed": C["alarmed"],
        "alarm_inner_flags": C["alarm_inner_flags"],
        "alarm_outer_block": C["alarm_outer_block"],
        "unflagged": C["unflagged"],
        "two_level_css_decoder": {axis: C["residual_logical_"+axis] for axis in ("X", "Z")},
        "unflagged_state_weight_le1": C["unflagged_state_weight_le1"],
        "unflagged_state_weight_le4": C["unflagged_state_weight_le4"],
        "unflagged_code_weight_le4": C["unflagged_code_weight_le4"],
        "unflagged_state_weight_lt_code": C["unflagged_state_weight_lt_code"],
        "unflagged_state_le4_code_gt4": C["unflagged_state_le4_code_gt4"],
        "unflagged_inner_single_error_decodable": C["unflagged_inner_single_error_decodable"],
        "unflagged_state_weight_counts": {str(k): v for k, v in sorted(ws_hist.items())},
        "unflagged_code_weight_counts": {str(k): v for k, v in sorted(wc_hist.items())},
    }



def invisible_flip(gates, checks):
    """Minimum order through four for a logical X and no other state change.

    Use ALL state checks (data, flag bits and encoded alarm). Single fault
    signatures add by XOR. Two faults sharing a gate can be merged into
    one Pauli at that gate, so we look for shortest disjoint witnesses.
    """
    def signature(x, z):
        return sum(((((a & z) ^ (b & x)).bit_count()) & 1) << i
                   for i, (a, b, _) in enumerate(checks))

    assert len(checks) == 64
    target = 1 << 48  # data logical Z is check 49
    singles = {}
    for i, (_, wires) in enumerate(gates):
        # each local pair of bits denotes I,X,Z,Y
        for m in range(1, 4**len(wires)):
            x = sum(((m >> (2*j)) & 1) << w for j, w in enumerate(wires))
            z = sum(((m >> (2*j+1)) & 1) << w for j, w in enumerate(wires))
            error = (i, x, z)
            for op, q in gates[i+1:]:
                x, z = conj_err(x, z, op, q)
            if (key := signature(x, z)):
                singles.setdefault(key, (error,))
    halves = {0: (), **singles}
    for key, errors in singles.items():
        for other, more in singles.items():
            if key < other and errors[0][0] != more[0][0]:
                halves.setdefault(key ^ other, errors + more)
    answer = min((e + halves[k ^ target] for k, e in halves.items() if k ^ target in halves),
                 key=len, default=None)
    result = dict(single_signatures=len(singles), through_two=len(halves),
                  min_through_four=len(answer) if answer else None, witness=[])
    if answer:
        injected = {i: (x, z) for i, x, z in answer}
        assert len(injected) == len(answer)
        x = z = 0
        for i, (op, q) in enumerate(gates):
            x, z = conj_err(x, z, op, q)
            if i in injected:
                a, b = injected[i]
                x ^= a
                z ^= b
                axes = ''.join('IXZY'[((a >> w) & 1) + 2*((b >> w) & 1)] for w in q)
                result['witness'].append(dict(gate=i+1, op=op, wires=q, pauli=axes))
        assert signature(x, z) == target
    return result


def compute():
    gates = build_gates()
    cnt = Counter(op for op, _ in gates)
    ic = Counter(op for op, _ in gates[:8 * len(BASE)])
    oc = Counter(op for op, _ in gates[8 * len(BASE):])
    gens = evolve([(0, 1 << i, 0) for i in range(64)], gates)
    bas = make_basis(gens)
    checks = []
    for b in range(7):
        for r in ROWS:
            m = sum(1 << (8 * b + q) for q in range(7) if (r >> q) & 1)
            checks += [pl(m, 0), pl(0, m)]
    for r in ROWS:
        m = sum(1 << (8 * b + q) for b in range(7) if (r >> b) & 1 for q in range(7))
        checks += [pl(m, 0), pl(0, m)]
    allmask = sum(1 << (8 * b + q) for b in range(7) for q in range(7))
    checks.append(pl(0, allmask))
    ac = []
    for r in ROWS:
        m = sum(1 << (56 + q) for q in range(7) if (r >> q) & 1)
        ac += [pl(m, 0), pl(0, m)]
    am = sum(1 << (56 + q) for q in range(7))
    logical_weights = Counter(v.bit_count() for v in range(128)
                              if syn(v) == 0 and v not in SPACE)
    d = min(logical_weights)
    minimum_count = logical_weights[d] ** (d+1)
    physical = {i for op, wires in gates for i in wires}
    data = {i for i in physical if i < 56 and i % 8 != 7}
    base_count = Counter(op for op, _ in BASE)
    r48 = rank([p[0] | (p[1] << 56) for p in checks[:48]])
    return {
        "source": {"paper": "Zen et al., PRX 15, 041012 (2025), Fig. 24 / Appendix Q.2",
                   "figure8a_gates": "references/zen-fig21-steane.json:circuits.all.gates",
                   "base_gate_count": dict(Counter(op for op, _ in BASE))},
        "counts": {
            "fig8a_H": base_count["H"], "fig8a_CX": base_count["CX"],
            "inner_H": ic["H"], "inner_CX": ic["CX"],
            "outer_H": oc["H"], "outer_CX": oc["CX"],
            "total_H": cnt["H"], "total_CX": cnt["CX"], "total_gates": len(gates),
            "inner_blocks": len({i//8 for i in physical}), "data_blocks": 7, "alarm_blocks": len({i//8 for i in physical-data if i%8 != 7}),
            "data_qubits": len(data), "alarm_qubits": 7, "inner_prep_flags": 8,
            "total_physical_qubits": len(physical),
        },
        "code": {
            "inner": {"n": 7, "k": 1, "d": d, "weight3_logicals_per_axis": logical_weights[3]},
            "outer": {"n": 7, "k": 1, "d": d, "weight3_logicals_per_axis": logical_weights[3]},
            "concatenated": {
                "n": len(data), "k": len(data)-r48, "d": d*d, "stabilizer_generators": 48,
                "stabilizer_rank": r48, "min_weight_logicals_per_axis": d*d,
                "minimal_logical_count_X": minimum_count,
                "minimal_logical_count_Z": minimum_count,
                "proof": "outer logical >=3 blocks, inner logical >=3 qubits: 3*3=9",
            },
        },
        "ideal": {
            "checked_state_stabilizers": len(checks),
            "state_stabilizers_plus1": sum(expect(gens, bas, p) == 1 for p in checks),
            "logical_Z_expectation": expect(gens, bas, pl(0, allmask)),
            "logical_X_expectation": expect(gens, bas, pl(allmask, 0)),
            "inner_prep_flags_all_Z_plus1": all(
                expect(gens, bas, pl(0, 1 << (8 * b + 7))) == 1 for b in range(8)),
            "alarm_block": {
                "inner_stabilizers_plus1": sum(expect(gens, bas, p) == 1 for p in ac),
                "logical_Z_expectation": expect(gens, bas, pl(0, am)),
                "logical_X_expectation": expect(gens, bas, pl(am, 0)),
                "physical_Z_plus1_count": sum(
                    expect(gens, bas, pl(0, 1 << (56 + q))) == 1 for q in range(7)),
                "all_physical_zero_required": False,
            },
            "note": "alarm is block logical Z parity; physical Z readings are not all zero",
        },
        "single_fault": single_fault(gates),
        "invisible_flip": invisible_flip(gates, checks + ac + [pl(0, am)] +
                                         [pl(0, 1 << (8*b+7)) for b in range(8)]),
    }


def write_outputs(m, out_path):
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    c = m["counts"]
    rows = [
        ("fig8a_H", 3, c["fig8a_H"]), ("fig8a_CX", 11, c["fig8a_CX"]),
        ("inner_blocks", 8, c["inner_blocks"]), ("data_qubits", 49, c["data_qubits"]),
        ("alarm_blocks", 1, c["alarm_blocks"]),
        ("distance", 9, m["code"]["concatenated"]["d"]),
        ("total_H", 45, c["total_H"]), ("total_CX", 165, c["total_CX"]),
        ("total_gates", 210, c["total_gates"]),
        ("total_physical_qubits", 64, c["total_physical_qubits"]),
    ]
    s = io.StringIO()
    w = csv.writer(s, lineterminator="\n")
    w.writerow(["item", "paper", "local", "delta"])
    for name, paper, local in rows:
        w.writerow([name, paper, local, local - paper])
    (out.parent / "comparison.csv").write_text(s.getvalue(), encoding="utf-8", newline="\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    write_outputs(compute(), args.output)


if __name__ == "__main__":
    main()
