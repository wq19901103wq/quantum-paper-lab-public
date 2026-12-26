"""Tacchino et al., arXiv:1811.02266v1. SF and HSGS circuits, Figs. 2–4."""
import argparse
import csv
import json
from pathlib import Path
import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Statevector
from qiskit_aer import AerSimulator
from scipy.stats import binom

OUT = Path(__file__).resolve().parents[1] / "results/tacchino-perceptron-20261227"
SHOTS = 8192
SEED = 20261227
TOL = 1e-10


def bits(label, n):
    m = 1 << n
    if not 0 <= label < (1 << m):
        raise ValueError("Label does not fit the image")
    return np.array([int(b) for b in f"{label:0{m}b}"], dtype=np.int16)


def classical(x, w):
    return (int((1-2*x) @ (1-2*w))/len(x))**2


def hyperedges(word):
    """Greedily fix phases by increasing Hamming weight, modulo global sign."""
    indices = np.arange(len(word))
    pending = word ^ word[0]
    for mask in sorted(range(1, len(word)), key=int.bit_count):
        if pending[mask]:
            yield mask
            pending[(indices & mask) == mask] ^= 1
    assert not pending.any()


def phase(qc, mask):
    wires = [j for j in range(mask.bit_length()) if (mask >> j) & 1]
    target = wires[-1]
    if len(wires) == 1:
        qc.z(target)
    else:
        qc.h(target)
        qc.mcx(wires[:-1], target)
        qc.h(target)


def encode(qc, word, method):
    if method == "HSGS":
        for mask in hyperedges(word):
            phase(qc, mask)
    elif method == "SF":
        for j in np.flatnonzero(word):
            zeros = [k for k in range(qc.num_qubits-1) if not (j >> k) & 1]
            for k in zeros:
                qc.x(k)
            phase(qc, len(word)-1)
            for k in zeros:
                qc.x(k)
    else:
        raise ValueError(method)


def circuit(x, w, method="HSGS"):
    n = len(x).bit_length()-1
    assert len(x) == len(w) == 2**n
    qc = QuantumCircuit(n+1)
    qc.h(range(n))
    encode(qc, x, method)
    encode(qc, w, method)
    qc.h(range(n))
    qc.x(range(n))
    qc.mcx(list(range(n)), n)
    return qc


def ideal(qc):
    return float(Statevector.from_instruction(qc).probabilities([qc.num_qubits-1])[1])


def sample(qc, backend, seed):
    measured = QuantumCircuit(qc.num_qubits, 1)
    measured.compose(qc, inplace=True)
    measured.measure(qc.num_qubits-1, 0)
    compiled = transpile(measured, backend, optimization_level=0, seed_transpiler=SEED)
    result = backend.run(compiled, shots=SHOTS, seed_simulator=seed).result()
    counts = result.get_counts()
    assert sum(counts.values()) == SHOTS
    return counts.get("1", 0)


def interval(p, comparisons):
    tail = .05/(2*comparisons)
    return binom.ppf([tail, 1-tail], SHOTS, p)/SHOTS


def save(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def compare(x, w):
    sf = ideal(circuit(x, w, "SF"))
    qc = circuit(x, w)
    prob = ideal(qc)
    expected = classical(x, w)
    return qc, dict(classical=expected, sf=sf, hsgs=prob,
                    max_error=max(abs(sf-expected), abs(prob-expected)))


def figure3(ref, out, backend):
    rows = []
    for i, w in np.ndindex(16, 16):
        qc, values = compare(bits(i, 2), bits(w, 2))
        original = ref["activation"][i][w]
        p = values["classical"]
        # Post hoc diagnostic only. v1 specifies shots for Fig. 4, not for 3d.
        count = sample(qc, backend, SEED+1000+16*i+w)
        lo, hi = interval(p, 512)
        rows.append(dict(input=i, weight=w, bar=original, **values,
                         delta=values["hsgs"]-original, within_readout=abs(values["hsgs"]-original)<=.005,
                         diagnostic_ones=count, low=lo, high=hi,
                         bar_in_interval=bool(lo-.0002 <= original <= hi+.0002),
                         sample_in_interval=bool(lo <= count/SHOTS <= hi)))
    save(out/"fig3.csv", rows)
    middle = [row for row in rows if row["classical"] == .25]
    bars = np.array([r["bar"] for r in middle])
    matrix = np.array([r["hsgs"] for r in rows]).reshape(16, 16)
    return dict(max_error=max(r["max_error"] for r in rows), max_bar_error=max(abs(r["delta"]) for r in rows),
                readout_pass=sum(r["within_readout"] for r in rows),
                unit_matches=int(np.sum(abs(matrix-1)<TOL)), orthogonal=int(np.sum(matrix<TOL)),
                boundary=len(middle), complement_error=float(abs(matrix-matrix[::-1]).max()),
                transpose_error=float(abs(matrix-matrix.T).max()), middle_mean=bars.mean(),
                middle_sd=bars.std(ddof=1), expected_sd=(.25*.75/SHOTS)**.5,
                diagnostic_bar_pass=sum(r["bar_in_interval"] for r in rows),
                diagnostic_sample_pass=sum(r["sample_in_interval"] for r in rows))


def figure4(ref, out, backend):
    rows = []
    w = bits(int(ref["weight"], 2), 4)
    for j, item in enumerate(ref["inputs"], 1):
        x = bits(int(item["bits"], 2), 4)
        qc, values = compare(x, w)
        count = sample(qc, backend, SEED+j)
        p, q, observed = values["classical"], item["qalg"], count/SHOTS
        lo, hi = interval(p, 16)
        # Each printed four-decimal estimate must identify exactly one integer count.
        compatible = [k for k in range(SHOTS+1) if abs(k/SHOTS-q) <= .00005]
        assert len(compatible) == 1
        d = int(np.count_nonzero(x != w))
        rows.append(dict(panel=j, **item, paper_ones=compatible[0], distance=d, **values, ones=count, sampled=observed,
                         delta_exact=values["hsgs"]-item["exact"], delta_sample=observed-q,
                         low=lo, high=hi, exact_pass=abs(values["hsgs"]-item["exact"])<=.00005,
                         paper_pass=bool(lo-.00005 <= q <= hi+.00005 and (p != 0 or q == 0)),
                         sample_pass=bool(lo <= observed <= hi),
                         label_pass=(observed>.5)==(q>.5)==(p>.5)==(min(d,16-d)<=2)))
    save(out/"fig4.csv", rows)
    return dict(max_error=max(r["max_error"] for r in rows),
                max_sample_delta=max(abs(r["delta_sample"]) for r in rows),
                **{k: sum(r[k] for r in rows) for k in ("exact_pass","paper_pass","sample_pass","label_pass")})


def all_patterns(weight, out):
    """Batched HSGS phase gates and Walsh-Hadamard layer for all 2^16 images."""
    labels = np.arange(65536)
    x = (labels[:, None] >> np.arange(15, -1, -1)) & 1
    target = bits(weight, 4)
    pending = x ^ x[:, :1]
    signs = np.ones(x.shape, dtype=np.int8)
    full = np.zeros(len(x), dtype=int)
    count = np.zeros_like(full)
    for mask in sorted(range(1, 16), key=int.bit_count):
        need = pending[:, mask].copy().astype(bool)
        affected = (np.arange(16) & mask) == mask
        pending[np.ix_(need, affected)] ^= 1
        signs[np.ix_(need, affected)] *= -1
        count += need
        if mask == 15:
            full += need
    assert not pending.any() and np.array_equal(signs, 1-2*(x ^ x[:, :1]))
    h = np.array([[1]])
    for _ in range(4):
        h = np.kron(h, [[1, 1], [1, -1]])
    # Integer numerators, denominator 16. X on every wire sends index 0 to 15.
    amplitudes = ((signs*signs[weight]) @ h.T)[:, ::-1]
    assert np.all(np.sum(amplitudes**2, axis=1) == 256)
    p = amplitudes[:, -1]**2 / 256
    d = np.count_nonzero(x != target, axis=1)
    truth = np.minimum(d, 16-d) <= 2
    by_distance = []
    for k in range(17):
        block = p[d == k]
        by_distance.append(dict(distance=k, images=len(block), pmin=min(block), pmax=max(block),
                                positive=int(sum(block>.5))))
    save(out/"distance.csv", by_distance)
    # The SF circuit actually flips every black pixel. Only a separate optimized
    # implementation could first complement a pattern with more than eight.
    raw = x.sum(axis=1)
    reduced = np.minimum(raw, 16-raw)
    return dict(total=len(labels), positive=int(sum(p>.5)), wrong=int(sum((p>.5)!=truth)),
                pmin_positive=min(p[truth]), pmax_negative=max(p[~truth]),
                sf_raw_max=int(max(raw)), sf_raw_mean=raw.mean(),
                sf_complement_max=int(max(reduced)), sf_complement_mean=reduced.mean(),
                hsgs_full_max=int(max(full)), hsgs_full_mean=full.mean(),
                hsgs_all_mean=count.mean(), hsgs_all_max=int(max(count)))


def run(ref, out):
    backend = AerSimulator(method="statevector", max_parallel_threads=1)
    x, w = bits(0xc000, 4), bits(0x3800, 4)
    _, fig2 = compare(x, w)
    fig2.update(input_masks=list(hyperedges(x)), weight_masks=list(hyperedges(w)))
    result = dict(fig2=fig2, fig3=figure3(ref, out, backend), fig4=figure4(ref, out, backend),
                  exhaustive=all_patterns(int(ref["weight"], 2), out))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference", type=Path, default=OUT/"reference.json")
    parser.add_argument("--output", type=Path, default=OUT/"metrics.json")
    args = parser.parse_args()
    ref = json.loads(args.reference.read_text())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    metrics = run(ref, args.output.parent)
    args.output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+"\n")
