#!/usr/bin/env python3
"""Recompute the 18 Shor archive circuits from Zen et al. on both logical axes.

Stdlib-only port of scripts/zen_table1.py scoring, runnable without Stim.  Targets
and Table I resources come from references/zen-table1.json; circuits come from
references/zen-shor.json.  Usage: python3 scripts/zen_shor.py --output DIR/metrics.json
writes comparison.csv (LF) into DIR."""
import argparse
import csv
import hashlib
from itertools import product
import json
from pathlib import Path

REFERENCE = Path(__file__).resolve().parents[1] / "references/zen-shor.json"
TABLE1 = Path(__file__).resolve().parents[1] / "references/zen-table1.json"
SHOR, N = "Shor", 9


class Pauli:
    """i**ph X^x Z^z (int bitmasks)."""

    __slots__ = ("n", "x", "z", "ph")

    def __init__(self, n, x=0, z=0, ph=0):
        self.n, self.x, self.z, self.ph = n, x, z, ph & 3

    def copy(self):
        return Pauli(self.n, self.x, self.z, self.ph)

    def set_axis(self, q, axis):
        if axis == 1:
            self.x |= 1 << q
        elif axis == 3:
            self.z |= 1 << q
        elif axis == 2:
            self.x |= 1 << q
            self.z |= 1 << q
            self.ph = (self.ph + 1) & 3

    def get_axis(self, q):
        xb = (self.x >> q) & 1
        zb = (self.z >> q) & 1
        return 2 if xb and zb else 1 if xb else 3 if zb else 0

    @classmethod
    def from_word(cls, n, word):
        text = word.strip()
        ph = 2 if text.startswith("-") else 0
        text = text.lstrip("+-")
        assert len(text) == n, f"word length mismatch: {word!r}"
        p = cls(n, ph=ph)
        for q, ch in enumerate(text):
            ax = {"I": 0, "X": 1, "Y": 2, "Z": 3}[ch]
            if ax:
                p.set_axis(q, ax)
        return p

    def restrict(self, nn):
        mask = (1 << nn) - 1
        return Pauli(nn, self.x & mask, self.z & mask, self.ph)

    def extended(self, nn):
        return Pauli(nn, self.x, self.z, self.ph)

    def mul(self, other):
        ph = (self.ph + other.ph + 2 * (((self.z & other.x).bit_count()) & 1)) & 3
        return Pauli(self.n, self.x ^ other.x, self.z ^ other.z, ph)

    def commutes(self, other):
        return ((((self.x & other.z) ^ (self.z & other.x)).bit_count()) & 1) == 0

    def conjugate_gate(self, name, targets):
        if name == "H":
            q = targets[0]
            xb, zb = (self.x >> q) & 1, (self.z >> q) & 1
            if xb and zb:
                self.ph = (self.ph + 2) & 3
            self.x = (self.x & ~(1 << q)) | (zb << q)
            self.z = (self.z & ~(1 << q)) | (xb << q)
        elif name == "S":
            q = targets[0]
            if (self.x >> q) & 1:
                self.z ^= 1 << q
                self.ph = (self.ph + 1) & 3
        elif name == "CX":
            c, t = targets
            if (self.x >> c) & 1:
                self.x ^= 1 << t
            if (self.z >> t) & 1:
                self.z ^= 1 << c
        elif name == "CZ":
            a, b = targets
            if (self.x >> a) & 1:
                self.z ^= 1 << b
            if (self.x >> b) & 1:
                self.z ^= 1 << a
        else:
            raise ValueError(f"unsupported gate {name}")

    def after(self, ops):
        out = self.copy()
        for name, ts in ops:
            out.conjugate_gate(name, ts)
        return out


class State:
    """Stabilizer state: +1 generators with exact phases."""

    __slots__ = ("gens",)

    def __init__(self, gens):
        self.gens = gens

    @classmethod
    def zero(cls, n):
        return cls([Pauli(n, z=1 << q) for q in range(n)])

    def copy(self):
        return State([g.copy() for g in self.gens])

    def apply(self, name, targets):
        for g in self.gens:
            g.conjugate_gate(name, targets)

    def apply_pauli(self, p):
        for g in self.gens:
            if not g.commutes(p):
                g.ph = (g.ph + 2) & 3


def solve_linear(vectors, target):
    """GF(2) coeff mask of target in row span, or None."""
    basis = []
    for i, vec in enumerate(vectors):
        mask = 1 << i
        for bvec, bmask in basis:
            if (vec >> (bvec.bit_length() - 1)) & 1:
                vec ^= bvec
                mask ^= bmask
        if vec:
            basis.append((vec, mask))
            basis.sort(key=lambda e: e[0].bit_length(), reverse=True)
    mask = 0
    for bvec, bmask in basis:
        if (target >> (bvec.bit_length() - 1)) & 1:
            target ^= bvec
            mask ^= bmask
    return None if target else mask


def expectation(state, obs):
    """Expectation of obs on a +1 stabilizer state: 0, 1 or -1."""
    for g in state.gens:
        if not g.commutes(obs):
            return 0
    mask = solve_linear([g.x | (g.z << obs.n) for g in state.gens], obs.x | (obs.z << obs.n))
    if mask is None:
        return 0
    prod = Pauli(obs.n)
    for i, g in enumerate(state.gens):
        if (mask >> i) & 1:
            prod = prod.mul(g)
    diff = (prod.ph - obs.ph) & 3
    return 1 if diff == 0 else -1 if diff == 2 else 0


def parse_circuit(text):
    ops = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split()
        name = parts[0]
        step = 1 if name in ("H", "S") else 2 if name in ("CX", "CZ") else 0
        if not step:
            raise ValueError(f"unsupported gate {name}")
        targets = [int(t) for t in parts[1:]]
        ops.extend((name, tuple(targets[i:i + step])) for i in range(0, len(targets), step))
    return ops


def signature(error, checks):
    return tuple(not error.commutes(c) for c in checks)


def possible_faults(size, sites):
    for axes in product(range(4), repeat=len(sites)):
        if any(axes):
            e = Pauli(size)
            for q, axis in zip(sites, axes):
                if axis:
                    e.set_axis(q, axis)
            yield e


def light_signatures(checks, n):
    light = {signature(Pauli(n), checks)}
    for q in range(n):
        light.update(signature(e, checks) for e in possible_faults(n, [q]))
    return light


def target_control(n, checks, logical_axis):
    for i in range(len(checks)):
        for j in range(i):
            if not checks[i].commutes(checks[j]):
                raise ValueError(f"target generators {j},{i} anticommute")
    mask = (1 << n) - 1
    opposite = Pauli(n, x=mask if logical_axis == "Z" else 0, z=mask if logical_axis == "X" else 0)
    flipped = State([c.copy() for c in checks])
    flipped.apply_pauli(opposite)
    signs = [expectation(flipped, c) for c in checks]
    if signs != [1] * (len(checks) - 1) + [-1]:
        raise ValueError(f"logical flip control failed: {signs}")


def evaluate_axis(ops, code_words, logical_axis, n, css=True):
    size = max(max(ts) for _, ts in ops) + 1
    checks = [Pauli.from_word(n, w) for w in code_words]
    checks.append(Pauli.from_word(n, logical_axis * n))
    checks_full = [c.extended(size) for c in checks]
    target_control(n, checks, logical_axis)

    state = State.zero(size)
    for name, ts in ops:
        state.apply(name, ts)
    signs = [expectation(state, c) for c in checks_full]
    flags = sorted({q for _, ts in ops for q in ts if q >= n})
    flag_signs = [expectation(state, Pauli(size, z=1 << q)) for q in flags]

    selected = [j for j, word in enumerate([*code_words, logical_axis * n])
                if not css or set(word) <= {"I", logical_axis}]
    scored = [checks[j] for j in selected]
    light = light_signatures(checks, n)
    projected_light = light_signatures(scored, n)

    count = dict(faults=0, flagged=0, harmful_ignoring_flags=0, silent_harmful=0,
                 full_pauli_silent_harmful=0)
    prefix_state = State.zero(size)
    for i, (name, ts) in enumerate(ops):
        sites = list(ts)
        suffix = ops[i + 1:]
        prefix_state.apply(name, ts)
        for error in possible_faults(size, sites):
            final = error.after(suffix)
            final_data = final.restrict(n)
            symptoms = signature(final_data, checks)
            alarm = any(final.get_axis(q) in (1, 2) for q in flags)
            harmful = tuple(symptoms[j] for j in selected) not in projected_light
            full_harmful = symptoms not in light

            trial = prefix_state.copy()
            trial.apply_pauli(error)
            for sname, sts in suffix:
                trial.apply(sname, sts)
            observed = [expectation(trial, c) for c in checks_full]
            readout = [expectation(trial, Pauli(size, z=1 << q)) for q in flags]
            expected_readout = [s * (-1 if final.get_axis(q) in (1, 2) else 1)
                                for q, s in zip(flags, flag_signs)]
            if observed != [s * (-1 if b else 1) for s, b in zip(signs, symptoms)]:
                raise ValueError(f"data propagation mismatch at gate {i+1}: {error}")
            if readout != expected_readout:
                raise ValueError(f"flag propagation mismatch at gate {i+1}: {error}")

            count["faults"] += 1
            count["flagged"] += alarm
            count["harmful_ignoring_flags"] += harmful
            count["silent_harmful"] += harmful and not alarm
            count["full_pauli_silent_harmful"] += full_harmful and not alarm

    result = dict(logical_axis=logical_axis, target_expectations=signs, flags=flags,
                  flag_z_expectations=flag_signs, **count)
    result["accepted"] = (signs.count(1) == len(signs)
                          and all(map(abs, flag_signs))
                          and count["silent_harmful"] == 0)
    return result


def classify(path):
    if "/fully-connected/" in path:
        label = path.split("/")[-2]
        if label not in ("plus-logical", "zero-logical"):
            raise ValueError("Unexpected label")
        return ("fully-connected", label)
    return ("combined", None)


def process_file(item, table1):
    payload = item["stim"].encode()
    if hashlib.sha1(b"blob %d\0" % len(payload) + payload).hexdigest() != item["git_blob"]:
        raise ValueError("Upstream blob mismatch")
    ops = parse_circuit(item["stim"])
    code_words = table1["code_generators"][SHOR]
    group, label = classify(item["path"])
    size = max(max(ts) for _, ts in ops) + 1
    two_qubit = sum(1 for name, _ in ops if name in ("CX", "CZ"))
    flags = sorted({q for _, ts in ops for q in ts if q >= N})
    resources = [two_qubit, len(flags)]

    eval_z = evaluate_axis(ops, code_words, "Z", N, css=True)
    eval_x = evaluate_axis(ops, code_words, "X", N, css=True)

    state = State.zero(size)
    for name, ts in ops:
        state.apply(name, ts)
    mask = (1 << N) - 1
    z_l = expectation(state, Pauli(size, z=mask))
    x_l = expectation(state, Pauli(size, x=mask))

    if label == "plus-logical":
        supported = "Z" if eval_z["accepted"] else "X" if eval_x["accepted"] else None
    elif label == "zero-logical":
        supported = "X" if eval_x["accepted"] else "Z" if eval_z["accepted"] else None
    else:
        supported = None

    resources_by_state = {r["state"]: r["paper"][1] for r in table1["table_i"] if r["code"] == SHOR}
    paper = resources_by_state.get({"zero-logical": "0", "plus-logical": "+"}.get(label))
    return dict(path=item["path"], group=group, label=label,
                stem=item["path"].rsplit("/", 1)[-1].removesuffix(".stim"),
                two_qubit_gates=two_qubit, flag_qubits=flags, resources=resources,
                paper=paper,
                resource_delta=None if paper is None else [a - b for a, b in zip(resources, paper)],
                z_logical_expectation=z_l, x_logical_expectation=x_l,
                file_name_supports_axis=supported,
                eval_z=eval_z, eval_x=eval_x)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = REFERENCE.read_bytes()
    inputs = json.loads(raw)
    table1 = json.loads(TABLE1.read_bytes())
    files = [process_file(item, table1) for item in inputs["files"]]

    zero = [r for r in files if r["label"] == "zero-logical"]
    plus = [r for r in files if r["label"] == "plus-logical"]
    labeled = zero + plus
    if (len(zero), len(plus), len(files), len({r["path"] for r in files})) != (4, 4, 18, 18):
        raise ValueError("Incomplete Shor archive")
    if labeled and all(r["file_name_supports_axis"] == "X" for r in zero) \
            and all(r["file_name_supports_axis"] == "Z" for r in plus):
        author_axis = "section_iv"
    elif labeled and all(r["file_name_supports_axis"] == "Z" for r in zero) \
            and all(r["file_name_supports_axis"] == "X" for r in plus):
        author_axis = "table_iii"
    else:
        author_axis = "mixed"

    totals = dict(files=len(files), fully_connected=len(labeled), combined=len(files) - len(labeled),
                  labeled_consistent=sum(1 for r in labeled if r["file_name_supports_axis"] == ("Z" if r in plus else "X")),
                  accepted_z_axis=sum(1 for r in files if r["eval_z"]["accepted"]),
                  accepted_x_axis=sum(1 for r in files if r["eval_x"]["accepted"]),
                  author_axis=author_axis)

    metrics = dict(reference_sha256=hashlib.sha256(raw).hexdigest(),
                   table1_reference_sha256=hashlib.sha256(TABLE1.read_bytes()).hexdigest(),
                   code=SHOR, n_data=N, files=files, totals=totals)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, indent=2) + "\n")
    with (args.output.parent / "comparison.csv").open("w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["path", "group", "label", "two_qubit_gates", "flags",
                    "z9_expectation", "x9_expectation", "target_expectations_ok_z",
                    "target_expectations_ok_x", "accepted_z", "accepted_x",
                    "faults_z", "flagged_z", "silent_harmful_z", "full_pauli_silent_z",
                    "faults_x", "flagged_x", "silent_harmful_x", "full_pauli_silent_x",
                    "paper", "resource_delta", "file_name_supports_axis"])
        for r in files:
            zok = r["eval_z"]["target_expectations"].count(1) == len(r["eval_z"]["target_expectations"])
            xok = r["eval_x"]["target_expectations"].count(1) == len(r["eval_x"]["target_expectations"])
            w.writerow([r["path"], r["group"], r["label"], r["two_qubit_gates"],
                        ";".join(map(str, r["flag_qubits"])), r["z_logical_expectation"],
                        r["x_logical_expectation"], zok, xok,
                        r["eval_z"]["accepted"], r["eval_x"]["accepted"],
                        r["eval_z"]["faults"], r["eval_z"]["flagged"], r["eval_z"]["silent_harmful"],
                        r["eval_z"]["full_pauli_silent_harmful"],
                        r["eval_x"]["faults"], r["eval_x"]["flagged"], r["eval_x"]["silent_harmful"],
                        r["eval_x"]["full_pauli_silent_harmful"],
                        "-" if r["paper"] is None else f"{r['paper'][0]},{r['paper'][1]}",
                        "-" if r["resource_delta"] is None else f"{r['resource_delta'][0]},{r['resource_delta'][1]}",
                        "-" if r["file_name_supports_axis"] is None else r["file_name_supports_axis"]])
    print(f"wrote {args.output} (author_axis={author_axis})")


if __name__ == "__main__":
    main()
