"""Exact full-input BDSW recovery; Python 3.11 standard library only."""
import argparse
import ast
import csv
import json
from fractions import Fraction
from pathlib import Path

import bdsw_five as five

GENERATORS = ('XZZXI', 'IXZZX', 'XIXZZ', 'ZXIXZ')
LABELS = ('I', 'X', 'Z', 'Y')


def word_bits(word):
    return tuple(b for ch in word for b in
                 {'I': (0, 0), 'X': (0, 1), 'Z': (1, 0), 'Y': (1, 1)}[ch])


def symp(a, b):
    return sum(a[i]*b[i+1] + a[i+1]*b[i] for i in range(0, 10, 2)) % 2


def xor(a, b):
    return tuple(x ^ y for x, y in zip(a, b))


def span(generators):
    result = {(0,)*10}
    for g in generators:
        result |= {xor(x, g) for x in tuple(result)}
    return result


def weight(bits):
    return sum(any(bits[i:i+2]) for i in range(0, 10, 2))


def pauli(vector, bits):
    # XZ convention for Y; its omitted global phase cancels in all tests.
    result = [0]*32
    for i, amplitude in enumerate(vector):
        target, sign = i, 1
        for q in range(5):
            z, x = bits[2*q:2*q+2]
            if z and (i >> (4-q)) & 1:
                sign = -sign
            target ^= x << (4-q)
        result[target] = sign*amplitude
    return result


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def paper_vectors():
    tree = ast.parse(Path(__file__).with_name('bdsw_codewords.py').read_text())
    words = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in ('NEGATIVE', 'POSITIVE'):
                    words[target.id] = ast.literal_eval(node.value.func.value).split()
    v = [0]*32
    for key, sign in (('NEGATIVE', -1), ('POSITIVE', 1)):
        for word in words[key]:
            v[int(word, 2)] = 2*sign
    return [v, [v[i ^ 31] for i in range(32)]]


def circuit_vectors():
    vectors = []
    for logical in (0, 1):
        v = [0]*32
        v[16*logical] = 1
        for gate in reversed(five.GATES):
            kind, source, *target = gate
            mask = 1 << (5-source)
            out = [0]*32
            for i, amplitude in enumerate(v):
                if kind == 'Ry':  # transpose of [[1,1],[-1,1]], omit sqrt(2)
                    out[i & ~mask] += (-1 if i & mask else 1)*amplitude
                    out[i | mask] += amplitude
                elif kind == 'Z':
                    out[i] += (-1 if i & mask else 1)*amplitude
                else:
                    out[i ^ ((1 << (5-target[0])) if i & mask else 0)] += amplitude
            v = out
        vectors.append(v)
    return vectors  # six rotations: denominator sqrt(2)^6 = 8


def correction_conditions(vectors):
    errors = list(five.single_errors())
    images = [[pauli(v, e) for e in errors] for v in vectors]
    d89 = d90 = 0
    for i in range(16):
        for j in range(16):
            d89 = max(d89, abs(dot(images[0][i], images[0][j]) -
                                dot(images[1][i], images[1][j])))
            d90 = max(d90, abs(dot(images[1][i], images[0][j])))
    return dict(ordered_pairs=256, eq89_max= str(Fraction(d89, 64)),
                eq90_max=str(Fraction(d90, 64)))


def code_comparison():
    paper, circuit = paper_vectors(), circuit_vectors()
    def projection(v):
        return [[sum(c[i]*c[j] for c in v) for j in range(32)] for i in range(32)]
    p, c = projection(paper), projection(circuit)
    eigensigns = {}
    for name, vectors in (('paper', paper), ('figure18', circuit)):
        signs = []
        for g in GENERATORS:
            applied = [pauli(v, word_bits(g)) for v in vectors]
            signs.append(next((s for s in (1, -1) if all(
                a == [s*x for x in v] for a, v in zip(applied, vectors))), None))
        eigensigns[name] = signs
    zero = five.circuit(0)
    measurement_rows = [tuple(five.circuit(1 << (9-j))[i] ^ zero[i] for j in range(10))
                        for i in (3, 5, 7, 9)]
    derived = [tuple(row[i ^ 1] for i in range(10)) for row in measurement_rows]
    derived_words = [''.join(LABELS[2*g[i]+g[i+1]] for i in range(0,10,2)) for g in derived]
    derived_signs = [next((s for s in (1,-1) if all(
        pauli(v,g) == [s*x for x in v] for v in paper)), None) for g in derived]
    return dict(figure18_stabilizers=derived_words, figure18_stabilizer_signs=derived_signs,
        amplitude_max_difference=str(Fraction(max(
        abs(a-b) for v,w in zip(paper,circuit) for a,b in zip(v,w)), 8)),
        swapped_columns_exact=circuit == paper[::-1],
        projector_max_difference=str(Fraction(max(
            abs(p[i][j]-c[i][j]) for i in range(32) for j in range(32)), 64)),
        stabilizer_eigenvalues=eigensigns,
        correction={name: correction_conditions(v) for name,v in
                    (('paper',paper),('figure18',circuit),('swapped',circuit[::-1]))})


def independent_channel():
    generators = list(map(word_bits, GENERATORS))
    group = span(generators)
    def syndrome(e):
        return tuple(symp(e,g) for g in generators)
    lookup = {syndrome(e): e for e in five.single_errors()}
    counts = {k:[0]*6 for k in LABELS}
    success = set()
    # XXXX X and ZZZZZ define independent standard logical representatives.
    lx, lz = word_bits('XXXXX'), word_bits('ZZZZZ')
    for n in range(1024):
        e = five.bits(n)
        residual = xor(e, lookup[syndrome(e)])
        label = LABELS[2*symp(residual,lx)+symp(residual,lz)]
        counts[label][weight(e)] += 1
        if residual in group:
            success.add(n)
    return dict(generators=list(GENERATORS), group_size=len(group),
                commuting=all(symp(a,b)==0 for a in generators for b in generators),
                unique_single_error_syndromes=len(lookup), counts=counts), success


def expanded(coefficients):
    # Integer coefficients in ascending F powers; denominator 3^5.
    from math import comb
    result = [0]*6
    for w,c in enumerate(coefficients):
        for j in range(w+1):
            result[5-w+j] += c*3**(5-w)*comb(w,j)*(-1)**j
    return dict(numerator_ascending_F=result, denominator=243)


def evaluate():
    refs = five.references()
    table = {five.bits(r['measurement']+'000000')[:4]: five.bits(r['final'])[:2]
             for r in refs}
    rows, channels = [], {}
    for name, transform in (('figure18',five.circuit),('eq77_78',five.affine)):
        counts = {k:[0]*6 for k in LABELS}
        lookup = five.recovery_map(transform)
        for n in range(1024):
            e = five.bits(n)
            y = transform(e)
            s = five.measurement(y)
            recovered = xor(y[:2],table[s])
            label = LABELS[2*recovered[0]+recovered[1]]
            counts[label][weight(e)] += 1
            rows.append(dict(implementation=name,input=five.string(e),weight=weight(e),
                             measurement=five.string(s),recovery=five.string(table[s]),
                             logical=label,own_table_ambiguous=len(lookup.get(s,set())) != 1))
        channels[name] = dict(counts=counts, polynomial={k:expanded(v) for k,v in counts.items()},
                              own_table_syndromes=len(lookup),
                              ambiguous_syndromes=sum(len(v)>1 for v in lookup.values()),
                              missing_syndromes=16-len(lookup),
                              physical_channel=name=='figure18')
    independent, success = independent_channel()
    actual = {int(r['input'],2) for r in rows if r['implementation']=='figure18' and r['logical']=='I'}
    codewords = code_comparison()
    derived = list(map(word_bits,codewords['figure18_stabilizers']))
    group = span(derived)
    def syndrome(e):
        return tuple(symp(e,g) for g in derived)
    correction = {syndrome(e):e for e in five.single_errors()}
    code_success = {n for n in range(1024) if xor(five.bits(n),
                    correction[syndrome(five.bits(n))]) in group}
    codewords['full_recovery_success_set_difference'] = len(code_success ^ actual)
    codewords['swapped_full_recovery_counts'] = [sum(weight(five.bits(n)) == w
                                                       for n in code_success) for w in range(6)]
    return dict(source='quant-ph/9604024v2 Fig.18 Table3 Eqs.(77)-(78),(89)-(92)',
                tolerance=0, inputs_per_implementation=1024, training_steps=0,
                selection='fixed table3; no optimization',
                polynomial_basis='sum c[w]*F**(5-w)*((1-F)/3)**w',
                channels=channels, codewords=codewords, independent=independent,
                independent_success_set_difference=len(success ^ actual),
                paper_single_error_target=[1,15],
                figure18_single_error_difference=[channels['figure18']['counts']['I'][0]-1,
                                                  channels['figure18']['counts']['I'][1]-15],
                higher_weight_paper_values=None), rows


def run(output):
    metrics, rows = evaluate()
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(metrics,ensure_ascii=False,indent=2)+'\n', encoding='utf-8')
    with output.with_name('comparison.csv').open('w',newline='',encoding='utf-8') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    return metrics


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    print(json.dumps(run(parser.parse_args().output),ensure_ascii=False,indent=2))
