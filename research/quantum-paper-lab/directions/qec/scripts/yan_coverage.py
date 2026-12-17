"""Partition the selected Yan MLP predictions by exact detector-vector overlap."""

import argparse, csv, hashlib, json
from pathlib import Path
from statistics import mean

RESULTS = Path(__file__).resolve().parents[1] / "results"
HERE = RESULTS / "yan-coverage-20261217"
SEEDS = (17, 29, 43)


def read(path):
    return json.loads(path.read_text())


def archive(d):
    return RESULTS / f"yan-mlp-large-d{d}-100k-20261217"


def count(folder, d):
    import numpy as np

    if d == 3:
        expected = read(RESULTS / "yan-large-d3-100k-20261217/signature.json")["data"]
    else:
        from yan_mlp_d5 import DATA as expected
    out = {}
    for name in ("train", "selection", "final"):
        with np.load(folder / (name + ".npz")) as f:
            x, y = f["X"], f["Y"].ravel()
        if (
            hashlib.sha256(x.tobytes() + y.tobytes()).hexdigest()
            != expected[name]["xy_sha256"]
        ):
            raise ValueError("unexpected input or label")
        keys = [row.tobytes() for row in np.packbits(x, axis=1)]
        if name == "train":
            train = set(keys)
            out["unique_train"] = len(train)
            continue
        seen = np.array([k in train for k in keys])
        errors = []
        matching = None
        for seed in SEEDS:
            with np.load(folder / f"mlp-seed{seed}" / (name + "-predictions.npz")) as f:
                if not np.array_equal(f["Y"].ravel(), y):
                    raise ValueError("labels changed")
                baseline = f["mwpm"].ravel() != y
                if matching is not None and not np.array_equal(matching, baseline):
                    raise ValueError("inconsistent matching baseline")
                matching = baseline
                errors.append(f["neural"].ravel() != y)
        out[name] = {
            k: dict(
                n=int(mask.sum()),
                errors=[int(e[mask].sum()) for e in errors],
                mwpm=int(matching[mask].sum()),
                shared=int((np.logical_and.reduce(errors) & ~matching & mask).sum()),
            )
            for k, mask in (("seen", seen), ("novel", ~seen))
        }
    return out


def analyze(d, counts):
    root = archive(d)
    records = read(root / "records.json")
    if [r["seed"] for r in records] != list(SEEDS):
        raise ValueError("wrong seeds")
    histories = [read(root / f"mlp-seed{s}/history.json") for s in SEEDS]
    for r, h in zip(records, histories):
        if (
            len(h) != 100
            or min(h, key=lambda a: a["selection_ler"])["epoch"] != r["best_epoch"]
        ):
            raise ValueError("selected epoch changed")
    rows = []
    for name in ("selection", "final"):
        groups = counts[name]
        n = sum(g["n"] for g in groups.values())
        for i, r in enumerate(records):
            ref = r["sets"][name]
            if (
                n,
                sum(g["errors"][i] for g in groups.values()),
                sum(g["mwpm"] for g in groups.values()),
            ) != (ref["shots"], ref["errors"], ref["mwpm_errors"]):
                raise ValueError("mismatched counts")
        for label, g in groups.items():
            if not 0 <= g["shared"] <= min(*g["errors"], g["n"] - g["mwpm"]):
                raise ValueError("invalid paired count")
            rows.append(
                dict(
                    distance=d,
                    split=name,
                    group=label,
                    n=g["n"],
                    share_pct=100 * g["n"] / n,
                    mlp_pct=100 * mean(g["errors"]) / g["n"],
                    mwpm_pct=100 * g["mwpm"] / g["n"],
                    all_three_wrong_mwpm_right=g["shared"],
                )
            )
    return dict(
        unique_train=counts["unique_train"],
        groups=rows,
        loss={
            str(e): {
                k: mean(h[e - 1][k] for h in histories)
                for k in ("train_loss", "selection_loss")
            }
            for e in (40, 100)
        },
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raw", nargs=2, type=Path, metavar=("D3", "D5"))
    p.add_argument("--output", required=True, type=Path)
    a = p.parse_args()
    c = (
        {str(d): count(folder, d) for d, folder in zip((3, 5), a.raw)}
        if a.raw
        else read(HERE / "counts.json")
    )
    report = {k: analyze(int(k), v) for k, v in c.items()}
    a.output.parent.mkdir(exist_ok=True, parents=True)
    for name, value in [(a.output, report), (a.output.with_name("counts.json"), c)]:
        name.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")
    with a.output.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=report["3"]["groups"][0], lineterminator="\n")
        w.writeheader()
        for v in report.values():
            w.writerows(v["groups"])


if __name__ == "__main__":
    main()
