"""Paired Gauss-Newton window diagnostic on retained simulated test images."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from author_detection import positions, WeightedPSFFit
from detection_variance import EXPOSURES_MS, GAIN_E_PER_ADU, PE_PER_S, KINDS

ROOT = Path(__file__).resolve().parents[1] / "results"
INPUT = ROOT / "detection-threshold-20261215/frames.npz"


def load_frames(directory):
    frames = {}
    for ms in EXPOSURES_MS:
        with np.load(directory / f"{ms}ms-frame119.npz") as raw:
            expected = json.loads((directory / f"{ms}ms.json").read_text())["image_sha256"][119]
            if hashlib.sha256(raw["image"].tobytes()).hexdigest() != expected:
                raise ValueError("frame hash mismatch")
            for name in ("psf41", "psf81"):
                if name in frames and not np.array_equal(frames[name], raw[name]):
                    raise ValueError("exposure-dependent PSF")
                frames[name] = raw[name]
            frames[f"image{ms}"] = raw["image"]
            frames[f"labels{ms}"] = raw["labels"]
    return frames


def slopes(ms, delta_adu):
    seconds = np.array(ms, dtype=float)/1000
    pe = np.array(delta_adu)*GAIN_E_PER_ADU
    slope, bias = np.polyfit(seconds, pe, 1)
    origin = seconds @ pe / (seconds @ seconds)
    return slope, bias, origin


def run(data, width, reference):
    fit = WeightedPSFFit(data[f"psf{width}"], (1024, 1024), *positions())
    measurements = []
    for ms in EXPOSURES_MS:
        scores, trace = fit.fit(data[f"image{ms}"], variance="paper")
        y = data[f"labels{ms}"]
        if y.shape != (1600,) or y.dtype != bool or not 0 < y.sum() < len(y):
            raise ValueError("invalid labels")
        means = [scores[y == value].mean() for value in (False, True)]
        for i, kind in enumerate(KINDS):
            sample = scores[y == bool(i)]
            measurements.append(dict(width=width, exposure_ms=ms, kind=kind, sites=sample.size,
                                     iterations=len(trace), mean_adu=means[i], var_adu=sample.var(),
                                     gap_adu=means[1]-means[0]))
    slope, bias, origin = slopes(EXPOSURES_MS, [x["gap_adu"] for x in measurements[::2]])
    for r in measurements:
        paper, half = reference[r["exposure_ms"], r["kind"]]
        observed = r["var_adu"]*(GAIN_E_PER_ADU*PE_PER_S/origin)**2
        r.update(paper=paper, observed=observed, delta=observed-paper, tolerance=half,
                 hit=int(abs(observed-paper) <= half))
    summary = dict(slope=slope, slope_minus_paper=slope-PE_PER_S, intercept=bias,
                   origin_slope=origin, hits=sum(r["hit"] for r in measurements))
    return summary, measurements


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--frames", type=Path, help="optional original full run directory")
    args = p.parse_args()
    args.output.parent.mkdir(exist_ok=True, parents=True)
    path = INPUT
    if args.frames:
        path = args.output.with_name("frames.npz")
        np.savez_compressed(path, **load_frames(args.frames))
    with (ROOT / "detection-variance-20261215/reference.csv").open() as f:
        ref = {(int(r["exposure_ms"]), r["kind"]): (float(r["paper"]), float(r["tolerance"]))
               for r in csv.DictReader(f) if r["method"] == "gn"}
    rows = []
    report = dict(test_frames_per_exposure=1, frame=119, paper_slope=PE_PER_S,
                  paper_reproduced=False)
    with np.load(path, allow_pickle=False) as data:
        for width in (41, 81):
            report[str(width)], results = run(data, width, ref)
            rows.extend(results)
            print(width, report[str(width)], flush=True)
    with args.output.with_name("window.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    args.output.write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
