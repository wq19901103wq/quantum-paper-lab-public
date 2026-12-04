#!/usr/bin/env python3
"""Replay fixed author Rabi fits and archived stage times; no device operations.

Use only allowlisted pickle types and a disposable QCoDeS database copy.
Notebook order, smoothing and the two explicit chevron alternatives are fixed.
"""
import argparse
import hashlib
import importlib.metadata
import io
import json
import os
from pathlib import Path, PurePosixPath
import pickle
import re
import shlex
import shutil
import sqlite3
import sys
import tempfile
import time
import warnings
import zipfile
from datetime import datetime, timezone
from collections import OrderedDict

import numpy as np

COMMIT = "ea95449327b9e1843d349753211549865055b3e9"
SOURCES = {
    "All qubits found.ipynb": "3f5cb5dd3c45a8ec82b8ff4a014f948500f6b8dbe11716dc18407b1166c37c6b",
    "Tuning times and locations.ipynb": "3670460a83adaee6bcc0c995119c0581ca44e6031187a3088d1407ba8b4ee5ff",
    "utils.py": "36d951cbe5cff004d22b3e841e0b819eb7d69e583765e42b6f21af63b95548a3",
}
CELLS = [4, 7, 10, 14, 21, 23, 26, 31, 33, 36, 45, 47, 50]
PREFIX = "Data Fully Tuning Paper/experiments/"


class Candidate:
    """Inert container; never import the author's device pipeline classes."""


class StateReader(pickle.Unpickler):
    def __init__(self, stream, timing_only=False):
        super().__init__(stream)
        self.timing_only = timing_only

    def find_class(self, module, name):
        allowed = {
            ("pipelines.base_stages", "Candidate"): Candidate,
            ("numpy", "dtype"): np.dtype,
            ("numpy", "ndarray"): np.ndarray,
            ("numpy.core.multiarray", "scalar"): np.core.multiarray.scalar,
            ("numpy.core.multiarray", "_reconstruct"): np.core.multiarray._reconstruct,
        }
        if self.timing_only:
            # Timing reads only receiver/id/times. Never deserialize embedded
            # torch storage (its byte payload is itself a pickle).
            allowed.update({("collections", "OrderedDict"): OrderedDict,
                            ("torch.storage", "_load_from_bytes"): lambda raw: None,
                            ("torch._utils", "_rebuild_tensor_v2"): lambda *args: None})
        if (module, name) not in allowed:
            raise ValueError(f"Unexpected pickle class: {module}.{name}")
        return allowed[module, name]


def digest(path, algorithm="sha256"):
    h = hashlib.new(algorithm)
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def clean(value):
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, np.ndarray)):
        return [clean(v) for v in value]
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and not np.isfinite(value):
        return None
    return value


def write_json(path, value):
    path.write_text(json.dumps(clean(value), ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("author-root", "database", "archive", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    start = time.perf_counter()
    started = datetime.now(timezone.utc).isoformat()
    author = args.author_root.resolve()
    for name, expected in SOURCES.items():
        if digest(author / "data_visualisation" / name) != expected:
            raise ValueError(f"Reviewed source changed: {name}")
    if digest(args.archive, "md5") != "b6f4305ef279f841d9a7489d0ca702bd":
        raise ValueError("Archive differs from Zenodo 17745220")
    original_hash = digest(args.database)
    if original_hash != "3704880aa5a2804566470dd1cc72cc07c24236de742c20736252cba4133c20c2":
        raise ValueError("Database differs from the previously used author database")
    args.output.mkdir(parents=True, exist_ok=False)
    out = args.output
    nb = json.loads((author / "data_visualisation/All qubits found.ipynb").read_text())
    timing_nb = json.loads((author / "data_visualisation/Tuning times and locations.ipynb").read_text())
    arrays, fits, timing = {}, [], []
    with tempfile.TemporaryDirectory(prefix="spin-summary-") as tmp, zipfile.ZipFile(args.archive) as archive:
        os.environ.setdefault("MPLCONFIGDIR", str(Path(tmp) / "mpl"))
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import qcodes as qc
        from qcodes import initialise_or_create_database_at, load_by_guid
        from scipy.ndimage import gaussian_filter1d
        from treelib import Tree
        sys.path.insert(0, str(author))
        from data_visualisation import utils

        copied = Path(tmp) / "measurements.db"
        shutil.copy2(args.database, copied)
        qc.config.core.db_location = str(copied)
        initialise_or_create_database_at(str(copied))
        conn = sqlite3.connect(f"file:{args.database.resolve()}?mode=ro", uri=True)

        def read_state(member, timing_only=False):
            return StateReader(io.BytesIO(archive.read(member)), timing_only=timing_only).load()

        def data_for(guid):
            ds = load_by_guid(guid)
            data = ds.to_xarray_dataset()
            snapshot = json.loads(conn.execute("select snapshot from runs where guid=?", (guid,)).fetchone()[0])
            params = snapshot["station"]["parameters"]
            info = {"guid": guid, "run_id": ds.run_id, "dimensions": dict(data.sizes),
                    "gates_V": {k: params[k]["value"] for k in ("V_L", "V_M", "V_R")},
                    "nonfinite": {k: int(np.sum(~np.isfinite(data[k].values))) for k in ("LIX", "LIY")}}
            return data, info

        fig, axes = plt.subplots(5, 3, figsize=(13, 14), constrained_layout=True)
        specifications = [(i, i, "repeated", 3 if i == 50 else 1) for i in CELLS]
        specifications += [(41, 36, "chevron_mean", 1), (53, 50, "chevron_mean", 1)]
        for ax, (cell, parent_cell, mode, sigma) in zip(axes.flat, specifications):
            source = "".join(nb["cells"][parent_cell]["source"])
            experiment = re.search(r"experiment_name = '([^']+)'", source).group(1)
            suffix = "/RabiO.pkl" if mode == "repeated" else "/Rabi.pkl"
            relative = next(p for p in re.findall(r"'([^']+\.pkl)'", source) if p.endswith(suffix))
            member = PREFIX + experiment + "/" + relative
            state = read_state(member)
            guids = state.data_identifiers["rabi_measurement"]
            if isinstance(guids, str):
                guids = [guids]
            text = "".join("".join(o.get("text", [])) for o in nb["cells"][cell].get("outputs", []))
            cached = [float(re.search(label + r"\s*([^\s]+)\s+MHz", text).group(1))
                      for label in ("Rabi frequency:", "Rabi frequency error:")]
            record = {"cell": cell, "experiment": experiment, "mode": mode, "sigma": sigma,
                      "state_member": member, "state_info": state.info, "state_times": state.times,
                      "cached_frequency_MHz": cached[0], "cached_error_MHz": cached[1],
                      "cached_error_finite": bool(np.isfinite(cached[1])), "measurements": []}
            try:
                pcas, times = [], []
                for guid in guids:
                    data, info = data_for(guid)
                    record["measurements"].append(info)
                    pcas.append(utils.PCA(data["LIX"].to_numpy(), data["LIY"].to_numpy()))
                    times.append(data["t_burst"].to_numpy())
                if not all(np.array_equal(times[0], t) for t in times):
                    raise ValueError("Repeat time axes differ")
                t = times[-1]
                averaged = np.mean(pcas, axis=0) if mode == "repeated" else np.mean(pcas[0], axis=0)
                smoothed = gaussian_filter1d(averaged, sigma)
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    popt, pcov = utils.fit_rabi_oscillations(t, smoothed)
                    frequency = popt[1] / (2 * np.pi) / 1e6
                    error = np.sqrt(np.diag(pcov))[1] / (2 * np.pi) / 1e6
                    fitted = utils.rabi_oscillations(t, *popt)
                record.update(frequency_MHz=frequency, error_MHz=error,
                              covariance_finite=bool(np.isfinite(pcov).all()),
                              status="finite_fit" if np.isfinite(pcov).all() else "nonfinite_covariance",
                              frequency_minus_cache_MHz=frequency - cached[0],
                              error_minus_cache_MHz=error - cached[1] if np.isfinite(error) and np.isfinite(cached[1]) else None,
                              warnings=[str(w.message) for w in caught], parameters=popt,
                              time_axes_equal=True)
                normalized = (smoothed - smoothed.min()) / np.ptp(smoothed)
                arrays.update({f"cell{cell}_{k}": v for k, v in
                               {"t_s": t, "pca": np.array(pcas), "smoothed": smoothed,
                                "normalized": normalized, "fitted": fitted, "covariance": pcov}.items()})
                ax.plot(t * 1e9, normalized, ".", ms=2.5, label="Data (author smoothing)")
                ax.plot(t * 1e9, fitted, lw=1, label="Author fit")
                ax.set_title(f"{experiment[:8]} / cell {cell} / {mode}\n{frequency:.3f} +/- {error:.3f} MHz", fontsize=8)
            except (ValueError, RuntimeError, KeyError) as exc:
                record.update(status="failed", exception=repr(exc))
                ax.set_title(f"cell {cell}: failed", fontsize=8)
            ax.set(xlabel="Burst time (ns)", ylabel="Normalized signal")
            fits.append(record)
            print(cell, experiment, record["status"], record.get("frequency_MHz"), record.get("error_MHz"), flush=True)
        axes.flat[0].legend(fontsize=6)
        fig.savefig(out / "rabi-fits.png", dpi=150)
        fig.savefig(out / "rabi-fits.pdf")
        plt.close(fig)
        conn.close()
        np.savez_compressed(out / "fit-arrays.npz", **arrays)
        write_json(out / "fits.json", fits)

        # Reconstruct the author's trees with inert, allowlisted state objects.
        source = "".join(timing_nb["cells"][12]["source"])
        lists = re.findall(r"experiment_names = (\[[\s\S]*?\])", source)
        import ast
        for label, experiments in zip(("success", "failure"), map(ast.literal_eval, lists)):
            for experiment in experiments:
                root = PREFIX + experiment + "/node_states/root_0/Root_0"
                members = sorted((n for n in archive.namelist() if n.startswith(root + "/") and n.endswith(".pkl")),
                                 key=lambda n: (n.count("/"), n))
                tree = Tree()
                for member in members:
                    path = str(PurePosixPath(member).parent)
                    state = read_state(member, timing_only=True)
                    tree.create_node(tag=state.receiver + "_" + str(state.sender_candidate_id), identifier=path,
                                     parent=None if path == root else str(PurePosixPath(path).parent), data=state)
                grouped = utils.get_grouped_times(tree)
                total_h = utils.get_total_time([grouped])[0] / 3600
                timing.append({"experiment": experiment, "author_label": label, "nodes": len(members),
                               "time_h": total_h, "grouped_seconds": grouped})
                print("time", experiment, label, total_h, flush=True)
    if digest(args.database) != original_hash:
        raise RuntimeError("Original database changed")
    summaries = {}
    for label in ("success", "failure"):
        values = np.array([r["time_h"] for r in timing if r["author_label"] == label])
        summaries[label] = {"count": len(values), "mean_h": values.mean(), "median_h": np.median(values),
                            "std_h": values.std(), "min_h": values.min(), "max_h": values.max()}
    write_json(out / "metrics.json", {"scope": "author-data-offline-fixed-notebook-fits-and-times",
               "fits": fits, "timing": timing, "time_summary": summaries,
               "nonfinite_encoding": "JSON null; flags and warnings distinguish failed covariance from missing data",
               "paper_reproduced": False, "training_steps": 0, "model_calls": 0})
    write_json(out / "run.json", {"status": "passed", "exit_code": None, "paper_reproduced": False,
               "scope": "author-data-offline-fixed-notebook-fits-and-times",
               "command": shlex.join([sys.executable, *sys.argv]), "started_at": started,
               "completed_at": datetime.now(timezone.utc).isoformat(), "elapsed_seconds": time.perf_counter() - start,
               "timing_scope": "Offline imports, hashing, copying, fitting, archived time aggregation and plotting; excludes download/install",
               "author_commit": COMMIT, "source_sha256": SOURCES, "script_sha256": digest(__file__),
               "database_sha256": original_hash, "database_unchanged": True,
               "archive_md5": "b6f4305ef279f841d9a7489d0ca702bd", "training_steps": 0, "model_calls": 0,
               "python": sys.version, "versions": {name: importlib.metadata.version(name) for name in
                    ("numpy", "scipy", "matplotlib", "qcodes", "xarray", "pandas", "treelib")},
               "adaptations": ["Restricted unpickler with inert Candidate, temporary database copy, Agg backend; timing-only tensor/storage fields discarded without executing torch deserialization",
                   "Author PCA/fit/timing functions reused; fitting orchestration follows fixed Notebook cells without full Notebook execution",
                   "Plots use normalized signal and unshifted model for inspection; not the author's publication panel formatting"],
               "limitations": ["Success labels inherited from Notebook, not an independently rerun tuning experiment",
                   "No new simulation, optimizer, training, measurement or external model call",
                   "Notebook cache and final Table 1 must be compared separately; no nearest-frequency row matching"]})


if __name__ == "__main__":
    main()
