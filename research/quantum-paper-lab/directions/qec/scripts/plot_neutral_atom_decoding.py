"""从已有逐记录输出重画作者归档 Fig. 2d；不重新推理或训练。

直接执行 SurfaceCodeAnalysis.ipynb cells 16/19/21/23，保留原分组、
聚合、标准误及图例。图中 Bare ML/ML w loss 对应 Hybridbare/Hybrid。
"""
import argparse
import contextlib
import io
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import gridspec
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
METHODS = ("MLE", "ML", "Hybrid", "MLEbare", "MLbare", "Hybridbare")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--notebook", type=Path, default=ROOT /
        ".upstream/surface-code-15685795/Zenodo/SurfaceCodeData/SurfaceCodeAnalysis.ipynb")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output exists; choose a new directory")
    notebook = json.loads(args.notebook.read_text())
    metrics = json.loads((args.results / "metrics.json").read_text())
    namespace = dict(np=np, plt=plt, gridspec=gridspec)
    for distance in (5, 3):
        for basis in ("X", "Z"):
            means, errors = [], []
            for corner in ([""] if distance == 5 else ["ll", "lr", "ul", "ur"]):
                group = f"d{distance}-{basis}" + (f"-{corner}" if corner else "")
                with np.load(args.results / f"{group}-predictions.npz", allow_pickle=False) as data:
                    correct = np.stack([data[method] < .5 for method in METHODS])
                means.append(correct.mean(axis=1))
                errors.append(correct.std(axis=1) / np.sqrt(correct.shape[1]))
            namespace[f"d{distance}_{basis}_all"] = np.array(means).squeeze()
            namespace[f"d{distance}_{basis}_all_err"] = np.array(errors).squeeze()

    outputs = {}
    for index in (16, 19, 21):
        cell = notebook["cells"][index]
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            exec("".join(cell["source"]), namespace)
        expected = "".join("".join(out.get("text", [])) for out in cell["outputs"]
                           if out.get("output_type") == "stream")
        if stream.getvalue() != expected:
            raise ValueError(f"Cell {index}: differs from author's saved output")
        outputs[str(index)] = stream.getvalue()

    for i, method in enumerate(METHODS):
        np.testing.assert_allclose(namespace["ratio"][i],
            metrics["suppression_ratio"][method]["value"], rtol=0, atol=1e-12)
    exec("".join(notebook["cells"][23]["source"]), namespace)
    rows = []
    for label, i in zip(("Bare MLE", "Bare ML", "MLE w loss", "ML w loss"), (3, 5, 0, 2)):
        row = dict(figure_label=label, saved_method=METHODS[i],
            suppression_ratio=float(namespace["ratio"][i]),
            suppression_standard_error=float(namespace["ratio_err"][i]))
        for distance in (5, 3):
            row[f"d{distance}_lepr_percent"] = float(100*namespace[f"d{distance}_per_round_LEPR"][i])
            row[f"d{distance}_se_percent"] = float(100*namespace[f"d{distance}_per_round_err_LEPR"][i])
        row["d3_quadrants_percent"] = dict(zip(("ll", "lr", "ul", "ur"),
            (100*namespace["d3_per_round_all_LEPR"][:, i]).tolist()))
        row["d3_quadrant_se_percent"] = dict(zip(("ll", "lr", "ul", "ur"),
            (100*namespace["d3_per_round_all_err_LEPR"][:, i]).tolist()))
        rows.append(row)

    args.output.mkdir(parents=True)
    namespace["fig"].savefig(args.output / "figure-2d.png", dpi=180, bbox_inches="tight")
    namespace["fig"].savefig(args.output / "figure-2d.svg", bbox_inches="tight")
    plt.close(namespace["fig"])
    result = dict(task="author_archive_figure_2d_reaggregation", training_steps=0,
        model_inference_performed=False, mle_mode="cached_author_predictions",
        author_archive="https://zenodo.org/records/15685795",
        paper="https://doi.org/10.1038/s41586-025-09848-5",
        source_results=str(args.results), source_notebook=str(args.notebook),
        executed_author_cells=[16, 19, 21, 23], author_stdout=outputs,
        unit="percent per round", uncertainty="author standard error",
        d3_aggregation="mean of four quadrant LEPRs, each from equal X/Z mean error probability",
        rows=rows)
    (args.output / "figure-2d.json").write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n")
    print(json.dumps(rows, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
