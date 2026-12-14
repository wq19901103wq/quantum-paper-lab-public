"""Lougovski et al., arXiv:0903.0851v1. Compare fixed loss sites across Figs. 11–12."""
import argparse
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

CONTROL = Path(__file__).resolve().parents[1]
BASE = CONTROL / "results/kimble-crosscheck-20261214"
sys.path.insert(0, str(BASE))
import compare_w as cw

LIMIT = .02
STAGES = ("input", "internal", "output")
MODES = ("click", "eq30")


def matrix(fig, stage, arm, mode="click"):
    """Four rows in detector order. Indices are zero-based before each stage."""
    power = {11: .5, 12: .55}[fig]
    r, t = np.sqrt([power, 1-power])
    first = np.kron(np.eye(2), [[r, t], [t, -r]])
    second = first[:, [0, 2, 1, 3]]
    loss = np.eye(4)
    loss[arm, arm] = np.sqrt(.6)
    m = {"input": second @ first @ loss, "internal": second @ loss @ first,
         "output": loss @ second @ first}[stage]
    np.testing.assert_allclose(np.linalg.svd(m, compute_uv=False),
                               [1, 1, 1, np.sqrt(.6)], atol=1e-14, rtol=0)
    if mode == "eq30":
        m /= np.linalg.norm(m, axis=1, keepdims=True)
    return m


def witness(paper):
    """An explicit product of two two-mode blocks, independent of the search."""
    R, q = .4, cw.Q
    r = ((1-q) - np.sqrt((1-q)**2 - 1.5*q*q*R))/2
    p = 1-q-r
    v = (1 + np.sqrt(1 - 1.5*R))/2  # heavier block on the attenuated side
    a = np.sqrt(np.array([v, v, 1-v, 1-v])/2)
    eps = np.sqrt(q/p)*a
    # Each block is in the basis |00>, |10>, |01>. Rows index the first block.
    psi = np.outer(np.r_[1., eps[:2]], np.r_[1., eps[2:]])
    psi /= np.linalg.norm(psi)
    single = np.r_[psi[1:, 0], psi[0, 1:]]
    sectors = [psi[0, 0]**2, single @ single, (psi[1:, 1:]**2).sum()]
    np.testing.assert_allclose(sectors, [p, q, r], rtol=0, atol=1e-14)
    value = cw.w.detected(single, cw.w.network(.5, .6))
    return dict(R=R, p=p, q=q, r=r, epsilon=eps.tolist(), sectors=sectors,
                delta=value, paper=paper, difference=value-paper,
                below_tolerance=bool(value < paper-LIMIT))


def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def baseline():
    """Re-run all original comparisons in isolation and check the archived grid."""
    with TemporaryDirectory() as tmp:
        shutil.copyfile(BASE/"original.csv", Path(tmp)/"original.csv")
        summary = json.loads(subprocess.check_output(
            [sys.executable, "-B", str(BASE/"compare_w.py")], cwd=tmp))
        actual = rows(Path(tmp)/"w_comparison.csv")
    archived = rows(BASE/"w_comparison.csv")
    if len(archived) != 311 or len(actual) != len(archived):
        raise ValueError("Incorrect number of W-state reference points")
    for a, b in zip(actual, archived):
        for key in a:
            if key in ("figure", "series") or not b[key]:
                if a[key] != b[key]:
                    raise ValueError((key, a, b))
            elif abs(float(a[key])-float(b[key])) > 1e-9:
                raise ValueError((key, a, b))
    bounds = [cw.w.variance([1/np.sqrt(k)]*k+[0]*(4-k)) for k in range(1, 4)]
    np.testing.assert_allclose(bounds, [.75, .5, 5/12], atol=1e-9, rtol=0)
    summary.update(fig2=bounds, n=len(actual),
                   within=sum(float(row["abs_error"]) <= LIMIT for row in actual))
    return actual, summary


def scan(data):
    for fig in (11, 12):
        points = [r for r in data if r["figure"] == str(fig) and r["series"].startswith("device/")]
        for stage in STAGES:
            for arm in range(4):
                for mode in MODES:
                    m = matrix(fig, stage, arm, mode)
                    projectors = mode == "eq30"
                    envelopes = {n: cw.product_envelope(m, n, projectors) for n in (24, 48)}
                    for row in points:
                        cut = row["series"].split("/")[1]
                        x, y = float(row["x"]), float(row["paper"])
                        coarse, fine = [
                            cw.interp(x, envelopes[n]) if cut == "separable" else
                            cw.bisect_boundary(m, int(cut[0]), x, 2*n, projectors)
                            for n in (24, 48)]
                        if arm == 0 and stage != "output":
                            col = stage+"_eq30" if projectors else (
                                "computed" if stage == "internal" else "input")
                            np.testing.assert_allclose(fine, float(row[col]), atol=1e-9, rtol=0)
                        yield dict(figure=fig, stage=stage, arm=arm+1, mode=mode, cut=cut,
                                   R=x, paper=y, coarse=coarse, delta=fine, difference=fine-y,
                                   grid_change=abs(fine-coarse), within=int(abs(fine-y) <= LIMIT))


def summarize(data):
    results = {}
    for row in data:
        key = f"{row['stage']}-{row['arm']}-{row['mode']}"
        item = results.setdefault(key, {"11": 0, "12": 0, "worst": 0., "grid_change": 0.})
        item[str(row["figure"])] += row["within"]
        item["worst"] = max(item["worst"], abs(row["difference"]))
        item["grid_change"] = max(item["grid_change"], row["grid_change"])
    return results


def plot(data, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 3, figsize=(10, 5.7), sharey="col")
    for i, k in enumerate((11, 12)):
        for j, cut in enumerate(("separable", "2+2", "1+3")):
            ax = axes[i, j]
            selected = [r for r in data if r["figure"] == k and r["cut"] == cut
                        and r["arm"] == 1 and r["mode"] == "click"]
            for stage, color, ls in zip(STAGES, ["#bf570c", "#006d77", "#6356a7"], ["--", "-", ":"]):
                points = [r for r in selected if r["stage"] == stage]
                x = [r["R"] for r in points]
                if stage == "input":
                    y = np.array([r["paper"] for r in points])
                    ax.fill_between(x, y-LIMIT, y+LIMIT, color="#dbe1e7", alpha=.8)
                    ax.scatter(x, y, label="Paper (±0.02)", c="#172336", s=18, zorder=5)
                ax.plot(x, [r["delta"] for r in points], ls, color=color, label=stage.capitalize())
            if i == 0:
                ax.set_title(cut.capitalize(), fontweight="bold")
            if j == 0:
                ax.set_ylabel(f"Fig. {k}    Δ")
            if i == 1:
                ax.set_xlabel("R")
            ax.grid(alpha=.15)
            ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle("One lossy arm   /   60% power transmission   /   click conditioning", y=.985)
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="upper center",
               ncol=4, bbox_to_anchor=(.5, .94), frameon=False)
    fig.tight_layout(rect=(0, 0, 1, .88))
    fig.savefig(path, dpi=155)
    plt.close(fig)


def product13(q, r):
    """Eq. (21) on |0>, |1> per mode, retaining the two-excitation sector."""
    p = 1-q-r
    if q <= 0 or p <= 0 or r < 0 or 4*p*r > q*q+1e-14:
        raise ValueError("Infeasible 1+3 block probabilities")
    v = (1-np.sqrt(max(0., 1-4*p*r/q**2)))/2
    a = np.array([1., np.sqrt(v*q/p)])
    b = np.zeros(8)
    b[0], b[[1, 2, 4]] = 1, np.sqrt((1-v)*q/(3*p))
    psi = np.kron(a, b)
    return np.outer(psi, psi)/(psi @ psi)


def observe13(rho):
    """Read the sectors and W projections directly from a 16 by 16 density matrix."""
    modes = [8, 4, 2, 1]
    one = rho[np.ix_(modes, modes)]
    q = np.trace(one)
    w = np.array([[1, 1, 1, 1], [1, -1, -1, 1],
                  [1, 1, -1, -1], [1, -1, 1, -1]]) / 2
    f = np.diag(w @ one @ w.T)/q
    r = sum(rho[i, i] for i in range(16) if i.bit_count() > 1)
    return dict(p=rho[0, 0], q=q, r=r, F=f.tolist(), delta=1-f @ f)


def branch_check(q, search, readings):
    """Distinguish the rising continuation of Eq. (22) from a mixed-state bound."""
    ex = search["best"]
    rho = ex["w1"]*product13(ex["q1"], ex["r1"]) + (1-ex["w1"])*product13(ex["q2"], ex["r2"])
    mixed = observe13(rho)
    r = ex["r"]
    np.testing.assert_allclose([mixed[k] for k in ("p", "q", "r", "delta")],
                               [1-q-r, q, r, ex["delta"]], rtol=0, atol=1e-12)
    # For equal single-mode amplitudes, pr = 3q²/16. The two r roots
    # have identical conditioned W states. Interpolation leaves Delta zero.
    low, high = sorted(np.roots([1, q-1, 3*q*q/16]).tolist())
    if not low <= r <= high:
        raise ValueError("Example outside the interval spanned by the two roots")
    weight = (high-r)/(high-low)
    flat = observe13(weight*product13(q, low) + (1-weight)*product13(q, high))
    np.testing.assert_allclose([flat[k] for k in ("p", "q", "r", "delta")],
                               [1-q-r, q, r, 0], rtol=0, atol=1e-12)
    return dict(digitized_interval=[min(readings), max(readings)], zero_roots=[low, high],
                variable_q_example=mixed, same_q_weight_low=weight, same_q_example=flat,
                below_hull_in_read_interval=sum(min(readings) <= v["r"] <= max(readings)
                                                for v in search["below_hull_examples"]),
                below_hull_before_zero=sum(v["r"] <= low for v in search["below_hull_examples"]))


def scatter(out, base):
    summary = {}
    for name in ("product", "biseparable"):
        result = json.loads(subprocess.check_output(
            [sys.executable, "-B", str(CONTROL / "scripts" / f"w_scatter_{name}.py")]))
        groups = [fig[k] for fig in result["figures"].values() for k in ("pure", "mixed")]
        if name == "product":
            summary[name] = dict(count=sum(g["stats"]["count"] for g in groups),
                max_q_error=max(g["stats"]["q_error_max"] for g in groups),
                outliers=sum(len(g["out_of_tolerance"]) for g in groups),
                eq13_violations=sum(len(g.get("eq13_qdelta_less_than_sum_wq_delta", [])) for g in groups),
                uncovered=sum(len(g.get("outside_hull_domain", g.get("outside_boundary_domain"))) for g in groups),
                branch_checks={})
            for n, fig in result["figures"].items():
                search = fig["boundary_search"]
                if n in ("5", "6"):
                    xs = [float(r["x"]) for r in base if r["figure"] == n and r["series"] == "pure"]
                    summary[name]["branch_checks"][n] = branch_check(fig["q"], search, xs)
                # Full finite-grid constructions remain available from the standalone script.
                for key in ("below_pure_examples", "below_hull_examples"):
                    search[key] = search[key][:1]
            result["archive"] = "All counts, one largest gap per list. Run w_scatter_product.py for all pairs below the candidates."
        else:
            summary[name] = dict(count=sum(g["count"] for g in groups),
                max_q_error=max(g["max_q_error"] for g in groups),
                theory_checked=sum(g["theory_checked"] for g in groups),
                paper_checked=sum(g["paper_checked"] for g in groups),
                failures=sum(g["failure_count"] for g in groups),
                min_theory_gap=min(g["delta_minus_bound_range"][0] for g in groups),
                min_paper_gap=min(g["delta_minus_paper_range"][0] for g in groups))
        out.with_name(f"scatter_{name}.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    out = parser.parse_args().output
    out.parent.mkdir(parents=True, exist_ok=True)
    base, original = baseline()
    point = next(r for r in base if r["figure"] == "11" and r["series"] == "device/2+2"
                 and float(r["x"]) == .4)
    data = list(scan(base))
    sites = summarize(data)
    report = dict(paper="arXiv:0903.0851v1", paper_reproduced=False, limit=LIMIT,
                  baseline=original, scatter=scatter(out, base), witness=witness(float(point["paper"])),
                  loss_sites=sites, all_within=[k for k, v in sites.items() if v["11"]+v["12"] == 37])
    with out.with_name("loss.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=data[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)
    plot(data, out.with_name("comparison.png"))
    out.write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
