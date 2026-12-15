"""Exact Fig. 11 output/eq30 1+3 minimum, including mixtures.

For a normalized single-excitation vector, let u be its singleton mass.
In the real Hadamard basis, the three within-triple column products are
orthogonal, each of norm 1/2. Their interference vector has norm <=
(1-u)/sqrt(3). The three cross-block products are likewise orthogonal,
giving norm <= t=sqrt(u(1-u)). The two groups are NOT mutually
orthogonal: combine them with the triangle inequality. Taking the larger
root for 1-u gives H(t)=t+(1+sqrt(1-4t*t))/(2sqrt(3)), capped at sqrt(3)/2
for t>=sqrt(3)/4. This envelope is concave and nondecreasing.

A block product obeys q_j*t_j<=sqrt(p_j*r_j), even with higher excitations.
Conditional mixture weights are lambda_j*q_j/q; q_j=0 contributes nothing.
Triangle, Jensen and Cauchy give ||F-uniform||<=H(sqrt(3R/8)).
Thus Delta>=3/4-H^2. A singleton small root and equal triple amplitudes
aligned with any target row attain equality at the four requested R.

Reuses w_output's network and archived paper readings/search record:
W_OUTPUT_COMPARISON.md, W_SEPARABLE_COMPARISON.md, W_MIXTURE_COMPARISON.md,
results/kimble-crosscheck-20261214/README.md (no author code found).
No training or selection; all cuts, arms and target rows are checked.
This is not a Fig. 12 bound or a directed-rounding proof.
Run: python3 -B scripts/w_singleton.py --output /tmp/replay/metrics.json
"""
import argparse
import cmath
import csv
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import random

_SPEC = importlib.util.spec_from_file_location(
    "w_output", Path(__file__).with_name("w_output.py"))
wo = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(wo)

Q, TOL, GUARD = .1, .02, 1e-10
RS = (.1, .2, .3, .4)
SEED = 20261215
PREVIOUS = wo.CONTROL / "results/w-separable-20261215/comparison.csv"


def envelope(t):
    if not 0 <= t <= .5 + 1e-14:
        raise ValueError("t must be in [0,1/2]")
    if t >= math.sqrt(3) / 4:
        return math.sqrt(3) / 2
    return t + (1 + math.sqrt(max(0., 1 - 4*t*t))) / (2*math.sqrt(3))


def minimum(R):
    if R < 0:
        raise ValueError("R must be nonnegative")
    return max(0., .75 - envelope(min(.5, math.sqrt(3*R/8)))**2)


def populations(R):
    r = (.75 * Q*Q * R /
         (1-Q + math.sqrt((1-Q)**2 - 1.5*Q*Q*R)))
    return 1-Q-r, Q, r


def block_ket(singleton, x, triple):
    """Product (|0>+x|1>) times (|000>+sum triple_i|i>)."""
    others = [i for i in range(4) if i != singleton]
    psi = [0j]*16
    psi[0], psi[1 << singleton] = 1., x
    for i, z in zip(others, triple):
        psi[1 << i] = z
        psi[(1 << i) | (1 << singleton)] = x*z
    norm = math.sqrt(sum(abs(z)**2 for z in psi))
    return [z/norm for z in psi]


def attaining_ket(R, singleton, target, matrix):
    p, q, _ = populations(R)
    u = wo.root(R)
    a = [math.copysign(math.sqrt(u if i == singleton else (1-u)/3),
                       matrix[target][i]) for i in range(4)]
    scale = math.sqrt(q/p)
    return block_ket(singleton, scale*a[singleton],
                     [scale*a[i] for i in range(4) if i != singleton])


def observe(components, matrix):
    """Incoherent mixture, directly from all 16 computational amplitudes."""
    if abs(sum(weight for weight, _ in components)-1) > 1e-12:
        raise ValueError("mixture weights must sum to one")
    p = q = r = 0.
    raw = [0.]*4
    for weight, psi in components:
        if weight < 0 or len(psi) != 16:
            raise ValueError("invalid mixture component")
        if abs(sum(abs(z)**2 for z in psi)-1) > 1e-12:
            raise ValueError("unnormalized ket")
        for bits, z in enumerate(psi):
            mass = weight*abs(z)**2
            if bits == 0:
                p += mass
            elif bits.bit_count() == 1:
                q += mass
            else:
                r += mass
        for i, row in enumerate(matrix):
            raw[i] += weight*abs(sum(row[j]*psi[1 << j]
                                    for j in range(4)))**2
    if q == 0:
        raise ValueError("zero single-excitation weight")
    f = [v/q for v in raw]
    return dict(p=p, q=q, r=r, R=8*p*r/(3*q*q), F=f,
                delta=sum(v*(1-v) for v in f))


def check_network(matrix):
    if (wo.orthogonality_error(matrix) > 1e-12 or
            max(abs(abs(v)-.5) for row in matrix for v in row) > 1e-12):
        raise ValueError("requires the real Fig. 11 Hadamard network")


def random_checks(per_point=128):
    """Targeted complex mixtures, different cuts, plus an explicit q_j=0 vacuum.

    Each active component has r_j/q_j=r_target/Q. Mixing then diluting
    with vacuum fixes q=Q and hence the target R, without sample rejection.
    A second ensemble uses arbitrary complex 1+3 block states, including
    triple double/triple excitations, at unrestricted R.
    """
    rng = random.Random(SEED)
    vacuum = [1.] + [0.]*15
    worst = error = 0.
    count = 0
    for R in RS:
        _, _, target_r = populations(R)
        k = target_r/Q
        for sample in range(per_point):
            active = []
            for cut in range(4):
                x = rng.uniform(.15, .35)
                y = k*x/(x-k)
                z = [complex(rng.gauss(0, 1), rng.gauss(0, 1))
                     for _ in range(3)]
                norm = math.sqrt(sum(abs(v)**2 for v in z))
                psi = block_ket(cut, cmath.rect(math.sqrt(x), rng.uniform(-math.pi, math.pi)),
                                [v*math.sqrt(y)/norm for v in z])
                active.append((rng.random()+.1, psi))
            total = sum(a for a, _ in active)
            active = [(a/total, psi) for a, psi in active]
            matrix = wo.output_matrix(11, sample % 4)
            initial = observe(active, matrix)
            dilution = Q/initial["q"]
            if not 0 < dilution < 1:
                raise AssertionError("invalid vacuum dilution")
            mixture = [(a*dilution, psi) for a, psi in active]
            mixture.append((1-dilution, vacuum))
            obs = observe(mixture, matrix)
            error = max(error, abs(obs["q"]-Q), abs(obs["R"]-R))
            worst = max(worst, minimum(obs["R"])-obs["delta"])
            count += 1
    for sample in range(per_point):
        components = []
        for cut in range(4):
            # Independent singleton and unrestricted three-qubit block.
            left = [complex(rng.gauss(0, 1), rng.gauss(0, 1)) for _ in range(2)]
            right = [complex(rng.gauss(0, 1), rng.gauss(0, 1)) for _ in range(8)]
            others = [i for i in range(4) if i != cut]
            psi = [0j]*16
            for bits in range(16):
                index = sum(((bits >> i) & 1) << j for j, i in enumerate(others))
                psi[bits] = left[(bits >> cut) & 1]*right[index]
            norm = math.sqrt(sum(abs(z)**2 for z in psi))
            components.append((.2, [z/norm for z in psi]))
        components.append((.2, vacuum))
        obs = observe(components, wo.output_matrix(11, sample % 4))
        worst = max(worst, minimum(obs["R"])-obs["delta"])
    if error > GUARD or worst > GUARD:
        raise AssertionError("random mixture check failed")
    return dict(seed=SEED, targeted_samples=count, unrestricted_samples=per_point,
                max_constraint_error=error, max_bound_violation=worst,
                includes_zero_q_component=True, all_partitions=True)


def run(output):
    with PREVIOUS.open() as f:
        archived = [r for r in csv.DictReader(f)
                    if r["figure"] == "11" and r["cut"] == "1+3"]
    if len(archived) != 4 or {float(r["R"]) for r in archived} != set(RS):
        raise ValueError("expected four archived Fig. 11 1+3 points")
    records = []
    max_gap = max_error = 0.
    for old in archived:
        R, paper = float(old["R"]), float(old["paper"])
        exact = minimum(R)
        for arm in range(4):
            matrix = wo.output_matrix(11, arm)
            check_network(matrix)
            for cut in range(4):
                for target in range(4):
                    obs = observe([(1., attaining_ket(R, cut, target, matrix))], matrix)
                    max_gap = max(max_gap, abs(obs["delta"]-exact))
                    max_error = max(max_error, abs(obs["q"]-Q), abs(obs["R"]-R),
                                    abs(sum(obs["F"])-1))
        pure, mixed, upper = (float(old[k]) for k in
                              ("new_pure_lower", "new_mixed_lower", "new_upper"))
        records.append(dict(
            figure=11, cut="1+3", R=R, paper=paper,
            old_pure_lower=pure, old_mixed_lower=mixed, old_upper=upper,
            global_minimum=exact, guarded_lower=max(0., exact-GUARD),
            difference=exact-paper, gain_over_pure_lower=exact-pure,
            gain_over_mixed_lower=exact-mixed, difference_from_old_upper=exact-upper,
            excluded=exact-paper > TOL+GUARD))
    if max(max_gap, max_error) > GUARD:
        raise AssertionError("attaining state failed")
    metrics = dict(
        scope="arXiv:0903.0851v1 Fig.11 only; output loss 0.60, eq30, 1+3 mixtures",
        q=Q, tolerance=TOL, guard=GUARD, rows=4,
        construction_cases=4*4*4*4, max_construction_gap=max_gap,
        max_constraint_error=max_error, excluded=sum(r["excluded"] for r in records),
        previous=str(PREVIOUS.relative_to(wo.CONTROL)),
        previous_sha256=hashlib.sha256(PREVIOUS.read_bytes()).hexdigest(),
        random_checks=random_checks(),
        limitations=["No Fig.12 claim", "No directed rounding",
                     "Original loss position unspecified; whole paper remains partial"],
        results=records)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+"\n")
    with output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    print(json.dumps(run(parser.parse_args().output), indent=2, allow_nan=False))
