"""Surface-17 logical zero on the two layouts in Zen et al. Fig. 21."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import stim

import zen_fault_orders as faults
import zen_grid
import zen_surface17 as z
from zen_steane_verification import paper_value

ROOT = z.REF.parent
GRID = np.logspace(-3, -0.5, 20)
PROBES = [1e-6, 1e-5]


def load(name):
    return json.loads((z.REF / name).read_text())


def all_to_all(ref):
    """Check the published temporal order on each wire, allowing disjoint swaps."""
    raw = ref["text"].encode()
    if hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest() != ref["blob"]:
        raise ValueError("changed upstream circuit")
    h, cx = list(stim.Circuit(ref["text"]))
    sites = [q.value for q in cx.targets_copy()]
    pairs = [sites[i : i + 2] for i in range(0, len(sites), 2)]
    paper = ref["appendix_m"]
    if (h.name, cx.name) != ("H", "CX") or [q.value for q in h.targets_copy()] != paper[
        "h_start"
    ]:
        raise ValueError("unexpected preparation")

    def order(p):
        return [[gate for gate in p if q in gate] for q in range(10)]

    if order(pairs) != order(paper["cx"]):
        raise ValueError("different gate order")
    return paper


def archived_grid():
    points = json.loads(
        (ROOT / "results/zen-surface17-20261211/metrics.json").read_text()
    )["flag"]["points"]
    full = {"grid": [r["monte_carlo"] | {"p": r["p"]} for r in points]}
    with (ROOT / "results/zen-grid-20261215/comparison.csv").open() as f:
        rows = list(csv.DictReader(f))
    for name in ("9_0.stim", "9_5.stim"):
        full[name] = [
            {k: int(r[k]) for k in ("seed", "shots", "accepted", "failed")}
            | {"p": float(r["p"])}
            for r in rows
            if r["circuit"] == name
        ]
    for block in full.values():
        np.testing.assert_allclose([x["p"] for x in block], GRID, atol=0, rtol=1e-12)
    return full


def scores(a, q, mc):
    n, k, m = mc["shots"], mc["accepted"], mc["failed"]
    if n != z.SHOTS or not 0 <= m <= k <= n or not k:
        raise ValueError("invalid shot counts")
    se = np.sqrt(a * (1 - a) / n)
    err = np.sqrt(q * (1 - q) / (n * a))
    return (
        (a, 3 / 510 + 4 * se, 3 / 510 + 4 * se, (k / n - a) / se),
        (
            q,
            q * (1 - 10 ** (-0.06)) + 4 * err,
            q * (10**0.06 - 1) + 4 * err,
            (m / k - q) / np.sqrt(q * (1 - q) / k),
        ),
    )


def sensitivity(visible, label):
    """Inclusive lower/upper counts if each y-center can move by one pixel."""
    guaranteed = possible = 0
    for row in visible:
        y = row["paper"]
        lo, hi = (
            (y - 1 / 510, y + 1 / 510)
            if label == "21a"
            else (y / 10 ** (1 / 78.75), y * 10 ** (1 / 78.75))
        )
        guaranteed += int(row["lower"] <= lo and hi <= row["upper"])
        possible += int(row["lower"] <= hi and lo <= row["upper"])
    return [guaranteed, possible]


def compare_layouts(grid, full, numerator, denominator):
    """Sign of grid - full on 0 < p < 1/3, by exact integer coefficients."""

    # Each path with k bad gates has weight p**k (1-p)**(n-k).
    # Cross multiply the probabilities, then substitute p = t/(1+3t).
    def product(a, b):
        return [
            int(v)
            for v in np.convolve(np.array(a, dtype=object), np.array(b, dtype=object))
        ]

    left = product(grid[numerator], full[denominator])
    right = product(full[numerator], grid[denominator])
    diff = [a - b for a, b in zip(left, right, strict=True)]
    n = len(diff) - 1
    coeffs = [
        sum(diff[k] * math.comb(n - k, j - k) * 2 ** (j - k) for k in range(j + 1))
        for j in range(n + 1)
    ]
    signs = [v > 0 for v in coeffs if v]
    changes = sum(a != b for a, b in zip(signs, signs[1:]))
    if not signs or changes > 1:
        raise ValueError("ordering needs further root isolation")
    lo, hi = 0, 10**12 // 3

    # At p=i/10^12, (10^12)^n times the numerator is an integer.
    def value(i):
        return sum(c * i**k * (10**12 - i) ** (n - k) for k, c in enumerate(diff))

    bounds = None
    if changes:
        if (value(hi) > 0) == signs[0] or value(hi) == 0:
            raise ValueError("crossing not bracketed")
        while hi - lo > 1:
            mid = (hi + lo) // 2
            if (value(mid) > 0) == signs[0]:
                lo = mid
            else:
                hi = mid
        if value(lo) * value(hi) >= 0:
            raise ValueError("expected strict bracket")
        bounds = [lo / 10**12, hi / 10**12]
    return dict(
        grid_lower_at_small_p=not signs[0], sign_changes=changes, crossing_p=bounds
    )


def run():
    ref = load("zen-fig21-surface.json")
    panels = load("zen-fig21-steane.json")["panels"]
    for label, panel in panels.items():
        panel["marker_center_y_px"] = {
            k: v["y"] for k, v in ref["digitization"][label].items()
        }
    words = load("zen-table1.json")["code_generators"]["Surface-17"]
    zs = [w for w in words if "Z" in w]
    recovery, decision = z.decision_table(z.data_masks(zs))
    specs = {"all": all_to_all(ref), "grid": load("zen-fig9.json")["flag"]}
    archive = archived_grid()
    specs.update({k: row for k, (row, _) in zen_grid.inputs() if k in archive})
    if len(specs) != 4:
        raise ValueError("missing comparison circuit")
    results, rows, counts = {}, [], {}
    for name, spec in specs.items():
        layout = "all" if name == "all" else "grid"
        flags = 1 if layout == "all" else 4
        ops, _ = z.circuits(spec, 0)
        ideal = z.check_ideal(ops, "flag", words)
        checks = [z.observable(w) for w in zs + ["Z" * 9]]
        checks += [z.observable("I" * 9, q) for q in range(9, 9 + flags)]
        a, q = z.exact(ops, checks, np.r_[GRID, PROBES], recovery)
        order = float(np.log10(q[-1] / q[-2]))
        item = dict(
            cx=len(spec["cx"]),
            flags=flags,
            ideal=ideal["code_checks_and_logical_z"],
            slope=order,
            order_passed=abs(order - 2) <= 0.05,
            acceptance_slope=float((1 - a[-2]) / PROBES[0]),
            quadratic=float(q[-2] / PROBES[0] ** 2),
        )
        # A second derivation uses the integer paths for Fig. 9, including
        # three idle flag bits in the fully connected circuit.
        paths = counts[name] = faults.decompose(faults.build_circuit(spec), "flag", zs)
        n = len(paths["accepted_k"]) - 1
        x = np.r_[GRID, PROBES]

        def mass(key):
            return sum(
                (v / paths["total_labels"]) * x**k * (1 - x) ** (n - k)
                for k, v in enumerate(paths[key])
            )

        np.testing.assert_allclose(mass("accepted_k"), a, rtol=2e-13, atol=0)
        np.testing.assert_allclose(mass("accepted_failed_k"), a * q, rtol=2e-13, atol=0)
        item["fault_paths"] = {
            key: paths[key] for key in ("accepted_k", "accepted_failed_k")
        }
        if name != "all":
            item["acceptance_vs_full"] = compare_layouts(
                paths, counts["all"], "accepted_k", "total_k"
            )
            item["error_vs_full"] = compare_layouts(
                paths, counts["all"], "accepted_failed_k", "accepted_k"
            )
        for i, p in enumerate(GRID):
            if name == "all":
                # The shared sampler pads the single flag register with three unused |0>s.
                mc = z.sample(
                    z.circuits(spec, p)[1], decision, "flag", 202612162100 + i
                )
            else:
                mc = archive[name][i]
            for label, (exact, lo, hi, sigma) in zip(
                ("21a", "21b"), scores(a[i], q[i], mc)
            ):
                panel = panels[label]
                y = panel["marker_center_y_px"][layout][i]
                paper = paper_value(panel, layout, i) if y is not None else None
                rows.append(
                    dict(
                        circuit=name,
                        panel=label,
                        index=i,
                        p=p,
                        paper=paper,
                        exact=exact,
                        delta=exact - paper if paper is not None else None,
                        lower=exact - lo,
                        upper=exact + hi,
                        passed=bool(exact - lo <= paper <= exact + hi)
                        if paper is not None
                        else None,
                        z=sigma,
                        **{k: mc[k] for k in ("seed", "shots", "accepted", "failed")},
                    )
                )
        for label in panels:
            group = [r for r in rows if r["circuit"] == name and r["panel"] == label]
            visible = [r for r in group if r["paper"] is not None]
            item[label] = dict(
                read=len(visible),
                passed=sum(r["passed"] for r in visible),
                one_pixel_pass_range=sensitivity(visible, label),
                max_abs_z=float(max(abs(r["z"]) for r in group)),
                missing=[r["index"] for r in group if r["paper"] is None],
                missed=[r["index"] for r in visible if not r["passed"]],
            )
        results[name] = item
    return results, rows


def main(out):
    results, rows = run()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
    with out.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    main(parser.parse_args().output)
