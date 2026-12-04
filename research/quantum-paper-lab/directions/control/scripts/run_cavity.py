"""Run the authors' frozen Fig. 4 policies and baseline controllers, unchanged."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np


def main():
    """复用作者冻结控制器与环境，各用两个新 seed；另重算随仓数据摘要。

    输出回合末轴向能量（微开尔文）与保留标记；作者摘要不是本轮新测量。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.upstream))
    import torch
    torch.set_num_threads(1)
    from src.evaluation.fig4 import manifest, load_groups, metric_mean, load_controller, SCENARIOS
    from src.evaluation.benchmark_controllers import BenchmarkEnv
    from scripts.evaluate_fig4 import run_episode
    from src.rl_env.noise_covariance import MODEL_VERSION
    source = manifest()  # author checksums validate packaged actors and data
    bundled = []
    for scenario, families in load_groups().items():
        for family, records in families.items():
            bundled.append(dict(scenario=scenario, family=family,
                retention_percent=metric_mean(records, "retention")[0],
                energy_uK=metric_mean(records, "energy")[0]))
    # One frozen training/filter seed per family, both published scenarios, new tiny evaluation.
    chosen = {}
    for policy in source["policies"]:
        chosen.setdefault((policy["scenario"], policy["family"]), policy)
    rows = []
    for policy in chosen.values():
        controller = load_controller(policy)
        env = BenchmarkEnv(**SCENARIOS[policy["scenario"]])
        try:
            for seed in (3000000, 3000001):
                reward, retained, energies = run_episode(env, controller, seed)
                finite = energies[np.isfinite(energies)]
                assert len(finite) > 0 and np.isfinite(reward)
                rows.append(dict(policy_id=policy["id"], family=policy["family"], scenario=policy["scenario"],
                    seed=seed, reward=float(reward), retained=bool(retained), steps=int(len(finite)),
                    last_axial_energy_uK=float(finite[-1])))
                print(policy["id"], seed, "retained", retained, flush=True)
        finally:
            env.close()
    with args.output.open("x") as stream:
        json.dump(dict(scope="author frozen-controller simulation smoke; not full statistical reproduction",
            physics_version=MODEL_VERSION, packaged_data_summary=bundled,
            packaged_data_note="Recomputed from author data, not fresh experimental measurements",
            checksums=source["files_sha256"], episodes=rows), stream, indent=2)


if __name__ == "__main__":
    main()
