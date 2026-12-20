"""Run the published pre-correction cavity simulator, arXiv:2606.30765v1."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import warnings
from types import SimpleNamespace

import numpy as np

BLOCK = 200
MODELS = ("mlp_sim", "mlp_experimental", "differentiator", "noisy")
GRID = [("detuning", v) for v in range(-105, 106, 10)] + [
    ("photon_number", v) for v in range(1, 82, 4)]
SEED = 260630765
COMMIT = "3a8945ca5f5a372594f2c5f412664e9cde1b9b28"
HERE = Path(__file__).resolve().parents[1]


def tasks():
    # Schedule the nominal detuning first. No adaptive stopping.
    for axis, v in sorted(GRID, key=lambda p: p != ("detuning", 25)):
        for model in MODELS:
            for start in range(0, 4000, BLOCK):
                yield axis, v, model, start
    for model in ("mlp_sim", "differentiator"):
        for start in range(0, 40000, BLOCK):
            yield "force", 0, model, start


def name(key):
    return "_".join(map(str, key))+".npz"


def cached_loader(model):
    # The original SAC.load calls set_random_seed *after* environment
    # construction. Preserve this effect in both author evaluation paths.
    proxy = SimpleNamespace(predict=model.predict)
    def load(*args, **kwargs):
        if getattr(model, "seed", None) is not None:
            np.random.seed(model.seed)
        return proxy
    return load


def setup(root, output):
    global ev, collect, convert, env, draw, policy, dest, atom
    os.chdir(root)
    sys.path.insert(0, str(root))
    from src.evaluation import evaluate_multiprocess as ev, collect_atom_trajectories as collect
    from src.evaluation import convert_trajectories as convert
    from src.rl_env import environment as env
    import torch
    torch.set_num_threads(1)
    warnings.filterwarnings("ignore", message=".*precision lowered.*")
    # The author wraps actor.forward per load. Cache only predict so that
    # wrappers cannot accumulate across episodes. Both paths pass deterministic=True.
    policy = {m: cached_loader(ev.load_policy_model(f"models/{m}.zip"))
              for m in MODELS[:3]}
    draw, dest, atom = env.draw_srs2_noise, output, env.Atom


def one(key):
    axis, value, model, start = key
    path = dest/name(key)
    slug = "mlp_sim" if model == "noisy" else model
    # Avoid deserializing a complete SAC checkpoint for every episode.
    ev.load_policy_model = collect.load_policy_model = policy[slug]
    failed = []
    done = np.zeros(BLOCK, bool)
    if axis == "force":
        points = np.full((BLOCK, 20, 2), np.nan)
    else:
        energies = np.full((BLOCK, 100), np.nan)
        kw = (dict(probe_detuning_input=2*np.pi*value*1e6) if axis == "detuning"
              else dict(photon_number_input=value))
    for j in range(BLOCK):
        i = start+j
        seed = np.random.SeedSequence([SEED, MODELS.index(model),
                                       ("detuning", "photon_number", "force").index(axis),
                                       value+105, i])
        a, b, c = seed.spawn(3)
        np.random.seed(a.generate_state(1)[0])
        rng = np.random.default_rng(b)
        # Author thermal draws use RandomState(None), independently of the
        # process seed. Give that generator a distinct, reproducible seed.
        thermal = c.generate_state(1)[0]
        env.Atom = lambda source, *args, **kw: atom(
            thermal if source is None else source, *args, **kw)
        env.draw_srs2_noise = lambda n, m, h, unused: draw(n, m, h, rng)
        if axis == "force":
            traj = collect.run_episode(slug, 42, i)
            if traj is None:
                raise RuntimeError(f"trajectory error {key} {i}")
            done[j] = traj["trapped"]
            item = convert.convert_trajectory(traj, 20)
            if item:
                pts = [(p["time"], p["max_velocity"]) for p in item["turning_points"]
                       if p["type"] == "position"]
                if pts:
                    points[j, :len(pts)] = pts
        else:
            try:
                r = ev.evaluate_episode(slug, None, i, collect_traces=True,
                                        noisy_measurements=model == "noisy", **kw)
            except (ValueError, FloatingPointError, OverflowError) as exc:
                if model != "noisy":
                    raise
                failed.append((i, str(exc)))
                continue
            done[j] = r["finished"]
            z = r["z_energy_values"]
            if model == "noisy" and not np.isfinite(z).all():
                # Negative Gaussian photon counts can yield NaNs without raising.
                photon = (value if axis == "photon_number" else 33)
                g = np.random.RandomState(a.generate_state(1)[0])
                photon = photon + photon*.25*g.randn()
                if photon < 0:
                    done[j] = False
                    failed.append((i, f"negative photon count {photon!r}"))
                    continue
            if not np.isfinite(z).all() or (done[j] and len(z) != 100):
                raise ValueError((key, i, len(z)))
            energies[j, :len(z)] = z
    tmp = path.with_suffix(".tmp")
    with tmp.open("wb") as f:
        np.savez(f, key=json.dumps(key), failed=json.dumps(failed), done=done,
                 data=points if axis == "force" else energies)
    tmp.replace(path)
    return key


def manifest(root):
    paths = [p for part in ("src", "scripts") for p in (root/part).rglob("*.py")]
    paths += list((root/"models").glob("*.zip")) + [root/"requirements.txt"]
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(paths)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--workers", type=int, default=1)
    args = p.parse_args()
    root, out = args.source.resolve(), args.output.resolve()
    out.mkdir(exist_ok=True, parents=True)
    expected = HERE/"results/peters-v1-20261220/source.json"
    if manifest(root) != json.loads(expected.read_text())["sha256"]:
        raise ValueError("use the unmodified source tree at "+COMMIT)
    meta = json.dumps(dict(seed=SEED, block=BLOCK, commit=COMMIT,
                           script=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()))
    m = out/"manifest.json"
    if m.exists() and m.read_text() != meta:
        raise ValueError("cache mismatch")
    m.write_text(meta)
    jobs = [k for k in tasks() if not (out/name(k)).exists()]
    start = time.monotonic()
    with ProcessPoolExecutor(args.workers, initializer=setup, initargs=(root, out)) as pool:
        for j, key in enumerate(pool.map(one, jobs), 1):
            if j % 10 == 0 or j == len(jobs):
                print(j, len(jobs), key, round(time.monotonic()-start, 1), flush=True)


if __name__ == "__main__":
    main()
