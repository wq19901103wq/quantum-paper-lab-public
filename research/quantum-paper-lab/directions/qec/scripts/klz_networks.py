"""KLZ v1 conservative threshold accounting, with circuit-level cross-checks."""
import argparse
from collections import Counter
import csv
from itertools import combinations, product
import json
import math
from pathlib import Path
import re
import tarfile

import numpy as np
import klz_thresholds as old


BASE = Path(__file__).resolve().parents[1]/"results/klz-networks-20261226"
I = np.eye(2)
N, S = I[::-1], np.diag([1., -1.])
H, SI = (N+S)/np.sqrt(2), np.diag([1, 1j])
ERRORS = dict(I=I, N=N, S=S, NS=N@S)
LIMIT = 1e-12


def schedule():
    """One just-in-time implementation. 0..3 cat, 4 verification, 5..8 data.

    Preparations and post-operation faults are locations. Measurements have
    no additional location. The verifier checks one qubit from either branch.
    """
    return [
        [("prep", 0)],
        [("H", 0), ("prep", 1)],
        [("cx", 0, 1), ("prep", 2), ("prep", 3)],
        [("cx", 0, 2), ("cx", 1, 3), ("prep", 4)],
        [("cx", 2, 4), ("idle", 0), ("idle", 1), ("idle", 3)],
        [("cx", 3, 4), ("idle", 0), ("idle", 1), ("idle", 2)],
        [("check", 4), *(("idle", j) for j in range(4))],
        [("H", j) for j in range(4)],
        [("cx", j+5, j) for j in range(4)],
    ]


def single_faults():
    """Propagate every nonidentity Pauli after each scheduled location."""
    events = [gate for layer in schedule() for gate in layer]
    stats = Counter()
    for i, (op, *wires) in enumerate(events):
        if op == "check":
            continue
        for faults in product(range(4), repeat=len(wires)):
            if not any(faults):
                continue
            x, z = [0]*9, [0]*9
            for j, fault in zip(wires, faults):
                x[j], z[j] = fault & 1, fault >> 1
            for gate, a, *target in events[i+1:]:
                if gate == "H":
                    x[a], z[a] = z[a], x[a]
                elif gate == "cx":
                    b, = target
                    x[b] ^= x[a]
                    z[a] ^= z[b]
                elif gate == "check" and x[a]:
                    stats["rejected"] += 1
                    break
            else:
                # A Z on all four data sites is the measured stabilizer.
                weight = min(sum(x[j] | (z[j]^flip) for j in range(5, 9)) for flip in (0, 1))
                stats[f"weight_{weight}"] += 1
    return dict(stats)


def recovery(width):
    """Cross halves of first attempt or cross attempts, as defined on p. 8."""
    labels = [half for half in range(4) for _ in range(width)]
    return sum(a < 2 and a != b for a, b in combinations(labels, 2))


def propagated(width, extra, blocks):
    """Remove cross pairs of distinct later extraction groups from each window."""
    labels = [-1]*(blocks*width+extra)
    labels.extend(k for k in range(2*blocks) for _ in range(width))
    return sum(a == -1 or a == b for a, b in combinations(labels, 2))


def calculate(width, memory):
    r = recovery(width)
    after_gate = propagated(width, 21, 2)
    # Effective H-measurement budgets from the TeX preamble, not a gate synthesis.
    check = width + (18 if memory else 9) + 7*(8 + (12 if memory else 0))
    after_prep = 2*propagated(width, check+7, 1) + check**2
    return r, after_gate, after_gate+2*r, after_prep, 2*r


def read_source(source):
    with tarfile.open(source) as archive:
        tex = archive.extractfile("xxx.tex").read().decode("latin-1")
    values = re.findall(r"\\newcommand\{\\([a-z]+)\}\{\{?([0-9.]+)\}?\}", tex)
    names = list(old.PAPER_MACROS)+["ottt", "mttt", "pittt", "mpittt"]
    return {key:float(dict(values)[key]) for key in names}


def counts(paper):
    sched = [op for layer in schedule() for op, *_ in layer]
    m = sched.count("idle")
    o = len(sched)-m-sched.count("check")
    w, v = 6*o+7, 6*(o+m)+7
    op, mem = calculate(w, False), calculate(v, True)
    got = dict(ooo=o, mmm=m, xxx=w, yyy=v-w, xpyyy=v,
               uuu=recovery(7*o+7), vvv=recovery(7*(o+m)+7))
    got.update(zip(("zzz", "ppp", "offf", "orttt", "oettt"), op))
    got.update(zip(("mzzz", "qqq", "mfff", "mrttt", "mettt"), mem))
    rows = [dict(name=k, paper=paper[k], computed=x, delta=x-paper[k], matches=x==paper[k])
            for k, x in got.items()]
    totals = dict(ottt=op[2], mttt=mem[2], pittt=op[3]+op[4], mpittt=mem[3]+mem[4])
    for k, f in totals.items():
        t = 1e6/f
        rows.append(dict(name=k, paper=paper[k], computed=t, delta=t-paper[k],
                         matches=round(t, 1)==paper[k]))
    # Literal printed versions, retained separately from the combinatorial count.
    diagnostics = dict(memory_recovery_literal=v+(2*v)**2,
                       memory_prep_comment=889**2-2*v**2+339**2,
                       naive_positions=14*(7*6*2+2), naive_pairs=math.comb(14*(7*6*2+2), 2))
    return rows, totals, diagnostics


def recurrence(totals):
    rows = []
    for name, f in totals.items():
        for ratio in (.5, .99, 1., 1.01):
            start = current = ratio/f
            for h in range(1, 6):
                current = f*current**2
                predicted = ratio**(2**h)/f
                rows.append(dict(name=name, ratio=ratio, h=h, initial=start,
                                 bound=current, formula=predicted, delta=current-predicted))
    cases = []
    for r, m in product((1, 2, 4, 8), range(2, 129)):
        h = 1
        while r*2**h <= m:
            h += 1
        measured = old.min_levels(2**(m-1), .5, 2.**(-r))
        cases.append(dict(r=r, m=m, minimum=h, iterated=measured, delta=measured-h,
                          previous_equal=bool(r*2**(h-1)==m), budget=1024**h,
                          continuous=old.overhead_bound(2**(m-1), .5, 2.**(-r))))
    return rows, cases


def control(n, gate, controls, target):
    """Wire 0 is the most significant bit."""
    out = np.eye(2**n, dtype=complex)
    mask = 1 << (n-1-target)
    for j in range(2**n):
        if not (j & mask) and all(j & (1 << (n-1-i)) for i in controls):
            out[np.ix_([j, j+mask], [j, j+mask])] = gate
    return out


def conjugations():
    data = []
    for name, gate in (("N", N), ("S", S), ("H", H), ("Si", SI),
                       ("CNOT", control(2, N, [0], 1))):
        basis = ERRORS if name != "CNOT" else {a+"|"+b:np.kron(x, y)
            for a, x in ERRORS.items() for b, y in ERRORS.items()}
        for label, error in basis.items():
            v = gate.conj().T @ error @ gate
            overlaps = {k: np.trace(m.T @ v)/len(v) for k, m in basis.items()}
            key = max(overlaps, key=lambda k: abs(overlaps[k]))
            coefficient = overlaps[key]
            phase = min((1, -1, 1j, -1j), key=lambda x:abs(coefficient-x))
            data.append(dict(gate=name, error=label, image=key, phase=str(phase),
                             residual=np.max(np.abs(v-phase*basis[key]))))
    return data


def syndromes():
    """Six commutation parities of the p. 5 checks on each correctable product."""
    z = (0b1111000, 0b1100110, 0b1010101)
    choices = [0]+[1 << j for j in range(7)]
    # The three data supports read from Fig. 2, numbering wires from the top.
    drawing = (0b0010111, 0b0101110, 0b1011100)
    def space(rows):
        a, b, c = rows
        return {0, a, b, c, a ^ b, a ^ c, b ^ c, a ^ b ^ c}
    def columns(matrix):
        return [tuple((r >> i)&1 for r in matrix) for i in range(7)]
    order = [columns(z).index(c)+1 for c in columns(drawing)]
    reordered = tuple(sum(((r >> (j-1)) & 1) << i for i, j in enumerate(order)) for r in z)
    def parity(supports, error):
        return tuple((w & error).bit_count()%2 for w in supports)

    found = set()
    agreements = 0
    for x, s in product(choices, repeat=2):
        text = parity(reordered, x) + parity(reordered, x ^ s)
        found.add(text)
        # Z,Y checks from Z,X outcomes. Each support has weight four.
        p, q = parity(drawing, x), parity(drawing, s)
        agreements += text == p + tuple(a ^ b for a, b in zip(p, q))
    return dict(distinct=len(found), transformed_matches=agreements,
                identical_row_space=space(z)==space(drawing),
                figure_column_types=len(set(columns(drawing))), figure_to_text=order,
                after_permutation=space(reordered)==space(drawing))


def rotation(t):
    return I*math.cos(t)+(N@S)*math.sin(t)


def residual(a, b):
    return float(np.max(np.abs(a-b)))


def examples():
    """Evaluate all input amplitudes, including the borrowed qubit in Fig. 1."""
    sign = control(3, S, [0], 2)
    top = sign @ control(3, rotation(-np.pi/4), [1], 2) @ sign @ control(3, rotation(np.pi/4), [1], 2)
    h = control(4, H, [], 2)
    ch = control(4, H, [0], 3)
    target = control(4, N, [0, 1], 2)

    def bottom(g):
        branch = control(4, g, [1, 2], 3)
        return h @ branch @ ch @ branch @ ch @ h

    actual = bottom(N@S)
    alternative = target @ control(4, N, [1], 2)
    # Fig. 5: top injection branches after the feed-forward correction.
    t = np.pi/8
    branch0 = (math.cos(t)*I + math.sin(t)*N@S)/np.sqrt(2)
    branch1 = rotation(2*t) @ (math.cos(t)*I - math.sin(t)*N@S)/np.sqrt(2)
    expected = rotation(t)/np.sqrt(2)
    prep = np.array([math.cos(t), math.sin(t)])
    return dict(ccns=residual(top, control(3, N@S, [0, 1], 2)),
                toffoli=residual(actual, target),
                matching_columns=int(np.sum(np.max(abs(actual-target), axis=0)<LIMIT)),
                inverted_first_control=residual(actual, alternative),
                conditional_phase_diagnostic=residual(bottom(1j*N@S), target),
                injection=[residual(branch0, expected), residual(branch1, expected)],
                hadamard=residual(rotation(t)@S@rotation(-t), H),
                desired_state=residual((I+H)/2, np.outer(prep, prep)),
                pi8_branch_correction=residual(rotation(np.pi/2)@(I-H)@rotation(-np.pi/2)/2, np.outer(prep, prep)),
                table1_n_symbol=residual(N, N@S), table1_h_norm=residual((N+S).T@(N+S), I),
                corrected_si=residual(N@SI, -1j*SI@N@S))


def write_csv(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(output, source=None):
    output.parent.mkdir(parents=True, exist_ok=True)
    if source:
        paper = read_source(source)
        output.with_name("macros.json").write_text(json.dumps(paper, indent=2)+"\n")
    else:
        paper = json.loads((BASE/"macros.json").read_text())
    table, totals, literal = counts(paper)
    levels, costs = recurrence(totals)
    propagation = conjugations()
    for name, rows in (("counts", table), ("conjugations", propagation),
                       ("levels", levels), ("overhead", costs)):
        write_csv(output.with_name(name+".csv"), rows)
    original = old.check_conjugation()
    result = dict(paper_id="doi:10.1098/rspa.1998.0166", totals=totals, literal=literal,
                  counts_match=sum(r["matches"] for r in table[:17]),
                  thresholds_match=sum(r["matches"] for r in table[17:]),
                  schedule=schedule(), fault_tally=single_faults(), syndromes=syndromes(),
                  table_ii=original, strict=sum(r["exact"] for r in original),
                  phase=sum(r["up_to_phase"] for r in original),
                  propagation_error=max(r["residual"] for r in propagation),
                  examples=examples(), max_bound_delta=max(abs(r["delta"]) for r in levels),
                  overhead=dict(trials=len(costs), failures=sum(c["delta"] != 0 for c in costs),
                                previous_equal=sum(c["previous_equal"] for c in costs),
                                strict=sum(c["budget"]>c["continuous"] for c in costs)))
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--source", help="quant-ph/9702058v1 source archive")
    args = p.parse_args()
    print(run(args.output, args.source)["totals"])
