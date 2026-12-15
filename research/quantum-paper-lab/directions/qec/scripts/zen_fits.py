"""Offline finite-window fits of Zen Fig.21; Python 3.11 standard library."""

import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = [
    "results/zen-surface-layouts-20261216/metrics.json",
    "results/zen-surface-layouts-20261216/comparison.csv",
    "results/zen-five-connectivity-20261212/metrics.json",
    "results/zen-steane-connectivity-20261213/metrics.json",
    "results/zen-steane-connectivity-20261213/ordering.json",
    "references/zen-fig21-steane.json",
]
GRID = [10 ** (-3 + 2.5 * i / 19) for i in range(20)]


def load(path):
    return json.loads((ROOT / path).read_text())


def forward(a, b, p):
    """Positive Bernstein-form path weights, not ordinary power coefficients."""
    if len(a) != len(b) or not a or not 0 <= p <= 1:
        raise ValueError("invalid path polynomial")
    n = len(a) - 1

    def mass(weights):
        return math.fsum(v * p**k * (1 - p) ** (n - k) for k, v in enumerate(weights))

    accepted = mass(a)
    if accepted <= 0:
        raise ValueError("zero acceptance")
    return accepted, mass(b) / accepted


def fit(points, rule):
    if len(points) < 3 or any(p <= 0 or not 0 < a <= 1 or q <= 0 for p, a, q in points):
        raise ValueError("invalid fit inputs")
    if rule == "log":
        a = -math.fsum(p * math.log(x) for p, x, _ in points) / math.fsum(
            p * p for p, _, _ in points
        )
        c = math.exp(math.fsum(math.log(q / p**2) for p, _, q in points) / len(points))
    elif rule == "original":

        def loss(a):
            return math.fsum((x - math.exp(-a * p)) ** 2 for p, x, _ in points)

        lo, hi = 0.0, 100.0
        # Fixed deterministic ternary minimization; smooth unimodal exponential fit.
        for _ in range(160):
            l, r = (2 * lo + hi) / 3, (lo + 2 * hi) / 3
            if loss(l) <= loss(r):
                hi = r
            else:
                lo = l
        a = (lo + hi) / 2
        c = math.fsum(p * p * q for p, _, q in points) / math.fsum(
            p**4 for p, _, _ in points
        )
    else:
        raise ValueError(rule)
    return a, c


def compatible(value, target, tolerance):
    return target is None or abs(value - target) <= tolerance + 1e-12


def inputs():
    blocks, direct = {}, {}
    surface = load(SOURCES[0])
    with (ROOT / SOURCES[1]).open(newline="") as f:
        old = list(csv.DictReader(f))
    for name, item in surface.items():
        weights = item["fault_paths"]
        scale = weights["accepted_k"][0]
        a = [v / scale for v in weights["accepted_k"]]
        b = [v / scale for v in weights["accepted_failed_k"]]
        pts = [(p, *forward(a, b, p)) for p in GRID]
        for row in (r for r in old if r["circuit"] == name):
            expected = pts[int(row["index"])][1 if row["panel"] == "21a" else 2]
            if not math.isclose(expected, float(row["exact"]), rel_tol=2e-12):
                raise ValueError("surface archive mismatch")
        key = "surface/" + name
        blocks[key] = dict(
            points=pts,
            targets=(3.42, 3.97) if name == "all" else (8.22, 2.98),
            tolerance=0.005,
            low=(len(a) - 1 - a[1], b[2]),
            mode="path_forward",
        )
        direct[key] = {
            panel: {k: item[panel][k] for k in ("read", "passed", "missed")}
            for panel in ("21a", "21b")
        }
    ordering = load(SOURCES[4])["layouts"]
    targets = load(SOURCES[5])["paper_fits"]
    for code, path in (("five", SOURCES[2]), ("steane", SOURCES[3])):
        for name, item in load(path).items():
            key = code + "/" + name
            pts = [
                (r["p"], r["acceptance"]["exact"], r["conditional_error"]["exact"])
                for r in item["points"]
            ]
            if len(pts) != 20 or any(
                not math.isclose(x[0], p, rel_tol=1e-12) for x, p in zip(pts, GRID)
            ):
                raise ValueError("incomplete grid")
            if code == "steane":
                w = ordering[name]
                a, b = w["accepted_weights"], w["accepted_error_weights"]
                computed = [(p, *forward(a, b, p)) for p in GRID]
                if any(
                    not math.isclose(x, y, rel_tol=2e-12)
                    for left, right in zip(pts, computed)
                    for x, y in zip(left, right)
                ):
                    raise ValueError("Steane archive mismatch")
                pts = computed
                target = (
                    targets[name]["acceptance_exp_coefficient"],
                    targets[name]["error_quadratic_coefficient"],
                )
                low = (len(a) - 1 - a[1], b[2])
            else:
                target = (11.1, 16.3) if name == "all" else (16.1, 21.3)
                probe = item["low_noise"][0]
                low = ((1 - probe["acceptance"]) / probe["p"], probe["coefficient"])
            blocks[key] = dict(
                points=pts,
                targets=target,
                tolerance=0.05 if code == "five" else 0.005,
                low=low,
                mode="cached_exact" if code == "five" else "path_forward",
            )
            direct[key] = {}
            for panel, field in (("21a", "acceptance"), ("21b", "conditional_error")):
                visible = [
                    r[field] for r in item["points"] if r[field]["paper"] is not None
                ]
                direct[key][panel] = dict(
                    read=len(visible), passed=sum(r["passed"] for r in visible)
                )
    return blocks, direct


def run():
    blocks, direct = inputs()
    rows, windows = [], {}
    for rule in ("log", "original"):
        for key, b in blocks.items():
            for panel, value, target in zip(
                ("21a", "21b"), fit(b["points"], rule), b["targets"]
            ):
                rows.append(
                    dict(
                        circuit=key,
                        category="fixed_" + rule,
                        panel=panel,
                        paper=target,
                        current=value,
                        delta=None if target is None else value - target,
                        rounding_compatible=None
                        if target is None
                        else compatible(value, target, b["tolerance"]),
                    )
                )
        scans = []
        for start in range(18):
            for stop in range(start + 3, 21):
                estimates = {
                    k: fit(v["points"][start:stop], rule) for k, v in blocks.items()
                }
                scans.append((start, stop, estimates))
        groups = {
            "surface_printed": ["surface/all", "surface/grid"],
            "surface_9_0": ["surface/all", "surface/9_0.stim"],
            "surface_9_5": ["surface/all", "surface/9_5.stim"],
            "steane": ["steane/all", "steane/grid"],
            "five": ["five/all", "five/grid"],
            "five_error_only": ["five/all", "five/grid"],
        }
        summary = {}
        for group, keys in groups.items():
            hits = [
                [i, j - 1]
                for i, j, est in scans
                if all(
                    compatible(value, target, blocks[k]["tolerance"])
                    for k in keys
                    for j, (value, target) in enumerate(
                        zip(est[k], blocks[k]["targets"])
                    )
                    if group != "five_error_only" or j == 1
                )
            ]
            summary[group] = dict(windows=len(scans), simultaneous_matches=hits)
        summary["ranges"] = {
            k: {
                panel: [
                    min(e[k][idx] for _, _, e in scans),
                    max(e[k][idx] for _, _, e in scans),
                ]
                for idx, panel in enumerate(("21a", "21b"))
            }
            for k in blocks
        }
        windows[rule] = summary
    for k, b in blocks.items():
        for panel, value, target in zip(("21a", "21b"), b["low"], b["targets"]):
            rows.append(
                dict(
                    circuit=k,
                    category="probe_1e-6"
                    if k.startswith("five/")
                    else "analytic_limit",
                    panel=panel,
                    paper=target,
                    current=value,
                    delta=None if target is None else value - target,
                    rounding_compatible=None,
                )
            )
    differences = [
        g[2] / g[0] ** 2 - a[2] / a[0] ** 2
        for a, g in zip(blocks["steane/all"]["points"], blocks["steane/grid"]["points"])
    ]
    bound = dict(
        min=min(differences),
        max=max(differences),
        paper_difference=0.25,
        minimum_after_rounding=0.24,
        excluded=max(differences) < 0.24,
        scope="same nonnegative original-scale quadratic weights on existing 20 points",
    )
    return dict(
        status="partial; fixed fits and finite sensitivity do not establish author rule",
        points_per_circuit=20,
        new_shots=0,
        training=0,
        modes={k: b["mode"] for k, b in blocks.items()},
        original_direct_scores=direct,
        sensitivity=windows,
        steane_common_weight_bound=bound,
    ), rows


def main(output):
    metrics, rows = run()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(metrics, indent=2, allow_nan=False) + "\n")
    with output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    main(parser.parse_args().output)
