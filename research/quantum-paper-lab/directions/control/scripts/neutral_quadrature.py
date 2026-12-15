"""Independent uniform-phase product quadrature; Python 3.11 standard library."""
import argparse
import csv
import itertools
import json
import math
from pathlib import Path
import neutral_motion_grid as grid


def multisets(k, m):
    """Yield occupied node counts and integer ordered-tuple multiplicity."""
    if k < 1 or not 0 <= m <= 5:
        raise ValueError("invalid grid or active count")
    for nodes in itertools.combinations_with_replacement(range(k), m):
        counts = tuple((i, nodes.count(i)) for i in sorted(set(nodes)))
        yield counts, math.factorial(m) // math.prod(
            math.factorial(r) for _, r in counts)


def stages(k, dt):
    if not math.isfinite(dt) or dt <= 0 or k < 1:
        raise ValueError("invalid step or grid")
    steps = math.ceil(grid.T / dt)
    h = grid.T / steps
    width, norm = grid._norm_width()
    data = []
    for j in range(2 * steps + 1):
        t = j * h / 2
        data.append((math.exp(-((t-grid.T/2)/width)**2)/norm,
                     tuple(3 + math.sin(t/6 + 2*math.pi*i/k)
                           for i in range(k))))
    return h, data


def integrate(a, counts, prepared):
    """One bright amplitude per occupied phase, with integrated loss/output."""
    h, data = prepared
    roots = tuple((i, math.sqrt(r)) for i, r in counts)
    d = len(roots)
    # State = cavity, occupied bright groups, cumulative loss, output.
    y = [0.] * (d + 3)
    def rhs(v, stage):
        f, gs = stage
        c = v[0]
        bs = v[1:d+1]
        couplings = [r*gs[i] for i, r in roots]
        return ([-c/2-sum(g*b for g, b in zip(couplings, bs))-f]
                + [g*c-a*b for g, b in zip(couplings, bs)]
                + [2*a*sum(b*b for b in bs), (f+c)**2])
    for j in range(0, len(data)-2, 2):
        p = rhs(y, data[j])
        q = rhs([v+h*z/2 for v, z in zip(y, p)], data[j+1])
        r = rhs([v+h*z/2 for v, z in zip(y, q)], data[j+1])
        s = rhs([v+h*z for v, z in zip(y, r)], data[j+2])
        y = [v+h*(p0+2*q0+2*r0+s0)/6
             for v, p0, q0, r0, s0 in zip(y, p, q, r, s)]
    return y[-2], y[-2]+y[-1]+sum(v*v for v in y[:-2])-1


def mix(means, n):
    return math.fsum(math.comb(n, m)*means[m] for m in range(1, n+1))/2**n


def quadrature(a, k, prepared):
    means = {0: 0.}
    records = []
    balance = 0.
    for m in range(1, 6):
        terms = []
        weight_sum = 0
        for counts, weight in multisets(k, m):
            loss, residual = integrate(a, counts, prepared)
            terms.append(weight*loss)
            weight_sum += weight
            balance = max(balance, abs(residual))
            records.append(dict(m=m, counts=counts, multiplicity=weight,
                                loss=loss, balance=residual))
        if weight_sum != k**m:
            raise ArithmeticError("multinomial weights do not normalize")
        means[m] = math.fsum(terms)/k**m
    return dict(active_mean=means, values={n: mix(means, n) for n in grid.N_RANGE},
                max_balance=balance, integrations=len(records), records=records)


def evaluate():
    refs, tol = grid.load_references()
    baseline = grid.cited_motion_mean()
    result = dict(assumption="independent uniform phases on [0,2*pi)",
                  T=grid.T, time_steps=[.1, .05], phase_nodes=[2, 4, 6],
                  selection=dict(K=6, dt=.05), tolerance=tol,
                  numerical_target=1e-6, reference=refs["moving"],
                  archived_32_mean=baseline, models={})
    prepared = {(k, dt): stages(k, dt) for k in (2, 4, 6) for dt in (.1, .05)}
    for name, a in grid.A_MODELS:
        entries = {}
        for k in (2, 4, 6):
            coarse = quadrature(a, k, prepared[k, .1])
            fine = quadrature(a, k, prepared[k, .05])
            entries[k] = dict(coarse=coarse, fine=fine,
                max_active_step_change=max(abs(fine["active_mean"][m]
                    - coarse["active_mean"][m]) for m in range(1, 6)),
                step_change={n: fine["values"][n]-coarse["values"][n]
                             for n in grid.N_RANGE})
        value = entries[6]["fine"]["values"]
        phase_delta = {n: value[n]-entries[4]["fine"]["values"][n]
                       for n in grid.N_RANGE}
        result["models"][name] = dict(a=a, grids=entries, value=value,
            difference={n: value[n]-refs["moving"][n] for n in grid.N_RANGE},
            difference_from_32={n: value[n]-baseline[name][n] for n in grid.N_RANGE},
            passed={n: abs(value[n]-refs["moving"][n]) <= tol for n in grid.N_RANGE},
            phase_4_to_6=phase_delta,
            phase_empirical_target_met=all(abs(v) <= 1e-6 for v in phase_delta.values()),
            continuous_limit_proved=False,
            time_target_met=all(e["max_active_step_change"] <= 1e-6
                                and e["fine"]["max_balance"] <= 1e-6
                                and e["coarse"]["max_balance"] <= 1e-6
                                for e in entries.values()))
    return result


def run(output):
    result = evaluate()
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, sort_keys=True, indent=2,
                                 allow_nan=False)+"\n", encoding="utf-8")
    with (output.parent/"comparison.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["model", "K", "dt", "N", "paper", "value", "difference",
                    "tolerance", "passed", "archived_32_mean", "difference_from_32"])
        for name, model in result["models"].items():
            for k, entry in model["grids"].items():
                for dt, key in ((.1, "coarse"), (.05, "fine")):
                    for n, value in entry[key]["values"].items():
                        paper, old = result["reference"][n], result["archived_32_mean"][name][n]
                        w.writerow([name, k, dt, n, paper, value, value-paper,
                                    result["tolerance"], abs(value-paper) <= result["tolerance"],
                                    old, value-old])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
