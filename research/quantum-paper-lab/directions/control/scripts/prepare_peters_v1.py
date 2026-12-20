"""Reduce the author CSVs and the independent simulator blocks to portable arrays."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

import sample_peters_v1 as sampler
from sample_peters_v1 import BLOCK, COMMIT, GRID, HERE, MODELS, SEED, name, tasks
from peters_online import require

ROOT = HERE/"results/peters-v1-20261220"
AXES = ("detuning", "photon_number")
FORCE = ("mlp_sim", "differentiator")
COLUMNS = ["fraction_trapped", "se_fraction_trapped", "cooling_timescale",
           "cooling_timescale_err", "20_step_energy", "20_step_energy_err"]


def reference(source, output):
    expected = json.loads((ROOT/"source.json").read_text())["sha256"]
    require(sampler.manifest(source) == expected, "wrong source")
    sys.path.insert(0, str(source/"scripts"))
    from combined_performance_metric_calculator import load_and_process_data
    folder = source/"data/source_data_fig4"
    traces = np.zeros((len(GRID), 3, 100, 3))
    survival = np.zeros((len(GRID), 4, 2))
    official = np.full((len(GRID), 3, 3, 2), np.nan)
    for axis, group in zip(AXES, ("detuning", "photon_count")):
        third = source/f"data/source_data_fig3/experimental_run_{group}_sweep"
        data = load_and_process_data(folder, MODELS[:3], axis)
        for j, model in enumerate((*MODELS, "mlp_sim")):
            suffix = "mlp_sim_noisy" if j == 3 else model
            sweep = (third if j >= 3 else folder/model)/f"{axis}_sweep_results_{suffix}.csv"
            with sweep.open() as f:
                rows = list(csv.DictReader(f))
            keys = [(axis, float(row[axis])) for row in rows]
            require(keys == [key for key in GRID if key[0] == axis], "wrong grid")
            for key, row in zip(keys, rows):
                i = GRID.index(key)
                p = float(row["fraction_completed"])
                se = float(row["se_fraction_completed"])
                np.testing.assert_allclose([4000*p, se], [round(4000*p), np.sqrt(p*(1-p)/4000)],
                                           rtol=0, atol=1e-10)
                if j == 4:
                    np.testing.assert_allclose(survival[i, 0], [p, se], rtol=0, atol=1e-12)
                    continue
                survival[i, j] = p, se
                if j == 3:
                    continue
                path = folder/model/"energy_traces"/f"{axis}_{key[1]}_energy_trace_{model}.csv"
                t = np.loadtxt(path, delimiter=",", skiprows=1)
                np.testing.assert_allclose(t[:, 0], np.arange(100)*27.3, atol=1e-8)
                traces[i, j] = t[:, 1:]
                official[i, j] = data[model].set_index(axis).loc[key[1], COLUMNS].to_numpy(float).reshape(3, 2)
    groups = ("Detuning", "Photon Count", "Combined")
    labels = ("MLP (Sim.)", "MLP (Expt.)", "Differentiator")
    table = np.full((3, 3, 4), np.nan)
    with (source/"outputs/table1.csv").open() as f:
        for g, m, *values in list(csv.reader(f))[1:]:
            table[groups.index(g), labels.index(m)] = values
    require(np.isfinite(table).all(), "missing table entry")
    np.savez_compressed(output/"reference.npz", survival=survival, traces=traces,
                        official=official, table=table)


def read_batch(folder, key):
    with np.load(folder/name(key), allow_pickle=False) as z:
        require(json.loads(str(z["key"])) == list(key), "wrong block identifier")
        done, data, errors = z["done"], z["data"], json.loads(str(z["failed"]))
    force = key[0] == "force"
    require(done.shape == (BLOCK,) and done.dtype == np.bool_, "wrong outcomes")
    expected = (BLOCK, 20, 2) if force else (BLOCK, 100)
    require(data.shape == expected and not np.isinf(data).any(), "bad trace array")
    if force:
        require(np.array_equal(np.isnan(data[:, :, 0]), np.isnan(data[:, :, 1])), "unpaired crossing")
    else:
        require(np.isfinite(data[done]).all(), "truncated success")
    valid = np.isfinite(data)
    require(not (valid[:, 1:] & ~valid[:, :-1]).any(), "non-trailing padding")
    ids = set()
    for episode, message in errors:
        j = episode-key[-1]
        require(key[2] == "noisy" and 0 <= j < BLOCK and j not in ids, "unexpected error")
        require(not done[j] and not valid[j].any() and message, "bad failure record")
        ids.add(j)
    return done, data, errors


def aggregate(x):
    """Episode-level mean and population SEM at each time, before attrition."""
    good = np.isfinite(x) & (x > 0)
    n = good.sum(axis=0)
    x = np.where(good, x, 0.)
    mu = x.sum(axis=0)/n.clip(min=1)
    var = ((x*x).sum(axis=0)/n.clip(min=1)-mu*mu).clip(min=0.)
    return np.stack([mu, np.sqrt(var/n.clip(min=1)), n], axis=-1)


def force_pairs(points):
    dt, dv = (points[:, 2:]-points[:, :-2]).transpose(2, 0, 1)
    mask = np.isfinite(dt) & (dt != 0)
    velocity = (points[:, 2:, 1]+points[:, :-2, 1])/2
    return velocity[mask], dv[mask]/dt[mask]


def force_summary(samples, bounds):
    curves, hist, shared, stats = [], [], [], []
    common = [min(v.min() for v, _ in samples), max(v.max() for v, _ in samples)]
    for (v, f), limits in zip(samples, bounds):
        edges = np.linspace(v.min(), v.max(), 50)
        bins = np.digitize(v, edges)
        rows = [(x, f[bins == j].mean(), (bins == j).sum())
                for j, x in enumerate((edges[1:]+edges[:-1])/2, 1) if (bins == j).any()]
        curve = np.full((49, 3), np.nan)
        curve[:len(rows)] = rows
        curves.append(curve)
        for target, span in [(hist, limits), (shared, common)]:
            target.append(np.histogram2d(v, f, bins=50, range=[span, [-450, 450]])[0])
        stats.append([len(v), v.min(), v.max(), (bins == 50).sum()])
    return dict(curves=curves, hist=hist, shared=shared, force_stats=stats)


def local(folder, output):
    manifest = json.loads((folder/"manifest.json").read_text())
    digest = hashlib.sha256(Path(sampler.__file__).read_bytes()).hexdigest()
    require(manifest == dict(script=digest, seed=SEED, block=BLOCK, commit=COMMIT), "cache mismatch")
    jobs = list(tasks())
    require(len(set(jobs)) == len(jobs) == 3840, "wrong plan")
    require({p.name for p in folder.glob("*.npz")} == set(map(name, jobs)), "incomplete or extra batch")
    traces = np.zeros((len(GRID), 4, 100, 3))
    survival = np.zeros((len(GRID), 4, 2))
    force, trapped, failures = [], [], []
    for axis, value in GRID+[("force", 0)]:
        count = 40000 if axis == "force" else 4000
        for j, model in enumerate(FORCE if axis == "force" else MODELS):
            rows = [read_batch(folder, (axis, value, model, start)) for start in range(0, count, BLOCK)]
            done, data, errors = zip(*rows)
            x = np.concatenate(data)
            for part in errors:
                failures.extend([axis, value, i, message] for i, message in part)
            if axis == "force":
                force.append(force_pairs(x))
                trapped.append(int(np.sum(done)))
            else:
                i = GRID.index((axis, value))
                p = np.mean(done)
                survival[i, j] = p, np.sqrt(p*(1-p)/count)
                traces[i, j] = aggregate(x)
    with np.load(output/"paper.npz") as pdf:
        stats = force_summary(force, pdf["bounds"])
    np.savez_compressed(output/"local.npz", survival=survival, traces=traces, trapped=trapped, **stats)
    (output/"sampling.json").write_text(json.dumps(dict(**manifest, blocks=len(jobs),
        episodes=BLOCK*len(jobs), failures=failures), indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--batches", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    if args.source:
        reference(args.source.resolve(), args.output)
    if args.batches:
        local(args.batches, args.output)
    if not (args.batches or args.source):
        parser.error("supply --source or --batches")
