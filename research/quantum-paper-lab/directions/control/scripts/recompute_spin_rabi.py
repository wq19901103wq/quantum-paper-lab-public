#!/usr/bin/env python3
"""Replay the reviewed author Rabi Notebook, using a temporary database copy.

No instrument initialization, training, new measurements, or model service calls.
The author Notebook cells 1–2 run unchanged; supplementary plots/axes are separate.
"""
import argparse
import contextlib
import hashlib
import importlib.metadata
import io
import json
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
import sys
import tempfile
import time
from datetime import datetime, timezone


GUID = "43c93b19-0000-0000-0000-018bb04dc88b"
COMMIT = "ea95449327b9e1843d349753211549865055b3e9"
REVIEWED_SOURCES = {
    "demonstrations/Rabi chevron analysis.ipynb": "32eaf8be3ca3412327e77c5046adb18ba97333d21e5fc2ce3f2aad5caae404cc",
    "data_visualisation/utils.py": "36d951cbe5cff004d22b3e841e0b819eb7d69e583765e42b6f21af63b95548a3",
}


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--author-root", type=Path, required=True)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    author = args.author_root.resolve()
    database = args.database.resolve(strict=True)
    for relative, expected in REVIEWED_SOURCES.items():
        if sha256(author / relative) != expected:
            raise ValueError(f"Source differs from the reviewed fixed commit: {relative}")
    args.output.mkdir(parents=True, exist_ok=False)
    output = args.output.resolve()
    started = datetime.now(timezone.utc).isoformat()
    start = time.perf_counter()
    notebook_path = author / "demonstrations/Rabi chevron analysis.ipynb"
    notebook = json.loads(notebook_path.read_text())
    sources = ["".join(notebook["cells"][i]["source"]) for i in (1, 2)]
    if GUID not in sources[0]:
        raise ValueError("Notebook is not the preselected GUID example")
    reference_text = "".join("".join(o.get("text", []))
                             for o in notebook["cells"][2].get("outputs", []))
    match = re.search(r"magnetic_field_max: ([\d.eE+-]+), rabi_frequ:([\d.eE+-]+)", reference_text)
    if not match:
        raise ValueError("Notebook cached numerical reference is missing")
    reference_b, reference_f = map(float, match.groups())
    input_hash = sha256(database)

    with tempfile.TemporaryDirectory(prefix="spin-rabi-") as temporary:
        os.environ.setdefault("MPLCONFIGDIR", str(Path(temporary) / "matplotlib"))
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import numpy as np
        import qcodes as qc
        from qcodes import initialise_or_create_database_at, load_by_guid
        from scipy.fft import rfftfreq

        # QCoDeS can upgrade a database on opening: retain the original unchanged.
        working_db = Path(temporary) / database.name
        shutil.copy2(database, working_db)
        qc.config.core.db_location = str(working_db)
        initialise_or_create_database_at(str(working_db))
        sys.path.insert(0, str(author))
        namespace = {"plt": plt, "np": np, "load_by_guid": load_by_guid}
        captured = io.StringIO()
        with contextlib.redirect_stdout(captured):
            for cell_index, source in zip((1, 2), sources):
                exec(compile(source, f"{notebook_path}:cell{cell_index}", "exec"), namespace)
        (output / "author-output.txt").write_text(captured.getvalue())
        plt.close("all")
        ds, data = namespace["ds"], namespace["data"]
        fields = namespace["magnetic_fields"]
        times = namespace["burst_times"]
        pca = namespace["pca"]
        power = np.real(namespace["real_amplitudes"])
        frequency = namespace["frequency"]
        b_index = int(namespace["magnetic_field_max_idx"])
        f_index = int(namespace["rabi_frequ_idx"]) + 1
        observed_b = float(namespace["magnetic_field_max"])
        observed_f = float(namespace["rabi_frequ"])
        differences = np.diff(times)
        uniform = bool(np.allclose(differences, differences[0], rtol=1e-6, atol=1e-18))
        if not uniform or differences[0] <= 0:
            raise ValueError("Supplementary FFT axis requires uniform increasing times")
        measured_dt = float(np.mean(differences))
        actual_frequency = rfftfreq(len(times), measured_dt)
        units = {name: str(data[name].attrs.get("units", data[name].attrs.get("unit", "")))
                 for name in [namespace["key_magnet"], namespace["key_burst_times"], "LIX", "LIY"]}
        # Unit conversions below are only for display and must be backed by metadata.
        if units[namespace["key_magnet"]] != "T" or units[namespace["key_burst_times"]] != "s":
            raise ValueError(f"Review coordinate units before plotting: {units}")
        np.savez_compressed(output / "arrays.npz", magnetic_field_T=fields, burst_time_s=times,
                            LIX=data["LIX"].values, LIY=data["LIY"].values, pca=pca,
                            frequency_author_Hz=frequency, frequency_dt_Hz=actual_frequency,
                            power_nonzero=power)
        metrics = {
            "scope": "author-data-offline-rabi-chevron", "guid": GUID,
            "primary_metric": "Notebook resonance field (T) and nonzero FFT peak (Hz), not a fitted Rabi frequency or gate fidelity",
            "author_notebook_reference": {"magnetic_field_T": reference_b, "fft_frequency_Hz": reference_f},
            "observed": {"magnetic_field_T": observed_b, "fft_frequency_Hz": observed_f,
                         "magnetic_field_index": b_index, "fft_bin_including_dc": f_index},
            "comparison": {"field_difference_T": observed_b - reference_b,
                           "frequency_difference_Hz": observed_f - reference_f,
                           "matches_reference": bool(abs(observed_b - reference_b) < 1e-12 and abs(observed_f - reference_f) < 1e-6),
                           "absolute_tolerance": {"field_T": 1e-12, "frequency_Hz": 1e-6}},
            "data": {"run_id": int(ds.run_id), "dimensions": dict(data.sizes), "units": units,
                     "coordinate_order": list(data.dims), "shape": list(pca.shape),
                     "input_points_per_channel": int(data["LIX"].size),
                     "nonfinite_counts": {key: int(np.count_nonzero(~np.isfinite(data[key].values))) for key in ("LIX", "LIY")},
                     "field_range_T": [float(fields.min()), float(fields.max())],
                     "field_step_range_T": [float(np.diff(fields).min()), float(np.diff(fields).max())],
                     "time_range_s": [float(times.min()), float(times.max())]},
            "supplemental_sampling": {"uniform": uniform, "measured_dt_s": measured_dt,
                "author_effective_dt_s": float(times[-1] / len(times)),
                "author_frequency_bin_Hz": float(frequency[1]),
                "actual_dt_frequency_bin_Hz": float(actual_frequency[1]),
                "actual_dt_peak_Hz": float(actual_frequency[f_index]),
                "actual_dt_relative_change": float(actual_frequency[f_index] / observed_f - 1),
                "field_and_peak_indices_unchanged": True,
                "interpretation": "Same power matrix and selected bin; only the frequency labels change. No fit or uncertainty estimate."},
        }
        write_json(output / "metrics.json", metrics)

        fig, axes = plt.subplots(1, 3, figsize=(13.5, 4), constrained_layout=True)
        current_unit = units["LIX"] if units["LIX"] == units["LIY"] else "native units"
        signal_scale = 1e12 if current_unit == "A" else 1
        signal_unit = "pA" if current_unit == "A" else current_unit
        chevron = axes[0].pcolormesh(times * 1e9, fields * 1e3, pca * signal_scale, shading="auto", cmap="RdBu_r")
        axes[0].axhline(observed_b * 1e3, color="k", linestyle="--", linewidth=1)
        axes[0].set(xlabel="Burst time (ns)", ylabel="Magnetic field (mT)", title="Author PCA chevron")
        fig.colorbar(chevron, ax=axes[0], label=f"PCA signal ({signal_unit})")
        spectrum = axes[1].pcolormesh(frequency[1:] * 1e-6, fields * 1e3,
                                    power / power.max(), shading="auto", cmap="viridis")
        axes[1].plot(observed_f * 1e-6, observed_b * 1e3, "+", color="red", markersize=12)
        axes[1].set(xlabel="Frequency, author axis (MHz)", ylabel="Magnetic field (mT)",
                    title=f"Global FFT peak: {observed_f * 1e-6:.3f} MHz")
        fig.colorbar(spectrum, ax=axes[1], label="Power / global maximum")
        axes[2].plot(times * 1e9, pca[b_index] * signal_scale, ".-", linewidth=1)
        axes[2].set(xlabel="Burst time (ns)", ylabel=f"PCA signal ({signal_unit})",
                    title=f"Selected field: {observed_b * 1e3:.6f} mT")
        fig.savefig(output / "rabi-chevron.png", dpi=160)
        fig.savefig(output / "rabi-chevron.pdf")
        plt.close(fig)

    if sha256(database) != input_hash:
        raise RuntimeError("Original database changed")
    versions = {name: importlib.metadata.version(name) for name in
                ("numpy", "scipy", "matplotlib", "qcodes", "xarray", "pandas", "treelib")}
    (output / "environment-freeze.txt").write_text("\n".join(sorted(
        f"{dist.metadata['Name']}=={dist.version}" for dist in importlib.metadata.distributions())) + "\n")
    write_json(output / "run.json", {
        "status": "passed", "exit_code": None,
        "exit_code_note": "Script reached its final write; outer process exit code is recorded after execution.",
        "command": shlex.join([sys.executable, *sys.argv]), "started_at": started,
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": time.perf_counter() - start,
        "timing_scope": "Imports, source/database hashing, temporary DB copy/open, original analysis and artifact writing; excludes download and installation",
        "scope": "One fixed author-data Rabi chevron example; not full paper simulation or Table 1 reconstruction",
        "paper_reproduced": False, "model_calls": 0, "training_steps": 0,
        "author_commit": COMMIT, "guid": GUID, "database_sha256": input_hash,
        "database_bytes": database.stat().st_size, "database_unchanged": True,
        "source_sha256": {"notebook": sha256(notebook_path), "utils.py": sha256(author / "data_visualisation/utils.py"),
                          "wrapper": sha256(__file__)},
        "executed_cells": [1, 2], "python": sys.version, "platform": platform.platform(), "versions": versions,
        "adaptations": ["Notebook cell 0 replaced by temporary database copy/path setup and Agg backend",
                        "Notebook cells 1 and 2 executed unchanged; author PCA imported from fixed source",
                        "Supplementary plot uses true coordinate centres, normalized power and display unit conversions",
                        "NumPy 1.23.5 / matplotlib 3.6.3 replace author 1.23.3 / 3.5.2 for local Python 3.11 environment"],
        "limitations": ["Single fixed example; not 13-run statistics or Table 1 fitted frequency",
                        "No confirmed mapping from this GUID to a numbered final-paper panel",
                        "Supplementary actual-dt frequency relabeling is not an alternate optimizer or a physical fit"]
    })
    print(json.dumps(metrics["observed"]))
    print(json.dumps(metrics["comparison"]))


if __name__ == "__main__":
    main()
