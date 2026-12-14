"""Compare the published Fig. 5a drift input and sample its plotted reward traces."""
import argparse
import csv
import hashlib
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

from mot import GAMMA_MHZ, MOT
from read_mot_fig4b import PDF_SHA256, contour


# Journal page 7, legend order. Coordinates are in pdftocairo page units.
RATES = (1.6, .82, .33, 0., -.33, -.82, -1.6)
X_ZERO, X_140K = 111.582031, 258.539062
Y_ZERO, Y_FIVE = 98.40625, 67.039062
REWARD_BOTTOM, VISIBLE_TOP = 208.144531, 135.621094


def sample(path, x):
    a, b, c, d, tx, ty = map(float, path.get("transform")[7:-1].split(","))
    if b or c:
        raise ValueError("Unexpected journal figure transform")
    points = contour(path.get("d"))
    source_x = tx + a * points[:, 0]
    if np.any(np.diff(source_x) < 0) or x[0] < source_x[0] or x[-1] > source_x[-1]:
        raise ValueError("Samples outside a single forward curve")
    return np.interp(x, source_x, ty + d * points[:, 1])


def compare_input(pdf, out):
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != PDF_SHA256:
        raise ValueError("Expected the published Nature Communications PDF")
    with tempfile.TemporaryDirectory() as temp:
        svg = Path(temp) / "page7.svg"
        subprocess.run(["pdftocairo", "-svg", "-f", "7", "-l", "7", pdf, svg], check=True)
        paths = ET.parse(svg).findall(".//{*}path")
    # The strokes begin after episode 1,000. Do not extrapolate to episode zero.
    steps = np.arange(2000, 140001, 1000)
    x = X_ZERO + steps / 140000 * (X_140K - X_ZERO)
    with (out / "drift-and-paper-curves.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["rate_Gamma_per_10000", "episode", "paper_drift_approx_Gamma",
                         "local_nominal_drift_Gamma", "local_minus_paper_Gamma",
                         "paper_reward_fraction_of_visible_height"])
        for i, rate in enumerate(RATES):
            drift, reward = paths[388+i], paths[351+i]
            color = paths[396+i].get("stroke")
            if not color or drift.get("stroke") != color or reward.get("stroke") != color:
                raise ValueError("Curve and legend colors disagree")
            paper = (Y_ZERO - sample(drift, x)) * 5 / (Y_ZERO - Y_FIVE)
            height = (REWARD_BOTTOM - sample(reward, x)) / (REWARD_BOTTOM - VISIBLE_TOP)
            nominal = np.clip(rate * np.maximum(steps - 30000, 0) / 10000, -5, 5)
            for step, ref, local, h in zip(steps, paper, nominal, height):
                writer.writerow([rate, step, *(f"{v:.6f}" for v in (ref, local, local-ref, h))])


def compare_action_range(data, out):
    # Known constant offset, unit loading multiplier, no other disturbances.
    # Optimize the first 24 loads and terminal N/T independently on a 0.01 MHz grid.
    env = MOT(data, generator=None)
    command = np.linspace(-50., 0., 5001)
    with (out / "reachable-rewards.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["code_offset_MHz", "best_loading_command_MHz", "final_command_MHz",
                         "ideal_grid_reward"])
        for offset in (-5 * GAMMA_MHZ, 0., 5 * GAMMA_MHZ):
            actual = command + offset
            load = np.maximum(env.L_intrp(actual), 0.)
            load[actual >= -2.5] = 0.
            best = np.argmax(load)
            atoms = 24 * load[best] + load
            temp = np.array([env.temperature(det) for det in actual])
            reward = np.where((actual < -2.5) & (atoms >= .1), atoms / temp / 25, 0.)
            final = np.argmax(reward)
            writer.writerow([f"{v:.6f}" for v in (offset, command[best], command[final], reward[final])])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("pdf", "data", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    compare_input(args.pdf, args.output)
    compare_action_range(args.data, args.output)
