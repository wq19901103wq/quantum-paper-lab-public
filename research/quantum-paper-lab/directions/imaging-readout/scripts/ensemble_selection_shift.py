"""Regenerate all 5 x 40 x 10000 trajectories and separate v4 Fig. 6 uncertainties."""
import argparse
from pathlib import Path

import numpy as np
import torch

from ensemble_author_uncertainty import decompose
from ensemble_rabi_shift import simulate, OMEGAS, MODEL_SHA
from ensemble_selection_eval import ROOT, base, histogram_forward, read, verify, KERNEL


@torch.inference_mode()
def main(work, output):
    verify()
    assert read(work/"manifest.json")["kernel"] == base.sha(KERNEL)
    base.setup_worker()
    base.CACHE = work
    kernel = base.load_kernel()
    cmd = read(ROOT.parent/"ensemble-author-test-20261102/run.json")["command"]
    path = Path(cmd[cmd.index("--ensemble")+1])
    if base.sha(path) != MODEL_SHA:
        raise ValueError(path)
    model = torch.load(path, map_location="cpu", weights_only=False).eval()
    cells = [m.hidden_layers[0] for m in model.models]
    native = [layer.forward for layer in cells]
    accelerated = [histogram_forward(layer, kernel) for layer in cells]
    out = np.empty((5, 40, 3, 2))
    errors = np.empty((5, 40, 3))
    for i, omega in enumerate(OMEGAS):
        for j, delta in enumerate(np.linspace(0, 2.1, 40)):
            gaps, _, inv, operator = simulate(omega, delta, np.random.default_rng([20261210, i, j]))
            tensor = torch.from_numpy(gaps)
            probe = np.linspace(0, len(gaps)-1, 48, dtype=int)
            for layer, f in zip(cells, native):
                layer.forward = f
            ref = torch.cat(decompose(model, tensor[probe])[1:], dim=1).numpy()
            for layer, f in zip(cells, accelerated):
                layer.forward = f
            components = np.vstack([torch.cat(decompose(model, b)[1:], dim=1).numpy()
                                    for b in tensor.split(512)])
            error = np.max(abs(components[probe]-ref))
            assert error < 2e-5
            errors[i, j] = [error, inv, operator]
            values = np.column_stack([components, components.sum(1)]).astype(float)
            out[i, j, :, 0] = values.mean(0)
            out[i, j, :, 1] = values.std(0, ddof=1)/100
        print(omega, out[i, :, :, 0].mean(0), flush=True)
    np.savez_compressed(output/"shift.npz", means=out[..., 0], se=out[..., 1], errors=errors)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    main(args.work.resolve(), args.output)
