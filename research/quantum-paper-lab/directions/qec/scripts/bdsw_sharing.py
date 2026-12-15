"""BDSW Fig.12: exact density matrices and finite balanced label ensembles."""
import argparse
import csv
from fractions import Fraction as Q
import hashlib
import itertools
import json
from math import comb
from pathlib import Path


def eye(d):
    return [[Q(i == j, d) for j in range(d)] for i in range(d)]


def mix(a, b, q):
    return [[q*x+(1-q)*y for x, y in zip(ar, br)]
            for ar, br in zip(a, b)]


def tensor(a, b):
    return [[x*y for x in ar for y in br] for ar in a for br in b]


def trace_out(rho, keep, n):
    """Partial trace, ordered keep axes, big-endian computational basis."""
    d = 2**len(keep)
    out = [[Q(0) for _ in range(d)] for _ in range(d)]
    bits = list(itertools.product(range(2), repeat=n))
    drop = [k for k in range(n) if k not in keep]
    for i, x in enumerate(bits):
        u = sum(x[k] << (len(keep)-1-j) for j, k in enumerate(keep))
        for j, y in enumerate(bits):
            if all(x[k] == y[k] for k in drop):
                v = sum(y[k] << (len(keep)-1-jj) for jj, k in enumerate(keep))
                out[u][v] += rho[i][j]
    return out


def singlet():
    return [[Q(1, 2)*([0, 1, -1, 0][i])*([0, 1, -1, 0][j])
             for j in range(4)] for i in range(4)]


def branch(label):
    """Actual 8x8 state, including independent maximally mixed vacant qubit."""
    if label not in ("B", "C"):
        raise ValueError("label must be B or C")
    s = singlet()
    bits = list(itertools.product(range(2), repeat=3))
    partner, vacant = (1, 2) if label == "B" else (2, 1)
    return [[s[2*x[0]+x[partner]][2*y[0]+y[partner]]
             * Q(x[vacant] == y[vacant], 2) for y in bits] for x in bits]


def werner(f):
    s = singlet()
    return [[f*s[i][j]+(1-f)*Q((i == j)-s[i][j], 3)
             for j in range(4)] for i in range(4)]


def error(a, b):
    return max(abs(x-y) for ar, br in zip(a, b) for x, y in zip(ar, br))


def fidelity(rho):
    return sum(rho[i][j]*singlet()[j][i] for i in range(4) for j in range(4))


def symmetric_separable():
    """Integral |u,u,u><u,u,u| du = symmetric projector / 4."""
    weights = [i.bit_count() for i in range(8)]
    return [[Q(1, 4*comb(3, weights[i])) if weights[i] == weights[j]
             else Q(0) for j in range(8)] for i in range(8)]


def label_sequences(n, balanced):
    if n <= 0 or (balanced and n % 2):
        raise ValueError("positive even n required for balanced labels")
    return [x for x in itertools.product("BC", repeat=n)
            if not balanced or x.count("B") == n//2]


def bell_distribution(n, balanced):
    # Tracing C leaves singlet for B and I4/4 for C; Bell order S,T1,T2,T3.
    labels = label_sequences(n, balanced)
    probabilities = {}
    for event in itertools.product(range(4), repeat=n):
        p = Q(0)
        for sequence in labels:
            term = Q(1, len(labels))
            for label, outcome in zip(sequence, event):
                term *= Q(outcome == 0) if label == "B" else Q(1, 4)
            p += term
        probabilities["".join(map(str, event))] = p
    return probabilities


def multicopy(n):
    fixed = bell_distribution(n, True)
    iid = bell_distribution(n, False)
    alice_error = Q(0)
    for labels in label_sequences(n, True):
        a = [[Q(1)]]
        for label in labels:
            a = tensor(a, trace_out(branch(label), [0], 3))
        alice_error = max(alice_error, error(a, eye(2**n)))
    return {
        "n": n, "balanced_labels": len(label_sequences(n, True)),
        "balanced_bell_distribution": fixed, "iid_bell_distribution": iid,
        "total_variation": sum(abs(fixed[k]-iid[k]) for k in fixed)/2,
        "balanced_all_singlet": fixed["0"*n],
        "iid_all_singlet": iid["0"*n], "alice_max_error": alice_error,
        "balanced_retained_count": n//2,
        "iid_retained_count_variance": Q(n, 4),
    }


def metrics():
    b, c = branch("B"), branch("C")
    rho = mix(b, c, Q(1, 2))
    ab, ac = (trace_out(rho, keep, 3) for keep in ([0, 1], [0, 2]))
    target = werner(Q(5, 8))
    # Classical flag instrument: keep only B, including its prior weight.
    kept = [[entry/2 for entry in row] for row in trace_out(b, [0, 1], 3)]
    retention = sum(kept[i][i] for i in range(4))
    conditional = [[entry/retention for entry in row] for row in kept]
    source = Path(__file__).resolve().parents[1]/"results/bdsw-hashing-20261214/metrics.json"
    raw = source.read_bytes()
    prior = json.loads(raw)["werner_5_8"]
    rate = prior["DM"]["rate"]
    rows = [
        ("AB_W5_8_max_error", Q(0), error(ab, target)),
        ("AC_W5_8_max_error", Q(0), error(ac, target)),
        ("alice_label_max_error", Q(0),
         error(trace_out(b, [0], 3), trace_out(c, [0], 3))),
        ("bob_retention", Q(1, 2), retention),
        ("bob_retained_fidelity", Q(1), fidelity(conditional)),
        ("labels_lost_fidelity", Q(5, 8), fidelity(ab)),
    ]
    mixing = []
    for f in (Q(0), Q(1, 8), Q(1, 4), Q(1, 2), Q(5, 8)):
        extended = mix(rho, symmetric_separable(), 8*f/5)
        mixing.append({"f": f, "mix_weight": 8*f/5,
                       "AB_error": error(trace_out(extended, [0, 1], 3), werner(f)),
                       "AC_error": error(trace_out(extended, [0, 2], 3), werner(f))})
    return {
        "source": "https://arxiv.org/pdf/quant-ph/9604024v2#page=41",
        "method": "exact rational density matrices; exhaustive Bell joint distributions",
        "paper_reproduced": False, "tolerance": 0, "comparison": [
            {"metric": name, "paper": p, "actual": a, "delta": a-p}
            for name, p, a in rows],
        "rho_ABC": rho, "rho_AB": ab, "rho_AC": ac,
        "multicopy": [multicopy(n) for n in (2, 4)],
        "local_mixing": mixing,
        "D1": {"value": 0, "basis": "symmetric extension and no-cloning theorem, not numerical inference",
               "direction": "Alice to Bob, unlabelled iid Werner input"},
        "D2_reused": {"rate": rate, "paper_lower_bound": 0.00457,
                      "margin": rate-0.00457, "rounds": prior["DM"]["rounds"],
                      "source": str(source.relative_to(Path(__file__).resolve().parents[1])),
                      "sha256": hashlib.sha256(raw).hexdigest(), "recomputed": False},
    }


def encode(value):
    if isinstance(value, Q):
        return str(value)
    raise TypeError(type(value).__name__)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = metrics()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, default=encode, ensure_ascii=False, indent=2)+"\n",
                           encoding="utf-8")
    with args.output.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["metric", "paper", "actual", "delta"],
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["comparison"])
    print(json.dumps({"comparison": result["comparison"],
                      "multicopy_TV": [x["total_variation"] for x in result["multicopy"]],
                      "D2": result["D2_reused"]}, default=encode, ensure_ascii=False))


if __name__ == "__main__":
    main()
