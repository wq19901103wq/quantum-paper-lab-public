"""Fern et al. quant-ph/0409084v2, V.B equal axes and VI.A."""
import argparse
import csv
import json
import sys
from decimal import Decimal as D, localcontext
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fern_precision as ref
import fern_shor_channel as pauli


def joint(n, u, y):
    """Parity times majority, with parity-bit mean u and joint mean y."""
    if n == 3:
        return y*(3*u*u-y*y)/2
    return y*(15*u**4-10*u*u*y*y+3*y**4)/8


def step(a, x, y, z):
    m = ref.majority(a, z)
    return ref.majority(5, x**a), joint(5, m, joint(a, x, y)), m**5


def limit(t, roots):
    def end(r):
        return t if abs(t) == r else D(0) if abs(t) < r else D(1).copy_sign(t)
    x, z = map(end, roots)
    return x, x*z, z


def sample(a, roots, t, y):
    state = (t, y, t)
    p = pauli.from_bloch(state)
    check = pauli.bloch(pauli.recursion(tuple(map(float, p)), a, 5))
    prob = {0: p[0]}
    for level in range(1, 121):
        state = step(a, *state)
        if level == 1:
            first = state
            err = max(abs(float(u)-v) for u, v in zip(first, check))
        if level in (1, 2, 5):
            prob[level] = (1+sum(state))/4
    target = limit(t, roots)
    residual = max(abs(u-v) for u, v in zip(state, target))
    if err > 2e-12 or residual > ref.TOL:
        raise ArithmeticError((a, t, y, err, residual))
    return dict(t=t, y=y, identity=prob, first=first, enumeration_error=err,
                target=target, last=state, residual=residual)


def grid(a, roots):
    radii = list(map(D, "0 .5 .8 .86 .9 .92 .95 .99 1".split()))
    radii.extend(r+i*D("1e-6") for r in roots for i in (-1, 0, 1))
    return [sample(a, roots, t, y) for r in radii for t in ((r, -r) if r else (r,))
            for y in (2*r-1, r, D(1), r*r)]


def calculate():
    with localcontext() as ctx:
        ctx.prec = 70
        roots = {5*a: (ref.axis(lambda t: ref.majority(5, t**a)),
                       ref.axis(lambda t: ref.majority(a, t)**5)) for a in (5, 3)}
        nine = (ref.axis(lambda t: ref.majority(3, t)**3),
                ref.axis(lambda t: ref.majority(3, t**3)))
        x = ref.axis(lambda t: ref.g(t, 0))
        k, c = ref.derived(x)
        if max(abs(x-((D(57).sqrt()-3)/6).sqrt()), abs(k-7*(1-x*x))) > D("1e-50"):
            raise ArithmeticError("CSS axis")

        def reaches(t):
            u, v = ref.disk(t)
            return max(abs(u), abs(1-v)) <= ref.TOL

        b = ref.bisect(reaches, ".9")
        b3 = ref.bisect(lambda t: ref.disk(t, 3)[1] >= x, ".9")
        values = (*roots[25], *roots[15], x, k, c, b, ref.angle(b))
        rows = []
        for (name, p), v in zip(ref.PRINT.items(), values):
            tol = D("5e-6" if name == "C" else "5e-7")
            rows.append(dict(metric=name, paper=p, value=v, delta=v-p,
                             tolerance=tol, passed=abs(v-p) <= tol))
        return dict(comparison=rows, nine_printed_xz=nine, b3=b3,
                    threshold_gap=max(roots[25])-max(roots[15]),
                    samples={n: grid(n//5, r) for n, r in roots.items()})


def run(output):
    data = calculate()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(data, default=str, indent=2)+"\n", encoding="utf-8")
    with output.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        rows = data["comparison"]
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
