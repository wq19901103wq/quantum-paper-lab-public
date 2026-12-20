"""Hold-out inference and posterior calculation. Run 'author' then 'fresh'."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import torch

from ensemble_author_posterior import posterior, overlap
from ensemble_author_uncertainty import calibration
from ensemble_selection_train import data as split_data, base, histogram_forward, KERNEL, NOISE, ROOT, SEEDS, verify
from ensemble_two_parameter import save_json

GRID = np.linspace(-2, 5.5, 1000)


def read(path):
    return json.loads(path.read_text())


def inputs():
    record = read(ROOT.parent/"ensemble-author-test-20261102/run.json")
    command = record["command"]
    files = {}
    for key, digest in record["input_hashes"].items():
        path = Path(command[command.index("--"+key)+1])
        if base.sha(path) != digest:
            raise ValueError(path)
        files[key] = path
    x, y = np.load(files["data"]), np.load(files["labels"])
    assert x.shape == (40, 10000, 48)
    np.testing.assert_allclose(y, np.linspace(0, 2.1, 40), atol=1e-14, rtol=0)
    return x, y, files


def duplicates(x):
    # Test for exact duplicates of all 48 intervals after casting to network precision.
    def rows(a):
        return {sha256(row).digest() for row in np.ascontiguousarray(a, dtype="<f4").reshape(-1, 48)}
    a, b = [rows(np.load(base.DATA/f"{s}_data_1D.npy")) for s in ("train", "val")]
    c = rows(x)
    return dict(unique=[len(a), len(b), len(c)], train_val=len(a & b),
                train_test=len(a & c), val_test=len(b & c))


def bayesian(x, y, idx, work):
    from ml import bayes
    crb, densities = [], []
    for batch, delta, indices in zip(x, y, idx):
        def logp(d):
            return np.log(bayes.compute_waiting_time(batch, 1., d)).sum(axis=1)
        score = (logp(delta+.001)-logp(delta))/.001
        crb.append(1/np.sqrt(np.mean(score**2)))
        densities.append(np.vstack([posterior(bayes, batch[part], GRID) for part in np.split(indices, 8)]))
    with np.load(ROOT.parent/"ensemble-author-crb-20261102/curves.npz") as old:
        np.testing.assert_allclose(crb, old["unbiased_std_bound"], rtol=1e-10)
    np.save(work/"posterior.npy", densities)
    return crb


def mixture(components):
    mu, var = components.astype(float).transpose(2, 0, 1)
    assert np.all(var > 0)
    sd = np.sqrt(var[:, :, None])
    z = (GRID-mu[:, :, None])/sd
    return (np.exp(-.5*z*z)/(np.sqrt(2*np.pi)*sd)).mean(axis=1)


def networks(folder, selection):
    winner = selection["winner"]
    trial = selection["trials"][winner]
    selected = [(f"trial-{winner:02}", trial)]
    if len(selection["members"]) == 10:
        selected.extend((f"member-{i:02}", m) for i, m in enumerate(selection["members"]))
    result = []
    for name, info in selected:
        path = folder/(name+".pt")
        if base.sha(path) != info["weights_sha256"]:
            raise ValueError(path)
        model = base.network(info["params"], name.startswith("member"))
        model.load_state_dict(torch.load(path, weights_only=True, map_location="cpu"))
        result.append(model.eval())
    return result


@torch.inference_mode()
def predict(nets, x, y, kernel, idx, density):
    probe = torch.tensor(x[:, :6].reshape(-1, 48), dtype=torch.float32)
    errors = []
    for net in nets:
        native = net(probe)
        layer = net.hidden_layers[0]
        original = layer.forward
        layer.forward = histogram_forward(layer, kernel)
        errors.append((net(probe)-native).abs().max().item())
        if errors[-1] >= 2e-5:
            layer.forward = original
    assert len(errors) in (1, 11) and np.isfinite(errors).all(), errors
    stats = dict(forward_errors=errors)
    predictions, variances, overlaps = [], [], []
    for k, batch in enumerate(x):
        samples = torch.tensor(batch, dtype=torch.float32)
        single = torch.cat([nets[0](b) for b in samples.split(512)])[:, 0]
        if len(nets) == 1:
            predictions.append(single[None].numpy())
            continue
        outputs = torch.stack([torch.cat([m(b) for b in samples.split(512)]) for m in nets[1:]])
        mu, var = outputs.unbind(dim=2)
        mean = mu.mean(dim=0)
        predictions.append(torch.stack([single, mean]).numpy())
        if density is not None:
            variances.append(((var+mu.square()).mean(dim=0)-mean.square()).numpy())
            components = outputs[:, idx[k]].transpose(0, 1).numpy()
            overlaps.append(overlap(density[k], mixture(components)))
    estimates = np.stack(predictions, axis=1)
    for name, z in zip(("single", "ensemble"), estimates):
        residual = z.astype(float)-y[:, None]
        stats[name+"_bias"] = residual.mean(1)
        stats[name+"_variance"] = residual.var(1)
        stats[name+"_rmse"] = np.sqrt(np.mean(residual**2, axis=1)+1e-8)
    if density is not None:
        result = calibration(estimates[1], np.stack(variances), y)
        stats["counts"] = np.rint(np.array(result["empirical_cdf"])*10000).astype(int)
        stats["overlap"] = np.array(overlaps).reshape(40, 2, 100)
    assert all(np.isfinite(v).all() for v in stats.values())
    return stats


def selection(folder):
    path = folder/"selection.json"
    if path.exists() or (folder/"retry.json").exists():
        return read(path if path.exists() else folder/"retry.json")
    # This group could not finish, even with the original layer. Record the
    # failed member separately; its nine peers never form a test ensemble.
    if folder.name != "feature-260122":
        raise FileNotFoundError(path)
    logs = (folder.parent/"train.log").read_text(), (folder.parent/"retry.log").read_text()
    assert "feature-260122/member-09.pt'), 15, nan)" in logs[0]
    assert "('nonfinite native retry', 12)" in logs[1]
    trace = [float(line.split()[2]) for line in logs[1].splitlines() if line.startswith("feature ")]
    assert len(trace) == 12 and np.isnan(trace[-1]) and np.isfinite(trace[:-1]).all()
    trials = [read(folder/f"trial-{i:02}.json") for i in range(20)]
    valid = [i for i,t in enumerate(trials) if t["stop"] != "pruned"]
    winner = min(valid, key=lambda i: trials[i]["validation_rmse"][-1])
    members = [read(folder/f"member-{j:02}.json") for j in range(9)]
    assert winner == 17 and trials[winner]["params"]["batch_size"] == 512
    return dict(condition="feature", seed=260122, trials=trials, winner=winner, members=members,
                failed_attempt=dict(index=9, seed=260122109, epoch=15, validation="nan", updates=15*63,
                                    native_epoch=12, native_updates=12*63, native_validation="nan",
                                    native_history_before_failure=trace[:-1]))


@torch.inference_mode()
def diagnose(work, condition, seed):
    from ml.loss import RMSELoss
    x, y = split_data(condition, "val")
    records = []
    for j, info in enumerate(selection(work/f"{condition}-{seed}")["members"]):
        f = work/f"{condition}-{seed}"/f"member-{j:02}.pt"
        assert info["weights_sha256"] == base.sha(f)
        model = base.network(info["params"], True)
        model.load_state_dict(torch.load(f, map_location="cpu", weights_only=True))
        model.eval()
        z = torch.cat([model(b)[:, :1] for b in x.split(128)])
        value = RMSELoss()(z, y).item()
        row = dict(member=j, native_rmse=value, logged_rmse=info["validation_rmse"][-1],
                   mean_range=[z.min().item(), z.max().item()],
                   width=model.hidden_layers[0].log_sigma.exp().item())
        records.append(row)
        print(row, flush=True)
    return records


def main(mode, work, output):
    if mode == "fresh":
        # Freeze all nine selections before starting the new models' evaluation.
        selections = {f"{c}-{s}": selection(work/f"{c}-{s}") for c in NOISE for s in SEEDS}
    verify()
    manifest = read(work/"manifest.json")
    assert manifest["inputs"] == base.sha(ROOT/"source.json")
    assert manifest["kernel"] == base.sha(KERNEL)
    assert manifest["trainer"] == base.sha(Path(__file__).with_name("ensemble_selection_train.py"))
    base.setup_worker()
    base.CACHE = work
    kernel = base.load_kernel()
    if mode == "diagnose":
        return save_json(output/"native-validation.json", {
            "clean-260121": diagnose(work, "clean", 260121),
            "feature-260122": diagnose(work, "feature", 260122)})
    x, y, files = inputs()
    rng = np.random.default_rng(20261221)
    idx = np.stack([np.r_[0:100, rng.choice(10000, 100, replace=False)] for _ in y])
    output.mkdir(exist_ok=True, parents=True)
    if mode == "author":
        counts = duplicates(x)
        print("48-interval overlaps:", counts, flush=True)
        crb = bayesian(x, y, idx, work)
        # The two original MLflow artifacts have been matched to the pinned hashes.
        single, ensemble = [torch.load(files[k], map_location="cpu", weights_only=False).eval()
                            for k in ("single", "ensemble")]
        stats = predict([single, *ensemble.models], x, y, kernel, idx, np.load(work/"posterior.npy"))
        np.savez_compressed(output/"author.npz", delta=y, crb=crb, indices=idx, **stats)
        save_json(output/"splits.json", dict(float32_rows=counts, posterior_sha256=base.sha(work/"posterior.npy")))
        print("author", stats["single_rmse"].mean(), stats["ensemble_rmse"].mean(), flush=True)
    else:
        assert read(output/"splits.json")["posterior_sha256"] == base.sha(work/"posterior.npy")
        np.testing.assert_array_equal(np.load(output/"author.npz")["indices"], idx)
        density = np.load(work/"posterior.npy")
        save_json(output/"search.json", dict(manifest=manifest, studies=selections))
        for c in NOISE:
            data = base.noisy_array(x, .76, 42, True) if c == "feature" else x
            for seed in SEEDS:
                name = f"{c}-{seed}"
                nets = networks(work/name, selections[name])
                stats = predict(nets, data, y, kernel, idx, density if c == "clean" else None)
                np.savez_compressed(output/(name+".npz"), **stats)
                print(name, stats["single_rmse"].mean(),
                      stats["ensemble_rmse"].mean() if "ensemble_rmse" in stats else "failed", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["author", "fresh", "diagnose"])
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    main(args.mode, args.work.resolve(), args.output)
