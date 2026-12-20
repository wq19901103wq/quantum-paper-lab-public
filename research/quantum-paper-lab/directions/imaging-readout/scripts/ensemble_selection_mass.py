"""Measure how much probability falls outside the finite fidelity grid."""
import argparse
from pathlib import Path

import numpy as np
from scipy.special import ndtr
import torch

from ensemble_selection_eval import (base, inputs, networks, selection, verify, GRID,
                                     mixture, overlap, SEEDS, read, save_json)


@torch.inference_mode()
def measure(work, output):
    verify()
    base.setup_worker()
    x, _, files = inputs()
    if base.sha(work/"posterior.npy") != read(output/"splits.json")["posterior_sha256"]:
        raise ValueError("wrong posterior data")
    posterior = np.load(work/"posterior.npy")
    samples = torch.tensor(x[:, :100].reshape(-1, 48), dtype=torch.float32)
    results = {}
    for name in ["author", *(f"clean-{s}" for s in SEEDS)]:
        if name == "author":
            nets = torch.load(files["ensemble"], map_location="cpu", weights_only=False).eval().models
        else:
            nets = networks(work/name, selection(work/name))[1:]
        parts = np.stack([torch.cat([m(b) for b in samples.split(100)]).numpy()
                          for m in nets], axis=1).astype(float)
        mu, sigma = parts[:, :, 0], np.sqrt(parts[:, :, 1])
        mass = ndtr((GRID[-1]-mu)/sigma)-ndtr((GRID[0]-mu)/sigma)
        areas, normalized = [], []
        for i, part in enumerate(np.split(parts, 40)):
            mix = mixture(part)
            p = posterior[i, :100]
            areas.append(np.trapz(np.sqrt(mix*p), GRID, axis=1))
            normalized.append(overlap(p, mix))
        recorded = np.load(output/(name+".npz"))["overlap"][:, 0]
        results[name] = dict(grid_mass=float(mass.mean()), member_masses=mass.mean(0).tolist(),
                             original_integral=float(np.mean(areas)), normalized=float(np.mean(normalized)),
                             max_normalized_difference=float(abs(np.array(normalized)-recorded).max()))
        print(name, results[name]["grid_mass"], results[name]["original_integral"], flush=True)
    save_json(output/"grid-mass.json", results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    measure(args.work, args.output)
