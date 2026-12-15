"""Signed local Clifford correspondence; exact Python 3.11 standard library."""

import argparse
import csv
import itertools
import json
from fractions import Fraction
from pathlib import Path
import bdsw_recovery as r

f = r.five
EXT = r.GENERATORS
TARGET = ("XZIZX", "IXYYX", "ZIZXX", "IZXXZ")
WORDS = ("", "H", "S", "HS", "SH", "HSH")
AXES = "IXYZ"


def mul(a, b):
    phase, out = 1, ""
    for x, y in zip(a, b):
        if x == "I":
            out += y
        elif y == "I":
            out += x
        elif x == y:
            out += "I"
        else:
            out += next(z for z in "XYZ" if z not in (x, y))
            phase *= 1j if x + y in ("XY", "YZ", "ZX") else -1j
    return phase, out


def group(gs):
    result = {}
    for mask in range(16):
        p, w = 1, "IIIII"
        for j, g in enumerate(gs):
            if mask >> j & 1:
                t, w = mul(w, g)
                p *= t
        result[w] = (int(p.real) if isinstance(p, complex) else p, mask)
    return result


def axis(ch, word):
    sign = 1
    for gate in reversed(word):
        if gate == "H":
            if ch == "Y":
                sign *= -1
            ch = dict(I="I", X="Z", Z="X", Y="Y")[ch]
        else:
            if ch == "Y":
                sign *= -1
            ch = dict(I="I", X="Y", Y="X", Z="Z")[ch]
    return sign, ch


def transform(w, words, perm, correction="IIIII"):
    sign, out = 1, ["I"] * 5
    for q, dest in enumerate(perm):
        s, ch = axis(w[q], words[q])
        sign *= s
        out[dest] = ch
    out = "".join(out)
    if r.symp(r.word_bits(out), r.word_bits(correction)):
        sign *= -1
    return sign, out


def find_mapping():
    target = group(TARGET)
    checked = 0
    for perm in itertools.permutations(range(5)):
        for words in itertools.product(WORDS, repeat=5):
            checked += 1
            mapped = [transform(w, words, perm) for w in EXT]
            if not all(w in target for _, w in mapped):
                continue
            for n in range(1024):
                correction = bits_word(f.bits(n))
                if all(
                    s * (-1) ** r.symp(r.word_bits(w), r.word_bits(correction))
                    == target[w][0]
                    for s, w in mapped
                ):
                    return words, perm, correction, checked
    raise RuntimeError("no signed local Clifford correspondence")


def bits_word(e):
    return "".join(r.LABELS[2 * e[i] + e[i + 1]] for i in range(0, 10, 2))


def apply(w, v):
    # Hermitian Y=iXZ; Gaussian integers are represented exactly by complex.
    return [x * (1j) ** w.count("Y") for x in r.pauli(v, r.word_bits(w))]


def local(v, gate, q):
    mask, out = 1 << (4 - q), [0] * 32
    for i, a in enumerate(v):
        if gate == "S":
            out[i] += a * (1j if i & mask else 1)
        else:
            out[i & ~mask] += a
            out[i | mask] += -a if i & mask else a
    return out


def move(v, words, perm, correction):
    h = 0
    for q, word in enumerate(words):
        for gate in reversed(word):
            v = local(v, gate, q)
            h += gate == "H"
    out = [0] * 32
    for i, a in enumerate(v):
        j = sum(((i >> (4 - q)) & 1) << (4 - d) for q, d in enumerate(perm))
        out[j] = a
    return apply(correction, out), h


def inner(a, b):
    return sum(complex(x).conjugate() * y for x, y in zip(a, b))


def gaussian(z, denominator=1):
    return [
        str(Fraction(int(z.real), denominator)),
        str(Fraction(int(z.imag), denominator)),
    ]


def syndrome(w, gs):
    return tuple(r.symp(r.word_bits(w), r.word_bits(g)) for g in gs)


def decoder(gs):
    return {syndrome(bits_word(e), gs): bits_word(e) for e in f.single_errors()}


def residual(w, gs, lookup):
    return mul(w, lookup[syndrome(w, gs)])[1]


def logical_matrix(w, vectors, norm):
    return [[gaussian(inner(a, apply(w, b)), norm) for b in vectors] for a in vectors]


def evaluate():
    words, perm, correction, checked = find_mapping()
    tg, eg = group(TARGET), group(EXT)
    images = [transform(g, words, perm, correction) for g in EXT]
    masks = [tg[w][1] for _, w in images]
    # Canonical external basis: +stabilizers, +ZZZZZ, positive seed overlap.
    v = [1] + [0] * 31
    for g in EXT:
        v = [a + b for a, b in zip(v, apply(g, v))]
    ext = [v, apply("XXXXX", v)]
    norm = int(inner(v, v).real)
    moved = [move(v, words, perm, correction)[0] for v in ext]
    h = sum(w.count("H") for w in words)
    paper, circuit = r.paper_vectors(), r.circuit_vectors()
    # <paper_i | C external_j>: denominator sqrt(64*norm*2**h).
    overlap = [[inner(a, b) for b in moved] for a in paper]
    overlap_den2 = 64 * norm * 2**h
    ld, td = decoder(EXT), decoder(TARGET)
    table = {
        tuple(map(int, x["measurement"])): tuple(map(int, x["final"][:2]))
        for x in f.references()
    }
    rows = []
    failures = dict(
        syndrome=0, measurement=0, success=0, logical=0, signed_stabilizer=0
    )
    # Logical X/Z pulled through C; compare signs and axes on actual codewords.
    logical_images = {
        g: transform(g, words, perm, correction) for g in ("XXXXX", "ZZZZZ")
    }
    for n in range(1024):
        w = bits_word(f.bits(n))
        _, mapped = transform(w, words, perm, correction)
        se, st = syndrome(w, EXT), syndrome(mapped, TARGET)
        predicted = tuple(
            sum(st[k] for k in range(4) if mask >> k & 1) % 2 for mask in masks
        )
        failures["syndrome"] += se != predicted
        re, rt = residual(w, EXT, ld), residual(mapped, TARGET, td)
        ok_e, ok_t = re in eg, rt in tg
        y = f.circuit(r.word_bits(mapped))
        # Fig18 has an affine no-error syndrome: 0001.
        measured = f.measurement(y)
        failures["measurement"] += st != r.xor(measured, (0, 0, 0, 1))
        recovered = r.xor(y[:2], table[measured])
        ok_f = recovered == (0, 0)
        failures["success"] += ok_e != ok_t or ok_t != ok_f
        _, mr = transform(re, words, perm, correction)
        le = tuple(
            r.symp(r.word_bits(mr), r.word_bits(logical_images[g][1]))
            for g in ("XXXXX", "ZZZZZ")
        )
        lt = tuple(
            r.symp(r.word_bits(rt), r.word_bits(logical_images[g][1]))
            for g in ("XXXXX", "ZZZZZ")
        )
        failures["logical"] += le != lt
        rows.append(
            dict(
                external_error=w,
                figure18_error=mapped,
                external_syndrome_lowbit_first="".join(map(str, se)),
                target_syndrome="".join(map(str, st)),
                figure18_measurement="".join(map(str, measured)),
                external_success=int(ok_e),
                figure18_success=int(ok_f),
                mapped_logical="".join(map(str, le)),
                target_logical="".join(map(str, lt)),
            )
        )
    for s, w in images:
        failures["signed_stabilizer"] += any(
            apply(w, v) != [s * a for a in v] for v in paper
        )
    table_rows = []
    for ref in f.references():
        e = f.bits(ref["initial"])
        external = next(
            x["external_error"] for x in rows if x["figure18_error"] == bits_word(e)
        )
        actual = f.circuit(e)
        table_rows.append(
            dict(
                external_error=external,
                paper_input=ref["initial"],
                final=f.string(actual),
                paper_final=ref["final"],
                difference=int(f.string(actual) != ref["final"]),
            )
        )
    # Affine printed matrix remains a separate, unmodified object.
    matrix = f.evaluate()[0]
    code = r.code_comparison()
    metrics = dict(
        tolerance=0,
        inputs=1024,
        training_steps=0,
        source="quant-ph/9604024v2 Fig18 Table3 Eqs91/92",
        external_commit="5e54a4fe0a48e7c46b443b4ce4b48904a0b5b17d",
        external_sha256="c1554036e7c1d195998c4d6c28ffe95e14650b544b0b733da94d3353c64f9732",
        selection="first fixed-position axis mapping; first Pauli sign correction",
        mapping=dict(
            words=list(words),
            source_to_target=list(perm),
            output_pauli=correction,
            candidates_checked=checked,
            generator_images=images,
            external_generator_target_masks=masks,
            syndrome_rule="s_external[j]=parity(mask[j] & s_target); first bit low",
            figure18_syndrome_offset="0001",
        ),
        mismatches=failures,
        table3=table_rows,
        external_basis="project +EXT from |00000>, logical1=XXXXX logical0; Z=ZZZZZ",
        basis_overlap=dict(
            numerators=[[gaussian(z) for z in row] for row in overlap],
            common_denominator_squared=overlap_den2,
        ),
        mapped_external_logical_axes={
            g: dict(sign=s, word=w, paper_matrix=logical_matrix(w, paper, 64))
            for g, (s, w) in logical_images.items()
        },
        external_logical_matrices={
            g: logical_matrix(g, ext, norm) for g in ("XXXXX", "ZZZZZ")
        },
        figure18_paper_overlap=[
            [gaussian(inner(a, b), 64) for b in circuit] for a in paper
        ],
        original_fixed_basis_amplitude_difference=code["amplitude_max_difference"],
        original_projector_difference=code["projector_max_difference"],
        author_matrix_differences=matrix["matrix_differences"],
        author_matrix_fixed_table_single_errors=sum(
            r.xor(f.affine(e)[:2], table[f.measurement(f.affine(e))]) == (0, 0)
            for e in f.single_errors()
        ),
        passed=not any(failures.values())
        and not any(x["difference"] for x in table_rows),
    )
    return metrics, rows


def run(output):
    metrics, rows = evaluate()
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with output.with_name("comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    print(json.dumps(run(parser.parse_args().output), ensure_ascii=False, indent=2))
