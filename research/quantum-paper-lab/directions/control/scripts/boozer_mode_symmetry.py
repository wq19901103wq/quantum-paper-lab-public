"""Discrete symmetries of the resonant Boozer two-mode model (gamma units)."""

import argparse
import csv
import json
from math import sqrt
from pathlib import Path

from boozer_dark import _cg, _same_f_operators

ROOT = Path(__file__).resolve().parents[1] / "results"
EPS, BAND = 1e-12, 0.000118005
BASIS = [
    (s, f, m, a, b)
    for s in "ge"
    for f in (3, 4)
    for m in range(-f, f + 1)
    for a in range(3)
    for b in range(3)
]
G, K = 16 / 2.6, 4.2 / 2.6
BRANCH = {(3, 3): 3 / 4, (4, 3): 1 / 4, (4, 4): 7 / 12, (3, 4): 5 / 12}


def operators(x, px=1, pz=1):
    """Sparse (row, column) entries. px,pz mask only the F=3 pump."""
    spin = {f: _same_f_operators(f) for f in (3, 4)}
    h, cross = {}, {}
    jumps = {
        key: {}
        for key in ["a", "b"] + [(f, e, q) for f, e in BRANCH for q in (-1, 0, 1)]
    }

    def pair(i, j, v):
        if v:
            h[i, j], h[j, i] = v, v.conjugate()

    for j in BASIS:
        s, e, n, a, b = j
        if a:
            jumps["a"][(s, e, n, a - 1, b), j] = sqrt(2 * K * a)
        if b:
            jumps["b"][(s, e, n, a, b - 1), j] = sqrt(2 * K * b)
            if a < 2:
                cross[(s, e, n, a + 1, b - 1), j] = sqrt((a + 1) * b)
        shift = {"g": {3: -0.35, 4: 0.35}, "e": {3: 0, 4: 0.37}}[s][e]
        if n < e:
            pair(
                (s, e, n + 1, a, b),
                j,
                0.75 * shift / 2.6 * spin[e]["Fy"][n + 1 + e][n + e],
            )
        if s == "g":
            continue
        for q in (-1, 0, 1):
            m = n - q
            if abs(m) <= e:
                dx, dz = (spin[e][k][m + e][n + e] for k in ("Ax", "Az"))
                drive = (
                    sqrt(9 * x * 13 / 7) * (px * dx + pz * dz)
                    if e == 3
                    else sqrt(13) * (dx + dz)
                )
                pair(("g", e, m, a, b), j, drive / sqrt(2))
            for f in (3, 4):
                d = _cg(f, m, 1, q, e, n)
                if not d:
                    continue
                jumps[f, e, q][("g", f, m, a, b), j] = sqrt(2 * BRANCH[f, e]) * d
                if (f, e) == (4, 3):
                    if q and a < 2:
                        pair(("g", f, m, a + 1, b), j, -q * G * d * sqrt((a + 1) / 2))
                    if not q and b < 2:
                        pair(("g", f, m, a, b + 1), j, G * d * sqrt(b + 1))
    return h, jumps, cross


def residuals(x, kind):
    h, jumps, cross = operators(x)
    anti = kind == "K"
    turn = kind == "Y"
    transform = {}
    for j in BASIS:
        s, f, m, a, b = j
        sign = (-1) ** (s == "e")
        if turn:
            sign *= (-1) ** (f - m)
        elif not anti:
            sign = (-1) ** (a + m)  # Rz(pi) with a parity
        transform[j] = (s, f, -m if turn else m, a, b), sign

    def error(op, target, phase):
        # Equal support sizes and a bijection suffice to check both directions.
        assert len(op) == len(target) > 0
        return max(
            abs(
                si * sj * (v.conjugate() if anti else v) - phase * target.get((r, c), 0)
            )
            for (i, j), v in op.items()
            for r, si in [transform[i]]
            for c, sj in [transform[j]]
        )

    out = {
        "H": error(h, h, -1 if anti else 1),
        "cross": error(cross, cross, -1 if kind == "Z" else 1),
    }
    for key, op in jumps.items():
        if isinstance(key, str):
            out[key] = error(op, op, -1 if kind == "Z" and key == "a" else 1)
        else:
            f, e, q = key
            phase = -1 if anti else (-1) ** q
            out[str(key)] = error(op, jumps[f, e, -q if turn else q], phase)
    return out


def fourth(px=1, pz=1):
    h, _, cross = operators(1, px, pz)
    total = 0j
    for m in range(-3, 4):
        psi = {("g", 3, m, 0, 0): 1}
        for _ in range(2):
            nxt = {}
            for (i, j), v in h.items():
                if j in psi:
                    nxt[i] = nxt.get(i, 0) + v * psi[j]
            psi = nxt
        total += sum(
            psi.get(i, 0).conjugate() * v * psi.get(j, 0) for (i, j), v in cross.items()
        )
    return total / (7 * 4)


def comparison():
    def read(folder):
        with (ROOT / folder / "comparison.csv").open() as stream:
            return list(csv.DictReader(stream))

    rows = []
    modes = read("boozer-modes-20261216")
    previous = read("boozer-coherence-20261218")
    lookup = {(r["panel"], float(r["x"])): r for r in previous}
    if len(lookup) != len(previous) or len(modes) != 99:
        raise ValueError("archive size or duplicate")
    for r in modes:
        panel, x = r["panel"], float(r["x"])
        old = lookup.pop((panel, x))
        paper, a, b = (float(r[k]) for k in ("paper", "na", "nb"))
        mean = (a + b) / 2
        delta = mean - paper
        need = max(0, abs(delta) - BAND)
        ratio = need / sqrt(a * b) if need else 0.0
        if not (
            all(abs(float(old[k]) - float(r[k])) <= EPS for k in ("paper", "na", "nb"))
            and abs(mean - float(r["prediction"])) <= EPS
            and abs(ratio - float(old["equal_weight_min_normalized_coherence"])) <= EPS
        ):
            raise ValueError((panel, x))
        rows.append(
            dict(
                panel=panel,
                x=x,
                paper=paper,
                na=a,
                nb=b,
                mean=mean,
                delta=delta,
                passed=abs(delta) <= BAND,
                min_abs_real=need,
                required_sign=0 if not need else (-1 if delta > 0 else 1),
                min_normalized=ratio,
            )
        )
    if lookup:
        raise ValueError("extra points")
    return rows


ARCHIVE = ROOT / "boozer-mode-symmetry-20261218" / "coherence.json"


def steady_cross(x):
    """Independent calculation of the off-diagonal first-order field moment."""
    if x == 0:
        return [0.0, 0.0, 0.0, 0.0, 0.0]
    import numpy as np
    import boozer_modes as modes

    blocks, _, residual, _, _ = modes.Model(x).density()
    rho = np.zeros((288, 288), complex)
    for g, block in zip(modes.GROUPS, blocks, strict=True):
        rho[np.ix_(g, g)] = block
    # Trace out the 32 atomic states, then sum the two-mode coherence.
    field = np.trace(rho.reshape(32, 9, 32, 9), axis1=0, axis2=2)
    na, nb = field.diagonal().real @ np.stack([modes.NA, modes.NB], axis=1)
    c = sum(
        sqrt((a + 1) * b) * field[3 * a + b, 3 * (a + 1) + b - 1]
        for a in range(2)
        for b in (1, 2)
    )
    return list(map(float, [na, nb, c.real, c.imag, residual]))


def attach(rows, archive):
    if len(rows) != len(archive):
        raise ValueError("incomplete steady run")
    for r, (panel, x, a, b, re, im, res) in zip(rows, archive, strict=True):
        if (
            (panel, x) != (r["panel"], r["x"])
            or not max(
                abs(a - r["na"]),
                abs(b - r["nb"]),
                abs(im),
                abs(complex(re, im)) - sqrt(a * b),
            )
            <= 1e-10
            or not 0 <= res <= 1e-8
        ):
            raise ValueError((panel, x))
        mean, y = r["mean"], r["paper"]
        radius = sqrt(((a - b) / 2) ** 2 + re * re + im * im)
        gap = max(0.0, abs(mean - y) - radius)
        r.update(
            real=re,
            imag=im,
            steady_residual=res,
            plus=mean + re,
            plus_delta=mean + re - y,
            plus_pass=abs(mean + re - y) <= BAND,
            equal_any_phase=abs(r["delta"]) <= BAND + abs(complex(re, im)),
            eigen_min=mean - radius,
            eigen_max=mean + radius,
            min_error=gap,
            any_analyzer=gap <= BAND,
        )


def main(output, simulate=False):
    checks = {x: {k: residuals(x, k) for k in "KYZ"} for x in (0, 1)}
    for group in checks.values():
        for k, values in group.items():
            for name, v in values.items():
                if (v > EPS) != (k == "Z" and name == "H"):
                    raise ValueError((k, name, v))
    coeff = [fourth(*mask) for mask in [(1, 1), (1, 0), (0, 1)]]
    if abs(coeff[0].real) <= EPS or max(abs(coeff[0].imag), *map(abs, coeff[1:])) > EPS:
        raise ValueError(coeff)
    rows = comparison()
    if simulate:
        archive = [[r["panel"], r["x"], *steady_cross(r["x"])] for r in rows]
    else:
        archive = json.loads(ARCHIVE.read_text())
    attach(rows, archive)
    if simulate:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.with_name("coherence.json").write_text(
            json.dumps(archive, allow_nan=False) + "\n"
        )
    result = dict(
        tolerance=BAND,
        operator_tolerance=EPS,
        residuals=checks,
        real_t4=dict(zip(("both", "x_only", "z_only"), [v.real for v in coeff])),
    )
    for panel, count in [("12c", 51), ("12d", 48)]:
        group = [r for r in rows if r["panel"] == panel]
        if len(group) != count:
            raise ValueError(panel)
        result[panel] = dict(
            points=count,
            plus_pass=sum(r["plus_pass"] for r in group),
            equal_any_phase=sum(r["equal_any_phase"] for r in group),
            any_analyzer=sum(r["any_analyzer"] for r in group),
            max_imag=max(abs(r["imag"]) for r in group),
            max_residual=max(r["steady_residual"] for r in group),
            worst_lower_bound=max(group, key=lambda r: r["min_error"]),
            passed=sum(r["passed"] for r in group),
            negative_needed=sum(r["required_sign"] < 0 for r in group),
            worst=max(group, key=lambda r: abs(r["delta"])),
            overlap=max(group, key=lambda r: r["min_normalized"]),
        )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    with output.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--simulate", action="store_true")
    args = parser.parse_args()
    main(args.output, args.simulate)
