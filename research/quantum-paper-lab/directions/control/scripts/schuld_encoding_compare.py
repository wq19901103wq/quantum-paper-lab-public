"""Match v2 vector panels to the fixed runs. Only derived summaries are exported."""
import argparse
from hashlib import sha256
import json
from itertools import product
from pathlib import Path
import numpy as np
import pymupdf

from schuld_encoding import F3, F4, OUT, ROWS, save, target

HASHES = {
    "fitting_L1": "fa880bbcfc03fe115479d5f01d13cb0a36af98c7eb10e14f91ee897d1235bea1",
    "L1-to-L5": "b6f444aa3e9cc9af9c910418a3262892d44a8cc403e583d4a8241ff6fd58910a",
    "coeffs": "da87ce3b3a4036d4fca8515d4a6c4de357c38f7d581cec2551ba6c217e6317ba",
}
# Cell 33, recorded half MSE every ten updates.
DEMO = [0.04735694890119539, 0.04193426710325411, 0.005607479361325099,
        0.004608455923986264, 0.0016064517040624462, 0.00026294046873734974]


def drawing(folder, name):
    pdf = (folder / (name+".pdf")).read_bytes()
    if sha256(pdf).hexdigest() != HASHES[name]:
        raise ValueError(f"Unexpected source figure: {name}")
    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        return doc[0].get_drawings()


def line(d, index):
    segments = d[index]["items"]
    assert all(p[0] == "l" for p in segments)
    return np.array([segments[0][1]] + [p[2] for p in segments]).T


def markers(d, start, count):
    dots = d[start:start+count]
    assert len(dots) == count and all(p["type"] == "fs" and len(p["items"]) == 8
                                      and p["fill"] == (1, 1, 1) for p in dots)
    return np.array([(p["rect"].tl+p["rect"].br)*0.5 for p in dots]).T


def reference(folder):
    # marker start, prediction, upper and lower borders, loss, 0 and 0.2 ticks
    d = drawing(folder, "fitting_L1")
    for panel, ids in zip(F3+F4, [
        (52, 102, 106, 105, 252, 250, 251), (139, 189, 138, 137, 228, 237, 238),
        (303, 353, 296, 295, 222, 212, 219), (500, 571, 499, 498),
        (124, 575, 123, 122), (306, 577, 305, 304), (214, 478, 213, 212),
        (396, 587, 395, 394)
    ], strict=True):
        if panel == "S1":
            d = drawing(folder, "L1-to-L5")
        start, fit, top, bottom, *ticks = ids
        x, y = markers(d, start, 50 if panel in F3 else 70)
        u, v = line(d, fit)
        for axis in (x, u):
            assert len(axis) == len(x) and max(abs(axis-np.linspace(axis[0], axis[-1], len(x)))) < .02
        a, b = d[top]["rect"].y0, d[bottom]["rect"].y0
        loss = None
        if ticks:
            trace, zero, two = ticks
            step, value = line(d, trace)
            # One nearly collinear vertex is absent from the top row.
            idx = np.rint(100*(step-step[0])/(step[-1]-step[0])).astype(int)
            assert set(np.diff(idx)) <= {1, 2}
            z, t = d[zero]["rect"].y0, d[two]["rect"].y0
            loss = np.interp(np.arange(101), idx, .2*(z-value)/(z-t))
        yield panel, 1-2*(y-a)/(b-a), 1-2*(v-a)/(b-a), loss


def coefficients(folder):
    d = drawing(folder, "coeffs")
    rows = []
    for start in (2555, 35, 665, 1295, 1925):
        columns = []
        for i in range(start, start+630, 105):
            frame = d[i]["rect"]
            x, y = markers(d, i+1, 100)
            columns.append(2*(x-frame.x0)/frame.width-1 + 1j*(1-2*(y-frame.y0)/frame.height))
        rows.append(np.stack(columns, axis=1))
    return np.array(rows)


def distributions(c, tol):
    def between(a, b):
        return np.mean(abs(a[:, None, :]-b[None, :, :]))

    def energy(a, b):
        return 2*between(a, b)-between(a, a)-between(b, b)

    a, b, u, v = c[1:]
    return dict(support={label: np.flatnonzero(abs(row).max(axis=0) > tol).tolist()
                         for label, row in zip(ROWS, c)},
                variance=np.var(c, axis=1).tolist(),
                template=(energy(a, u)+energy(b, v))/2, depth=(energy(a, b)+energy(u, v))/2)


def construction(m):
    """Two input registers, m Pauli-Z/2 generators per feature in the eigenbasis."""
    eig = [m/2-i.bit_count() for i in range(2**m)]
    h = np.array(list(product(eig, repeat=2)))
    dim = len(h)
    observable = np.zeros((dim, dim), complex)
    x = np.random.default_rng(42).uniform(0, 2*np.pi, (101, 2))
    y = np.zeros(len(x), complex)
    for a, b in product(range(-m, m+1), repeat=2):
        freq = np.array([a, b])
        c = (1+1j*(a+2*b))/(1+a*a+b*b)
        y += c*np.exp(1j*(x@freq))
        # Construct only one of ±n, then impose the Hermitian symmetry.
        if (a, b) >= (0, 0):
            j, k = np.argwhere(np.all(h[:, None]-h[None, :] == freq, axis=2))[0]
            observable[j, k], observable[k, j] = dim*c, dim*c.conjugate()
    state = np.exp(-1j*(x@h.T))/np.sqrt(dim)
    prediction = np.einsum("bi,ij,bj->b", state.conj(), observable, state)
    return dict(m=m, dimension=dim, frequencies=int(np.count_nonzero(observable)),
                max_error=max(abs(y-prediction)))


def load(out, name):
    return np.genfromtxt(out / (name+".csv"), names=True, delimiter=",", dtype=None, encoding="utf8")


def compare(folder, out):
    loss, curves, trains, points = [load(out, name) for name in ("loss", "curves", "training", "samples")]
    demos = {}
    for arm in ("demo11", "demo40"):
        values = loss[loss["arm"] == arm]["half_mse"][10::10]
        demos[arm] = dict(values=values.tolist(), max_delta=max(abs(values-DEMO)))
    panels, errors = {}, []
    for panel, dots, fit, trace in reference(folder):
        def select(table):
            return table[(table["panel"] == panel) & (table["arm"] == "main")]

        runs = select(trains)
        x, y, prediction = (select(curves)[col].reshape(5, -1) for col in ("x", "target", "prediction"))
        assert np.array_equal(runs["seed"], np.arange(42, 47))
        assert np.allclose(x, np.linspace(-6, 6, len(dots)))
        rmse = np.sqrt(np.mean((fit-dots)**2))
        med = np.median(runs["rmse"])
        stats = dict(n=len(dots), line_vs_formula_rmse=np.sqrt(np.mean((fit-y[0])**2)),
                     target_max=max(abs(dots-y[0])), paper_rmse=rmse, median=med,
                     delta=med-rmse, hits=int(sum(runs["rmse"] <= .05)),
                     min_top=min(runs["last_harmonic"]), leakage=max(runs["above_band"]))
        if trace is not None:
            local = select(loss)["mse"].reshape(5, 101)
            stats.update(paper_end=trace[-1], median_mse=np.median(local[:, -1]),
                         median_half=np.median(local[:, -1])/2,
                         trace_mae=np.mean(abs(np.median(local, axis=0)-trace)),
                         half_trace_mae=np.mean(abs(np.median(local, axis=0)/2-trace)))
        else:
            stats["target_candidates"] = {f"{f}x_{s:+}sin": max(abs(target(x[0], 5, f, s)-dots))
                                          for f, s in product((1, 2), (-1, 1))}
            alt = trains[(trains["arm"] == "caption") & (trains["panel"] == panel)]
            stats.update(caption_median=np.median(alt["rmse"]), caption_floor=alt["lower_bound"][0])
        for j, seed in enumerate(runs["seed"]):
            errors.append((panel, seed, np.mean(abs(prediction[j]-fit)), max(abs(prediction[j]-fit))))
        panels[panel] = stats
    save(out/"fit_differences.csv", "panel seed mae_vs_line max_vs_line", errors)
    c = (points["real"]+1j*points["imag"]).reshape(5, 100, 6)
    return dict(panels=panels, example=demos, original=distributions(coefficients(folder), .001),
                sampled=distributions(c, 1e-10), grid_error=max(points["grid_error"]),
                above_four=max(points["above_four"]), appendix=[construction(m) for m in range(1, 4)])


def extension(out):
    rows = load(out, "seeds")
    stats = {}
    for arm, panel in product(("main", "modern"), ("S5", "P5")):
        data = rows[(rows["arm"] == arm) & (rows["panel"] == panel)]
        assert np.array_equal(data["seed"], np.arange(47, 147))
        stats[arm+"_"+panel] = dict(median=np.median(data["rmse200"]),
                                    step60=int(sum(data["rmse60"] <= .05)),
                                    terminal=int(sum(data["rmse200"] <= .05)),
                                    ever=int(sum(data["first_hit"] >= 0)))
    return rows, stats


if __name__ == "__main__":
    import os
    from schuld_encoding import fit, sample
    from schuld_encoding_seeds import sweep
    from schuld_encoding_plot import plot

    parser = argparse.ArgumentParser()
    parser.add_argument("--figs", type=Path, default=os.environ.get("SCHULD_FIGS"))
    parser.add_argument("--output", type=Path, default=OUT / "metrics.json")
    parser.add_argument("--workers", type=int, default=5)
    parser.add_argument("--summarize", action="store_true", help="reuse existing training and sampling CSVs")
    args = parser.parse_args()
    if args.figs is None:
        parser.error("provide the v2 source directory with --figs or SCHULD_FIGS")
    out = args.output.parent
    if not args.summarize:
        for name in HASHES:
            drawing(args.figs, name)
        out.mkdir(parents=True, exist_ok=True)
        fit(out, args.workers)
        sample(out)
        sweep(out, args.workers)
    metrics = compare(args.figs, out)
    seeds, metrics["extension"] = extension(out)
    plot(out, load(out, "curves"), seeds, metrics["panels"])
    args.output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+"\n")
