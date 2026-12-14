"""Exact Bell-label simulation of BDSW Fig.18 and Eqs.(69),(77),(78)."""
import argparse
import csv
import json
import hashlib
from pathlib import Path

MATRIX = tuple(tuple(map(int, row)) for row in (
    "1000010100", "0110000010", "0010000010", "1001000110",
    "0000010010", "0010111110", "0000010100", "0000011010",
    "0100000010", "0001101001"))
OFFSET = (0, 0, 0, 0, 0, 0, 0, 0, 0, 1)
# Last three rotations form one parallel layer; indices below are one-based.
LAYERS = (
    (("BXOR", 2, 5),), (("Ry", 5),), (("BXOR", 3, 4),),
    (("Z", 5),), (("Ry", 4),), (("BXOR", 5, 3),),
    (("BXOR", 1, 4),), (("BXOR", 3, 2),), (("BXOR", 3, 4),),
    (("Ry", 2),), (("BXOR", 2, 1),),
    (("Ry", 2), ("Ry", 3), ("Ry", 5)))
GATES = tuple(g for layer in LAYERS for g in layer)
REFERENCE = Path(__file__).resolve().parents[1] / "results/bdsw-five-20261214/reference.csv"


def bits(value):
    if isinstance(value, int):
        if not 0 <= value < 1024:
            raise ValueError("label must be in [0,1024)")
        return tuple(map(int, f"{value:010b}"))
    value = tuple(map(int, value))
    if len(value) != 10 or any(x not in (0, 1) for x in value):
        raise ValueError("expected ten binary digits")
    return value


def string(value):
    return "".join(map(str, value))


def circuit(value, inverse=False):
    x = list(bits(value))
    for gate in reversed(GATES) if inverse else GATES:
        kind, pair, *target = gate
        p = 2 * (pair - 1)
        if kind == "Ry":
            x[p], x[p+1] = x[p+1], x[p]
        elif kind == "Z":
            x[p] ^= 1
        else:
            t = 2 * (target[0] - 1)
            x[p] ^= x[t]
            x[t+1] ^= x[p+1]
    return tuple(x)


def affine(value):
    x = bits(value)
    return tuple((sum(a*b for a, b in zip(row, x)) + bias) % 2
                 for row, bias in zip(MATRIX, OFFSET))


def affine_inverse(value):
    """Solve M x = w+b over GF(2); do not reuse the gate sequence."""
    y = bits(value)
    rows = [list(row) + [y[i] ^ OFFSET[i]] for i, row in enumerate(MATRIX)]
    for col in range(10):
        pivot = next(i for i in range(col, 10) if rows[i][col])
        rows[col], rows[pivot] = rows[pivot], rows[col]
        for i in range(10):
            if i != col and rows[i][col]:
                rows[i] = [a ^ b for a, b in zip(rows[i], rows[col])]
    return tuple(row[-1] for row in rows)


def measurement(value):
    return tuple(value[i] for i in (3, 5, 7, 9))


def references():
    with REFERENCE.open(newline="") as f:
        return list(csv.DictReader(f))


def verify_source(source):
    """Check the original v2 TeX transcription independently of both transformations."""
    raw = (source / "EPP30.tex").read_bytes()
    if hashlib.sha256(raw).hexdigest() != "f0c0bed6a67adacd94b49a731429e493f4ee93fbaeb560a8182303bdb2c52ecf":
        raise ValueError("expected quant-ph/9604024v2 EPP30.tex")
    lines = raw.decode("latin1").splitlines()
    table = []
    for line in lines[2688:2704]:
        a = line.strip().rstrip("\\").split("&")
        table.append(dict(i=a[0], initial="".join(a[1:6]), final="".join(a[6:11]),
                          measurement="".join(a[11:])))
    matrix = tuple(bits(line.split("\\")[0].replace("&", "")) for line in lines[2735:2745])
    offset = bits("".join(ch for ch in lines[2749] if ch in "01"))
    if table != references() or matrix != MATRIX or offset != OFFSET:
        raise ValueError("source differs from archived table or affine map")


def single_errors():
    yield bits(0)
    for pair in range(5):
        for error in ("01", "10", "11"):
            yield bits("00"*pair + error + "00"*(4-pair))


def recovery_map(transform):
    result = {}
    for x in single_errors():
        y = transform(x)
        syndrome = measurement(y)
        result.setdefault(syndrome, set()).add(y[:2])
    return result


def recover(output, lookup):
    candidates = lookup[measurement(output)]
    if len(candidates) != 1:
        return None
    return tuple(a ^ b for a, b in zip(output[:2], next(iter(candidates))))


def evaluate():
    rows = []
    for ref in references():
        x = bits(ref["initial"])
        for name, transform in (("figure18", circuit), ("eq77_78", affine)):
            y = transform(x)
            final, measured = string(y), string(measurement(y))
            rows.append(dict(i=ref["i"], implementation=name,
                             initial=ref["initial"], expected_final=ref["final"],
                             actual_final=final, expected_measurement=ref["measurement"],
                             actual_measurement=measured,
                             final_match=final == ref["final"],
                             measurement_match=measured == ref["measurement"]))
    labels = list(map(bits, range(1024)))
    c, a = list(map(circuit, labels)), list(map(affine, labels))
    recovery = {}
    for name, transform in (("figure18", circuit), ("eq77_78", affine)):
        lookup = recovery_map(transform)
        recovery[name] = dict(unique_syndromes=len(lookup),
                             ambiguous_syndromes=sum(len(v) > 1 for v in lookup.values()),
                             recovered=sum(recover(transform(x), lookup) == (0, 0)
                                           for x in single_errors()))
    result = dict(
        scope="quant-ph/9604024v2, Figure 18, Table 3, Eqs. (77)-(78)",
        paper_reproduced=False, training_steps=0,
        inputs=1024, circuit_unique=len(set(c)), affine_unique=len(set(a)),
        implementations_equal=sum(x == y for x, y in zip(c, a)),
        inverse_recovered=sum(circuit(circuit(x), inverse=True) == x for x in labels),
        affine_inverse_recovered=sum(affine_inverse(affine(x)) == x for x in labels),
        table={name: dict(final_matches=sum(r["final_match"] for r in rows if r["implementation"] == name),
                         measurement_matches=sum(r["measurement_match"] for r in rows if r["implementation"] == name))
               for name in ("figure18", "eq77_78")},
        recovery=recovery,
        operations=dict(paper_operations=12, layers=len(LAYERS), elementary_gates=len(GATES),
                        bxor=sum(g[0] == "BXOR" for g in GATES)),
        mismatches=[r for r in rows if not (r["final_match"] and r["measurement_match"])])
    zero = circuit(0)
    derived = tuple(tuple(circuit(1 << (9-j))[i] ^ zero[i] for j in range(10))
                    for i in range(10))
    result["matrix_differences"] = [dict(row=i+1, column=j+1, paper=MATRIX[i][j],
                                       circuit=derived[i][j])
                                    for i in range(10) for j in range(10)
                                    if MATRIX[i][j] != derived[i][j]]
    result["circuit_derived_matrix"] = [string(row) for row in derived]
    # Diagnostic only: move column 2's contribution from row 9 to row 8.
    def amended(value):
        y = list(affine(value))
        y[7] ^= bits(value)[1]
        y[8] ^= bits(value)[1]
        return tuple(y)
    result["diagnostic_amended_equal"] = sum(amended(x) == circuit(x) for x in labels)
    return result, rows


def run(output):
    result, rows = evaluate()
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    with output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source", type=Path, help="unpacked quant-ph/9604024v2")
    args = parser.parse_args()
    if args.source:
        verify_source(args.source)
    print(json.dumps(run(args.output), indent=2, ensure_ascii=False))
