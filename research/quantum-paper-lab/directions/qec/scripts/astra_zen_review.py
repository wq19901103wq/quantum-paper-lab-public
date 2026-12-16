"""Independent Fig. 9b review via integer Walsh inversion (Python >=3.10)."""
import argparse
import csv
import hashlib
import json
import math
import platform
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/astra-zen-review-20261217"
FIG = ROOT / "references/zen-fig9.json"
TABLE = ROOT / "references/zen-table1.json"
OLD = ROOT / "results/zen-surface17-lookup-20261217/metrics.json"
RULES = ("fixed", "floor4", "floor8")
RATES = ("0", "0.001", "0.01", "0.1", "0.5", "p/10", "p")


def rate(name, p):
    if name == "p":
        return p
    if name == "p/10":
        return p / 10
    return float(name)


def masks(words):
    return [sum(1 << i for i, c in enumerate(w) if c != "I") for w in words]


def lookup(words):
    groups = [[] for _ in range(16)]
    checks = masks(words[:4])
    for pattern in range(512):
        s = sum(((pattern & m).bit_count() % 2) << i for i, m in enumerate(checks))
        groups[s].append(pattern)
    table = []
    for group in groups:
        assert len(group) == 32
        weight = min(x.bit_count() for x in group)
        ties = [x for x in group if x.bit_count() == weight]
        assert len({x.bit_count() % 2 for x in ties}) == 1
        table.append(weight % 2)
    return table


def spectrum(row, words, flag):
    # x[i], z[i] are output flips caused by X_i, Z_i at the current cut.
    # Bits 0..3 are Z checks, 4..7 X checks, 8 logical, 9..12 flags.
    m = masks(words)
    x = [256 + sum(1 << j for j in range(4) if m[j] >> i & 1)
         for i in range(9)] + [1 << ((9 if flag else 4) + i) for i in range(4)]
    z = [sum(1 << j for j in range(4, 8) if m[j] >> i & 1)
         for i in range(9)] + [0] * 4
    local = []
    for layer in ("h_end", "cx", "h_start"):
        for gate in reversed(row[layer]):
            if layer == "cx":
                c, t = gate
                local.append((x[c], z[c], x[t], z[t]))
                x[c] ^= x[t]
                z[t] ^= z[c]
            else:
                local.append((x[gate], z[gate]))
                x[gate], z[gate] = z[gate], x[gate]
    assert not any(z), "observables must be deterministic on the input"
    powers = []
    for k in range(8192 if flag else 512):
        h = cx = 0
        for basis in local:
            if any((b & k).bit_count() % 2 for b in basis):
                if len(basis) == 2:
                    h += 1
                else:
                    cx += 1
        powers.append((h, cx))
    return powers


def distribution(powers, p):
    # A nonconstant character sums to -1 over all nonidentity labels.
    # Use a common denominator to preserve rare O(p²) failures.
    if not 0 <= p <= 1:
        raise ValueError(p)
    a, b = p.as_integer_ratio()
    d = 15 * b
    n = max(h + c for h, c in powers)
    values = {(h, c): (d - 20*a)**h * (d - 16*a)**c * d**(n-h-c)
              for h, c in set(powers)}
    v = [values[key] for key in powers]
    step = 1
    while step < len(v):
        for start in range(0, len(v), 2*step):
            for i in range(start, start + step):
                j = i + step
                v[i], v[j] = v[i] + v[j], v[i] - v[j]
        step *= 2
    total = len(v) * d**n
    assert min(v) >= 0 and sum(v) == total
    groups = [[0]*512 for _ in range(len(v).bit_length() - 9)]
    for i, mass in enumerate(v):
        groups[(i >> 9).bit_count()][i % 512] += mass
    return [[x / total for x in g] for g in groups]


def decode(v, lut):
    a = math.fsum(v)
    fixed = math.fsum(v[i + 256*(1-lut[i % 16])] for i in range(256))
    four = math.fsum(min(math.fsum(v[i:i+256:16]), math.fsum(v[i+256::16]))
                     for i in range(16))
    eight = math.fsum(map(min, v[:256], v[256:]))
    return a, dict(zip(RULES, (fixed/a, four/a, eight/a)))


def readout(groups, f, lut):
    if not 0 <= f <= 1:
        raise ValueError(f)
    weights = [f**k * (1-f)**(len(groups)-1-k) for k in range(len(groups))]
    return decode([math.fsum(x*w for x, w in zip(col, weights))
                   for col in zip(*groups)], lut)


def band(q, a):
    err = 4 * math.sqrt(q*(1-q)/(1e7*a))
    return q/10**0.06 - err, q*10**0.06 + err


def continuous(groups, lut):
    # Grant the decoder true flag weight. Bound q and A separately on
    # each f interval. For t=f/(1-f), q >= sum(F_k t^k)/sum(A_k t^k).
    blocks = [decode(g, lut) for g in groups]
    masses = [a for a, _ in blocks]
    floors = [r["floor8"] for _, r in blocks]
    base = min(floors)
    lower = []
    for i in range(500):
        l, u = i/1000, (i+1)/1000
        excess = sum(a*(q-base)*(l/(1-l))**k
                     for k, (a, q) in enumerate(zip(masses, floors)))
        qmin = base + excess / sum(a*(u/(1-u))**k for k, a in enumerate(masses))
        amin = sum(a*l**k*(1-u)**(4-k) for k, a in enumerate(masses))
        # q/C - 4 sqrt(q/N) is increasing beyond its minimum at 4 C²/N.
        q = max(qmin, 4*10**0.12/(1e7*amin))
        lower.append(q/10**0.06 - 4*math.sqrt(q/(1e7*amin)))
    return base, min(lower)


def compute():
    fig = json.loads(FIG.read_text())
    words = json.loads(TABLE.read_text())["code_generators"]["Surface-17"]
    lut = lookup(words)
    (top, y0), *_, (bottom, y1) = fig["plot"]["y_ticks_px_log10"]
    grid = [10**(-3 + 2.5*i/19) for i in range(20)] + [1e-6, 1e-5]
    curves, bounds = {}, []
    for mode in ("msmt", "flag"):
        flag = mode == "flag"
        powers = spectrum(fig[mode], words, flag)
        for i, p in enumerate(grid):
            groups = distribution(powers, p)
            paper = (10**(y0+(fig[mode]["y_px"][i]-top)*(y1-y0)/(bottom-top))
                     if i < 20 else None)
            if flag:
                if i == 20:
                    low_classes = [decode(g, lut) for g in groups]
                floor, low = continuous(groups, lut)
                bounds.append(dict(p=p, min_weight_class_floor=floor,
                                   band_lower_bound=low,
                                   gap=None if paper is None else low-paper))
            for name in RATES if flag else ("0",):
                f = rate(name, p)
                a, qs = readout(groups, f, lut)
                point = dict(mode=mode, rate=name, index=i, p=p, f=f, paper=paper,
                             acceptance=a, **qs)
                for rule, q in qs.items():
                    lo, hi = band(q, a)
                    point[rule+"_delta"] = None if paper is None else q-paper
                    point[rule+"_ok"] = None if paper is None else lo <= paper <= hi
                curves.setdefault((mode, name), []).append(point)

    old = json.loads(OLD.read_text())
    errors = []
    for mode in ("flag", "msmt"):
        for r, ref in zip(curves[mode, "0"], old[mode]["points"]+old[mode]["low_p"],
                          strict=True):
            for k, key in (("p", "p"), ("fixed", "exact"), ("acceptance", "acceptance"),
                           ("floor4", "unrestricted_z_lut_floor"), ("paper", "paper")):
                if r[k] is not None:
                    errors.append(abs(r[k]/ref[key]-1))
    if max(errors) >= 2e-12:
        raise ValueError("archive mismatch")
    baseline = curves["msmt", "0"]
    summary = {}
    for (mode, name), rows in curves.items():
        for rule in RULES:
            bad = [r["index"] for r in rows[:20] if not r[rule+"_ok"]]
            q = rows[20][rule]
            s = dict(within=20-len(bad), missed=bad,
                     centers_below=sum(r["paper"] < r[rule] for r in rows[:20]),
                     coefficient=q/1e-12, order=math.log10(rows[21][rule]/q))
            if mode == "flag":
                s.update(ratio=baseline[20][rule]/q,
                         fixed_baseline_ratio=baseline[20]["fixed"]/q)
                b = summary["msmt/0/"+rule]
                s["joint_pass"] = (not bad and not b["missed"] and
                                   4.5 <= s["ratio"] <= 5.5 and
                                   max(abs(x["order"]-2) for x in (s, b)) <= .05)
            summary[f"{mode}/{name}/{rule}"] = s
    metrics = dict(primary_passed=summary["flag/0/fixed"]["joint_pass"],
                   post_hoc=True, max_relative_difference=max(errors), lut=lut,
                   summary=summary, continuous_flag_bounds=bounds,
                   low_p_flag_weight_classes=low_classes,
                   ratio_ceilings={rule: baseline[20][rule] /
                                   min(q[rule] for _, q in low_classes)
                                   for rule in RULES},
                   fixed_baseline_ratio_ceiling=baseline[20]["fixed"] /
                   bounds[20]["min_weight_class_floor"])
    return metrics, [r for rows in curves.values() for r in rows]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUT)
    out = parser.parse_args().output
    metrics, rows = compute()
    out.mkdir(parents=True, exist_ok=True)
    csv_path = out / "comparison.csv"
    with csv_path.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    path = out / "metrics.json"
    path.write_text(json.dumps(metrics, indent=2, allow_nan=False)+"\n")
    inputs = [FIG, TABLE, OLD, OUT/"protocol.md", Path(__file__).resolve(),
              ROOT/"tests/test_astra_zen_review.py"]
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in inputs}
    hashes.update({p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in (path, csv_path)})
    run = dict(status="passed", exit_code=0, python=platform.python_version(),
               command="python3 -B scripts/astra_zen_review.py", sha256=hashes)
    (out/"run.json").write_text(json.dumps(run, indent=2)+"\n")


if __name__ == "__main__":
    main()
