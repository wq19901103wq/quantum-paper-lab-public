"""Rebuild ad938ca Fig. 4 from published evaluation records, without the trainer."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import zlib

import numpy as np

ROOT = Path(__file__).resolve().parents[1] / "results"
FROZEN = ROOT / "cavity-full-20261102"
TRAIN = ROOT / "peters-sac-20261212"
HOT = "hot_delta12p5"
FAMILIES = ("mlp", "mlp_large", "affine")
SEEDS = (11, 22, 33, 44, 55)
TIME = np.arange(100) * 273 / 10000
DRAWS = 2000


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def require(ok, name):
    if not ok:
        raise ValueError(name)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def selection(log, name, family):
    values = np.asarray(log["validation_mean_rewards"], dtype=float)
    require(values.shape == (10,) and np.isfinite(values).all(), name)
    step = 100000 * (1 + int(values.argmax()))
    require(log["policy"] == name and log["training_steps"] == 1021952
            and log["updates"] == (506880 if family == "mlp_large" else 126720)
            and log["test_episodes"] == 1000 and log["selected_step"] == step
            and log["mean_validation_reward"] == values.max(), name)
    return step


def record(folder, name, expected):
    path = folder / "evaluations" / (name + ".npz")
    require(digest(path) == expected, name)
    with np.load(path, allow_pickle=False) as data:
        require(data["noise_model"].item() == "domokos-corrected-v5", name)
        # Preserve the shared column order used by the original resampling.
        np.testing.assert_array_equal(data["seeds"], np.arange(3000000, 3001000))
        keep, energy, curve = data["retained"], data["energy20"], data["curve_mean"]
        require(keep.dtype == bool and keep.shape == energy.shape == (1000,)
                and keep.sum() == data["curve_n"].item() > 0
                and curve.shape == (100,) and np.isfinite(curve).all()
                and np.isfinite(energy[keep]).all(), name)
        np.testing.assert_allclose(curve[20], energy[keep].mean(), atol=1e-10, rtol=0)
        return keep, np.where(keep, energy, np.nan), curve, data["curve_m2"]


def pdf_curves(path):
    """Only the pinned Matplotlib PDF. First three strokes follow the SAC legend."""
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() in (
        "63dc679a9736b799193eb13a8f08073df3f6db99439548883bbd3c2387eac435",
        "98c63229dda5f19bdb37b1ae826d23f89cc37576942ef1d8d5149a4f2fac6bcb"),
        "unexpected Fig4 PDF")
    page = zlib.decompress(raw.split(b"stream\n", 1)[1])
    require(hashlib.sha256(page).hexdigest() ==
            "076e87e2e8f905eb68b5faac33c7e8c8b50cfb2b53614c7219d04d1828510f2a",
            "unexpected Fig4 drawing commands")
    paths = re.findall(rb"(?m)^[\d.]+ [\d.]+ m\n(?:[\d.]+ [\d.]+ l\n){99}\nS", page)
    bands = re.findall(rb"(?m)^[\d.]+ [\d.]+ m\n(?:[\d.]+ [\d.]+ l\n){201}h", page)
    require(len(paths) == len(bands) == 7, "Fig4c line count")
    result = {}
    for family, stroke, band in zip(FAMILIES, paths, bands):
        x, y = np.array([line.split()[:2] for line in stroke.splitlines()[:100]], float).T
        # Tick label origins at 0 and 2.5 ms, 0 and 500 uK (constant text offset).
        t = (x - 38.499375) * 2.5 / (229.3942135431 - 32.874375)
        np.testing.assert_allclose(t, TIME, atol=7e-9, rtol=0)
        scale = 500 / (156.1399470531 - 22.393125)
        # Polygon starts at upper left, follows lower edge, then returns along upper.
        edge = np.array([line.split()[1] for line in band.splitlines()[:202]], float)
        result[family] = (y - 25.518125) * scale, (edge[201:101:-1] - edge[1:101]) * scale / 2
    return result


def source_curves(pdf, output):
    """Use the recorded vector coordinates offline or extract them from the figure."""
    if pdf is not None:
        points = pdf_curves(pdf)
        output.parent.mkdir(exist_ok=True, parents=True)
        with output.with_name("fig4c.csv").open("w", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(("family", "time_ms", "energy_uK", "sem_uK"))
            for family, (energy, sem) in points.items():
                writer.writerows(zip([family]*len(TIME), TIME, energy, sem))
        return points
    with (ROOT / "peters-selection-20261219/fig4c.csv").open() as stream:
        records = list(csv.DictReader(stream))
    require(len(records) == 300, "Fig4c record count")
    result = {}
    for family in FAMILIES:
        rows = [r for r in records if r["family"] == family]
        np.testing.assert_array_equal([float(r["time_ms"]) for r in rows], TIME)
        result[family] = tuple(np.array([float(r[k]) for r in rows]) for k in ("energy_uK", "sem_uK"))
    return result


def rng():
    return np.random.Generator(np.random.PCG64(4026))


def compare(a, b, width):
    error = b - a
    ulp = np.spacing(np.maximum(np.abs(a), np.abs(b)))
    return dict(author=float(a), trained=float(b), delta=float(error), tolerance=float(width),
                passed=bool(abs(error) <= width + ulp))


def bars(keep, energy):
    # Axes are side, training seed, test seed. Share draws across both metrics.
    gen = rng()
    differences = np.empty((DRAWS, 2))
    for i in range(DRAWS):
        rows = gen.integers(5, size=(5, 1))
        cols = gen.integers(1000, size=1000)
        means = np.nanmean(energy[:, rows, cols], axis=2).mean(axis=1)
        rates = keep[:, rows, cols].mean(axis=(1, 2)) * 100
        differences[i] = means[1] - means[0], rates[1] - rates[0]
    widths = 1.96 * differences.std(axis=0)
    return dict(energy=compare(*np.nanmean(energy, axis=2).mean(axis=1), widths[0]),
                retention=compare(*(keep.mean(axis=(1, 2)) * 100), widths[1]))


def pool(counts, means):
    return (counts[..., None] * means).sum(axis=-2) / counts.sum(axis=-1)[..., None]


def curve(counts, means, m2, source):
    pdf, pdf_sem = source
    averaged = pool(counts, means)
    a, b = averaged
    total = counts.sum(axis=1)[:, None]
    ss = (m2 + counts[..., None] * (means - averaged[:, None, :])**2).sum(axis=1)
    se_a, se_b = np.sqrt(ss / total / (total - 1))
    np.testing.assert_allclose(se_a, pdf_sem, rtol=0, atol=2e-6)
    np.testing.assert_allclose(a, pdf, rtol=0, atol=2e-6)
    rows = rng().integers(5, size=(DRAWS, 5))
    left, right = pool(counts[:, rows], means[:, rows])
    samples = right - left
    sd = samples.std(axis=0)
    residual = np.abs(samples - (b - a))
    spacing = np.spacing(np.maximum(np.abs(a), np.abs(b)))
    z = np.divide(residual, sd, out=np.zeros_like(samples), where=sd > spacing)
    critical = float(np.quantile(z.max(axis=1), .95))
    points = [dict(time_ms=float(t), pdf_uK=float(y), author_sem=float(sa),
                   trained_sem=float(sb), **compare(u, v, w))
              for t, y, u, v, w, sa, sb in zip(TIME, pdf, a, b, sd * critical, se_a, se_b)]
    failures = [p["time_ms"] for p in points if not p["passed"]]
    return dict(points=points, critical=critical, passed=not failures,
                outside_band_times_ms=failures, max_pdf_diff=float(np.max(abs(a - pdf))))


def rebuild(pdf_path=None, output=None):
    source = read(FROZEN / "AuthorFig4.json")
    frozen = read(FROZEN / "Fig4.json")
    archive = read(FROZEN / "array-comparison.json")
    require(archive["all_arrays_equal_with_nan"] and
            archive["source_commit"] == "ad938ca8c7643891f7e21e0e93caba17471b89c9", "archive")
    hashes = {r["id"]: r["sha256"] for r in archive["records"]}
    logs = read(TRAIN / "metrics.json")["seeds"]
    run = read(TRAIN / "run.json")
    require(len(logs) == 30 and digest(TRAIN / "protocol.json") == run["protocol_sha256"]
            and run["training_steps_completed_seeds"] == 30658560
            and run["gradient_updates_completed_seeds"] == 7603200
            and run["new_test_episodes"] == 30000, "training run")
    pdf = source_curves(pdf_path, output)
    groups, curves, selected, hot = {}, {}, {}, {}
    for scenario in ("nominal", HOT):
        for family in FAMILIES:
            pairs = []
            for seed in SEEDS:
                name = f"{family}_{seed}_{scenario}"
                log = logs[name]
                step = selection(log, name, family)
                a = record(FROZEN, name, hashes[name])
                b = record(TRAIN, name, log["evaluation_sha256"])
                require(b[0].sum() == log["survived"], name)
                np.testing.assert_allclose(np.nanmean(b[1]), log["survivor_energy_546us_uK"],
                                           atol=1e-10, rtol=0)
                runner_up, best = sorted(log["validation_mean_rewards"])[-2:]
                selected[name] = dict(step=step, validation_gap=best - runner_up,
                                      author=int(a[0].sum()), trained=int(b[0].sum()),
                                      both=int((a[0] & b[0]).sum()),
                                      actor_equal_recorded=log["actor_tensors_identical"])
                pairs.append((a, b))
            keep, energy, means, m2 = (np.array([[pair[s][i] for pair in pairs] for s in range(2)])
                                   for i in range(4))
            group = groups[f"{scenario}/{family}"] = bars(keep, energy)
            for metric, item in group.items():
                np.testing.assert_allclose(item["author"], source[scenario][family][metric]["mean"],
                                           rtol=0, atol=1e-11)
            if scenario == HOT:
                curves[family] = curve(keep.sum(axis=2), means, m2, pdf[family])
                hot[family] = group["energy"]["trained"]

    for family in ("differentiator", "kalman", "particle"):
        suffixes = [f"_rng{i}1026" for i in range(4, 9)] if family == "particle" else [""]
        names = [family + "_" + HOT + suffix for suffix in suffixes]
        hot[family] = float(np.mean([np.nanmean(record(FROZEN, n, hashes[n])[1]) for n in names]))
        np.testing.assert_allclose(hot[family], frozen[HOT][family]["energy"]["mean"],
                                   rtol=0, atol=1e-11)
    original = {k: source[HOT][k]["energy"]["mean"] for k in hot}
    winner = all(hot["mlp_large"] < hot[k] for k in hot if k != "mlp_large")
    ranking = [dict(family=k, author=original[k], trained=hot[k], delta=hot[k]-original[k],
                    author_rank=sorted(original, key=original.get).index(k)+1, trained_rank=i)
               for i, k in enumerate(sorted(hot, key=hot.get), 1)]
    passed = (winner and all(m["passed"] for g in groups.values() for m in g.values())
              and all(c["passed"] for c in curves.values()))
    return dict(draws=DRAWS, generator="PCG64", bootstrap_seed=4026,
                bars=groups, hot_curves=curves, ranking=ranking, winner_passed=winner,
                selection=selected, passed=passed)


def write(result, output):
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf8")
    with output.with_name("comparison.csv").open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["scenario", "family", "metric", "time_ms",
                                "author", "trained", "delta", "tolerance", "passed", "pdf_uK",
                                "author_sem", "trained_sem", "author_rank", "trained_rank"], lineterminator="\n")
        writer.writeheader()
        for key, group in result["bars"].items():
            scenario, family = key.split("/")
            for metric, item in group.items():
                writer.writerow(dict(scenario=scenario, family=family, metric=metric, **item))
        for family, series in result["hot_curves"].items():
            for point in series["points"]:
                writer.writerow(dict(scenario=HOT, family=family, metric="curve", **point))
        for row in result["ranking"]:
            writer.writerow(dict(scenario=HOT, metric="winner_energy", time_ms=.546,
                                 passed=result["winner_passed"], **row))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--pdf", type=Path, help="Extract curve coordinates from ad938ca outputs/Fig4.pdf")
    args = parser.parse_args()
    result = rebuild(args.pdf, args.output)
    write(result, args.output)
    print("passed" if result["passed"] else "outside_tolerance")
