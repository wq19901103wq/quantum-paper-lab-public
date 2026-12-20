"""Paired controls for the Peters v1 simulator adapter. Do not add to production counts."""
import argparse
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from sample_peters_v1 import cached_loader, MODELS, SEED, manifest, HERE


def check(root):
    expected = HERE/"results/peters-v1-20261220/source.json"
    if manifest(root) != json.loads(expected.read_text())["sha256"]:
        raise ValueError("unexpected simulator")
    os.chdir(root)
    sys.path.insert(0, str(root))
    from src.rl_env import environment as env
    from src.evaluation import evaluate_multiprocess as ev
    from src.evaluation import collect_atom_trajectories as collect
    from src.evaluation.convert_trajectories import convert_trajectory
    draw = env.draw_srs2_noise
    atom = env.Atom
    result = {}
    for j, label in enumerate(MODELS):
        model = "mlp_sim" if label == "noisy" else label
        path = f"models/{model}.zip"
        policy = ev.load_policy_model(path)
        for mode in (["sweep", "force"] if model == label and j in (0, 2) else ["sweep"]):
            comparisons = []
            for seed in range(3):
                def run(cached, reset=True):
                    np.random.seed(1200+j*3+seed)
                    rng = np.random.default_rng(SEED+seed)
                    # Even with a fixed global seed, Atom(None) uses fresh OS randomness.
                    def thermal(source, *a, **kw):
                        return atom(2345+seed if source is None else source, *a, **kw)
                    mod = ev if mode == "sweep" else collect
                    loader = mod.load_policy_model
                    if cached:
                        loader = cached_loader(policy) if reset else (
                            lambda *a, **kw: SimpleNamespace(predict=policy.predict))
                    with patch.object(env, "Atom", thermal), patch.object(mod, "load_policy_model", loader), \
                            patch.object(env, "draw_srs2_noise", lambda n, m, h, g: draw(n, m, h, rng)):
                        if mode == "sweep":
                            item = ev.evaluate_episode(path, None, seed, collect_traces=True,
                                                       noisy_measurements=label == "noisy")
                            return np.array([item["finished"], *item["z_energy_values"]])
                        tr = collect.run_episode(path, 42, seed)
                        reduced = convert_trajectory(tr, 20)
                        return np.array([(p["time"], p["max_velocity"])
                                         for p in reduced["turning_points"] if p["type"] == "position"])
                original = run(False)
                reused = run(True)
                np.testing.assert_array_equal(original, reused)
                control = run(True, False)
                changed = not np.array_equal(control, original)
                comparisons.append(dict(values=len(original), matched=True, changed_without_reset=changed))
            result[mode+"_"+label] = comparisons
    return result


def replay_table(root, measurements, output):
    """Run the unmodified scoring script on the new population in a scratch directory."""
    import shutil
    import subprocess
    import tempfile
    from sample_peters_v1 import GRID
    expected = HERE/"results/peters-v1-20261220/source.json"
    if manifest(root) != json.loads(expected.read_text())["sha256"]:
        raise ValueError("unexpected simulator")
    with np.load(measurements) as data, tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        shutil.copytree(root/"scripts", base/"scripts")
        traces, survival = data["traces"], data["survival"]
        for j, m in enumerate(MODELS[:3]):
            folder = base/"data/source_data_fig4"/m
            (folder/"energy_traces").mkdir(parents=True)
            for axis in ("detuning", "photon_number"):
                rows = []
                for i, (key, x) in enumerate(GRID):
                    if key != axis:
                        continue
                    rows.append([x, *survival[i, j]])
                    f = folder/"energy_traces"/f"{axis}_{float(x)}_energy_trace_{m}.csv"
                    np.savetxt(f, np.column_stack([np.arange(100)*27.3, traces[i, j]]), delimiter=",",
                               header="time_us,energy_uk,energy_uk_std_err,episode_count", comments="")
                np.savetxt(folder/f"{axis}_sweep_results_{m}.csv", rows, delimiter=",",
                           header=axis+",fraction_completed,se_fraction_completed", comments="")
        subprocess.run([sys.executable, "-B", "scripts/reproduce_table1.py"], cwd=base, check=True)
        shutil.copyfile(base/"outputs/table1.csv", output)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--score", type=Path, help="score a local.npz with the author script")
    args = p.parse_args()
    output = args.output.resolve()
    if args.score:
        replay_table(args.source.resolve(), args.score, output)
        sys.exit(0)
    output.write_text(json.dumps(check(args.source.resolve()), indent=2)+"\n")
