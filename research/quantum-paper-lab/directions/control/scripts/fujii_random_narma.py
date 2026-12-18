"""Fujii & Nakajima Fig. 12. White inputs in the five-spin quantum reservoir."""

import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from fujii_narma import narma_targets, aligned_targets
from fujii_reservoir_capacity import hamiltonian, P_ZERO, VIRTUAL_NODES, RCOND, SEED

HERE = Path(__file__).resolve().parents[1] / "results/fujii-random-narma-20261218"
ORDERS = (2, 5, 10, 15, 20)
TAUS = tuple(2**k for k in range(8))
INPUT = 2026121812
N = 20


def readouts(h, u, tau, washout=1000):
    """Keep just the last four spins. Contract the three input terms separately."""
    energy, basis = np.linalg.eigh(h)
    t = np.arange(1, 51) * tau / 50
    unitary = (basis * np.exp(-1j * t[:, None, None] * energy)) @ basis.T
    zero, one = np.split(unitary, 2, axis=-1)
    state = np.zeros((16, 16), complex)
    state[0, 0] = 1
    memory = np.empty((len(u) - washout, 16, 16), complex)
    amp0, amp1 = np.sqrt(1 - u), np.sqrt(u)
    for k, (a, b) in enumerate(zip(amp0, amp1)):
        if k >= washout:
            memory[k - washout] = state
        kraus = (a * zero[-1] + b * one[-1]).reshape(2, 16, 16)
        state = (kraus @ state @ kraus.conj().transpose(0, 2, 1)).sum(axis=0)
    drift = float(np.max(np.abs(np.trace(memory, axis1=1, axis2=2) - 1)))
    if drift > 1e-9:
        raise ArithmeticError(drift)

    def observable(x, y):
        return x.conj().transpose(0, 2, 1)[:, None] @ (
            P_ZERO.T[None, :, :, None] * y[:, None]
        )

    def expect(e):
        return (
            memory.reshape(len(memory), 256) @ e.swapaxes(-1, -2).reshape(250, 256).T
        ).real

    v = u[washout:, None]
    # Both off-diagonal density terms contribute to the real expectation.
    result = (
        (1 - v) * expect(observable(zero, zero))
        + v * expect(observable(one, one))
        + 2 * np.sqrt(v * (1 - v)) * expect(observable(zero, one))
    )
    return result.reshape(-1, 50, 5), drift


def nmse(x, y):
    design = np.column_stack([np.ones(len(x)), x])
    w, _, rank, _ = np.linalg.lstsq(design[:3000], y[:3000], rcond=RCOND)
    residual = design[3000:] @ w - y[3000:]
    return ((residual**2).sum(axis=0) / (y[3000:] ** 2).sum(axis=0)).tolist(), int(rank)


def signal(seed=INPUT):
    s = np.random.default_rng(seed).uniform(0, 0.2, 5000)
    targets = np.column_stack(
        [aligned_targets(narma_targets(s, n, 17 if n == 2 else 18)) for n in ORDERS]
    )
    return s, targets


RADII = np.arange(1, 40, 2) / 20
SIZES = (10, 20, 30, 50, 100)


def esn_states(s, w, win, radii=RADII):
    x = np.zeros((len(w), len(radii)))
    features = np.empty((len(s) - 1000, len(w), len(radii)))
    for t, u in enumerate(s):
        x = np.tanh((w @ x) * radii + win * u)
        if t >= 1000:
            features[t - 1000] = x
    return features


def simulate_baselines():
    from simulate_fujii_esn import network

    s, y = signal()
    result = {}
    for size in SIZES:
        batch = []
        for i in range(100):
            states = esn_states(s, *network(size, i))
            batch.append([nmse(x, y)[0] for x in states.transpose(2, 0, 1)])
        result[str(size)] = batch
        print("ESN", size, flush=True)
    lr = []
    for seed in range(2026121900, 2026122000):
        s, y = signal(seed)
        lr.append(nmse(s[1000:, None], y)[0])
    return dict(radii=RADII.tolist(), scores=result, lr_sensitivity=lr)


def simulate():
    s, targets = signal()
    lr, _ = nmse(s[1000:, None], targets)
    systems = []
    for i in range(N):
        seed = np.random.SeedSequence([SEED, i]).spawn(2)[0]
        h, j = hamiltonian(np.random.default_rng(seed), False)
        rows = []
        for tau in TAUS:
            f, drift = readouts(h, s / 0.2, tau)
            scores, ranks = [], []
            for v in VIRTUAL_NODES:
                stride = 50 // v
                value, rank = nmse(
                    f[:, stride - 1 :: stride].reshape(4000, -1), targets
                )
                scores.append(value)
                ranks.append(rank)
            rows.append(dict(tau=tau, trace_error=drift, nmse=scores, ranks=ranks))
        systems.append(dict(index=i, couplings=j, rows=rows))
        print("system", i + 1, flush=True)
    return dict(
        input_seed=INPUT,
        coupling_seed=SEED,
        orders=ORDERS,
        nodes=VIRTUAL_NODES,
        lr=lr,
        systems=systems,
    )


# (NMSE at lowest and highest selected ticks); remaining ticks check the axis.
TICKS = {
    2: (1e-6, 1e-5),
    5: (1e-4, 1e-3),
    10: (1e-3, 5e-3),
    15: (1e-3, 4e-3),
    20: (1e-3, 5e-3),
}


def extract(svg):
    """Read curves, standard deviations and baselines from Poppler's page-15 SVG."""
    import xml.etree.ElementTree as ET
    import re

    paths = [
        e
        for e in ET.parse(svg).iter()
        if e.tag.endswith("path") and "63.155, 541.548" in e.get("transform", "")
    ]
    if len(paths) != 278:
        raise ValueError("unexpected Figure 12 path layout")

    def lines(e):
        return [
            tuple(map(float, seg))
            for seg in re.findall(r"M (\S+) (\S+) L (\S+) (\S+)", e.get("d"))
        ]

    ref = {}
    for order, start in [(2, 222), (5, 112), (10, 167), (15, 0), (20, 56)]:
        left = lines(paths[start])[0][0]
        ticks = sorted(
            y
            for x, y, X, Y in lines(paths[start])
            if y == Y and x == left and 2 < X - x < 6
        )
        major = sorted(
            y
            for x, y, X, Y in lines(paths[start])
            if y == Y and x == left and 4 < X - x < 6
        )
        y0 = major[0]
        y1 = major[1] if len(major) == 2 else ticks[-1]
        lo, hi = TICKS[order]

        def value(y):
            return lo * (hi / lo) ** ((y - y0) / (y1 - y0))

        tick_error = max(
            abs(value(y) / lo - round(value(y) / lo)) for y in ticks if y0 <= y <= y1
        )
        if tick_error > 0.025:
            raise ValueError((order, tick_error))

        def read(y, e):
            return dict(
                y=y,
                paper=value(y),
                read_pp=value(y + float(e.get("stroke-width")) / 2) - value(y),
            )

        lr = paths[start + 1]
        panel = dict(
            calibration=[y0, lo, y1, hi],
            lr=read(lines(lr)[0][1], lr),
            esn_half_width=float(paths[start + 2].get("stroke-width")) / 2,
            esn={
                str(n): value(y)
                for n, (_, y, _, _) in zip(
                    (10, 20, 30, 50, 100), reversed(lines(paths[start + 2]))
                )
            },
            points=[],
        )
        colors = []
        for i, tau in enumerate(TAUS):
            # For each colour, the path with the first hollow square is followed
            # by the path for the solid symbols, after 11 short marker paths.
            e = paths[start + 3 + 13 * (i // 2) + 12 * (i % 2)]
            colors.append(e.get("stroke"))
            coords = list(
                map(float, e.get("d").split("M ")[-1].replace("L", " ").split())
            )
            bars = sorted((x, y, Y) for x, y, X, Y in lines(e) if x == X and y < Y)
            if (
                len(bars) != 6
                or len(coords) != 12
                or ("Z" in e.get("d")) != (i % 2 == 0)
            ):
                raise ValueError((order, tau, bars))
            for v, x, y, (xb, yl, yh) in zip(
                VIRTUAL_NODES, coords[::2], coords[1::2], bars, strict=True
            ):
                if (
                    abs(x - xb) > 0.02
                    or not yl < y < yh
                    or abs((x - left) / (coords[-2] - left) - math.log(v, 50)) > 0.002
                ):
                    raise ValueError((order, tau, v, x, xb, yl, y, yh))
                panel["points"].append(
                    dict(
                        tau=tau,
                        v=v,
                        x=x,
                        **read(y, e),
                        y_low=yl,
                        y_high=yh,
                        paper_sd=value(yh) - value(y),
                    )
                )
        if (
            any(a != b for a, b in zip(colors[::2], colors[1::2]))
            or len(set(colors)) != 4
        ):
            raise ValueError(colors)
        ref[str(order)] = panel
    return ref


def compare(ref, trials):
    if (
        tuple(trials["orders"]) != ORDERS
        or tuple(trials["nodes"]) != VIRTUAL_NODES
        or [s["index"] for s in trials["systems"]] != list(range(N))
        or any(
            tuple(row["tau"] for row in s["rows"]) != TAUS for s in trials["systems"]
        )
    ):
        raise ValueError("incomplete or reordered systems")
    values = np.array([[r["nmse"] for r in s["rows"]] for s in trials["systems"]])
    if (
        values.shape != (20, 8, 6, 5)
        or not np.isfinite(values).all()
        or values.min() < 0
    ):
        raise ValueError("invalid scores")
    means = values.mean(axis=0)
    sds = values.std(axis=0, ddof=1)
    summary = {}
    rows = []
    for j, n in enumerate(ORDERS):
        panel = ref[str(n)]
        lr = trials["lr"][j]
        base = panel["lr"]
        rows.append(
            dict(
                order=n,
                model="LR",
                tau=None,
                v=None,
                paper=base["paper"],
                local=lr,
                delta=lr - base["paper"],
                paper_sd=None,
                sd=None,
                limit=base["read_pp"],
                within=abs(lr - base["paper"]) <= base["read_pp"],
            )
        )
        points = panel["points"]
        if {(x["tau"], x["v"]) for x in points} != {
            (t, v) for t in TAUS for v in VIRTUAL_NODES
        } or len(points) != 48:
            raise ValueError("incomplete reference")
        local = []
        for point in points:
            tau, v = point["tau"], point["v"]
            a, b = TAUS.index(tau), VIRTUAL_NODES.index(v)
            mean = float(means[a, b, j])
            sd = float(sds[a, b, j])
            width = (
                3 * math.hypot(sd, point["paper_sd"]) / math.sqrt(N) + point["read_pp"]
            )
            delta = mean - point["paper"]
            local.append(
                dict(
                    order=n,
                    model="QR",
                    tau=tau,
                    v=v,
                    paper=point["paper"],
                    local=mean,
                    delta=delta,
                    paper_sd=point["paper_sd"],
                    sd=sd,
                    limit=width,
                    within=abs(delta) <= width,
                )
            )
        rows.extend(local)
        summary[str(n)] = dict(
            hits=sum(x["within"] for x in local),
            below_lr=sum(x["local"] < lr for x in local),
            paper_below_lr=sum(x["paper"] < base["paper"] for x in local),
            largest_difference=max(local, key=lambda x: abs(x["delta"])),
        )
    return dict(
        paper_reproduced=False,
        qr_hits=sum(r["within"] for r in rows if r["model"] == "QR"),
        lr_hits=sum(r["within"] for r in rows if r["model"] == "LR"),
        max_trace_error=max(
            r["trace_error"] for s in trials["systems"] for r in s["rows"]
        ),
        summary=summary,
    ), rows


def compare_baselines(ref, baselines):
    if baselines["radii"] != RADII.tolist():
        raise ValueError("radius grid")
    rows = []
    for size in SIZES:
        data = np.asarray(baselines["scores"][str(size)])
        if (
            data.shape != (100, 20, 5)
            or not np.isfinite(data).all()
            or np.any(data < 0)
        ):
            raise ValueError(size)
        means = data.mean(axis=0)
        for j, n in enumerate(ORDERS):
            selected = int(np.argmin(means[:, j]))
            panel = ref[str(n)]
            paper = panel["esn"].get(str(size))
            y0, low, y1, high = panel["calibration"]
            local = float(means[selected, j])
            width = (
                None
                if paper is None
                else paper
                * math.expm1(math.log(high / low) * panel["esn_half_width"] / (y1 - y0))
            )
            rows.append(
                dict(
                    order=n,
                    model="ESN",
                    size=size,
                    radius=float(RADII[selected]),
                    paper=paper,
                    local=local,
                    sd=float(data[:, selected, j].std(ddof=1)),
                    limit=width,
                    delta=None if paper is None else local - paper,
                    within=None if paper is None else abs(local - paper) <= width,
                )
            )
    lr = np.asarray(baselines["lr_sensitivity"])
    if lr.shape != (100, 5) or not np.isfinite(lr).all():
        raise ValueError("incomplete LR trials")
    sensitivity = {
        str(n): dict(
            min=float(min(lr[:, j])),
            max=float(max(lr[:, j])),
            count_le_paper=int(np.sum(lr[:, j] <= ref[str(n)]["lr"]["paper"])),
        )
        for j, n in enumerate(ORDERS)
    }
    return dict(
        available=sum(r["within"] is not None for r in rows),
        hits=sum(r["within"] is True for r in rows),
        lr_sensitivity=sensitivity,
        esn_results=rows,
    ), rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--simulate", action="store_true")
    ap.add_argument("--svg", type=Path)
    args = ap.parse_args()
    path = args.output
    path.parent.mkdir(parents=True, exist_ok=True)

    def save(f, v):
        f.write_text(json.dumps(v, allow_nan=False, indent=2) + "\n")

    if args.svg:
        ref = extract(args.svg)
        save(path.with_name("reference.json"), ref)
    else:
        ref = json.loads((HERE / "reference.json").read_text())
    if args.simulate:
        trials = simulate()
        path.with_name("trials.json").write_text(
            json.dumps(trials, allow_nan=False) + "\n"
        )
    else:
        trials = json.loads((HERE / "trials.json").read_text())
    if args.simulate:
        baselines = simulate_baselines()
        path.with_name("baselines.json").write_text(
            json.dumps(baselines, allow_nan=False) + "\n"
        )
    else:
        baselines = json.loads((HERE / "baselines.json").read_text())
    result, rows = compare(ref, trials)
    result["baselines"], additional = compare_baselines(ref, baselines)
    rows.extend(additional)
    save(path, result)
    with path.with_name("comparison.csv").open("w", newline="") as fp:
        w = csv.DictWriter(
            fp, fieldnames=[*rows[0], "size", "radius"], lineterminator="\n"
        )
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
