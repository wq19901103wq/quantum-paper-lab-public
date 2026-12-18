"""Compare the Table 18 BP baselines on the same shots with marginal edge priors."""

from pathlib import Path
import argparse, csv, hashlib, json, sys, subprocess
from types import SimpleNamespace
from importlib.metadata import version
import yan_bp as base

ROOT = Path(__file__).resolve().parents[1] / "results"
OLD = ROOT / "yan-bp-20261215/metrics.json"
HERE = ROOT / "yan-bp-edges-20261218"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def columns(m):
    h, l = m.check_matrix.tocsc(), m.observables_matrix.tocsc()

    def key(a, i):
        return tuple(sorted(a.indices[a.indptr[i] : a.indptr[i + 1]]))

    return {(key(h, i), key(l, i)): float(q) for i, q in enumerate(m.priors)}


def marginal(m):
    import numpy as np

    decomp = m.hyperedge_to_edge_matrix
    for edge, full in [
        (m.edge_check_matrix, m.check_matrix),
        (m.edge_observables_matrix, m.observables_matrix),
    ]:
        delta = (edge @ decomp - full).tocoo()
        if np.any(delta.data % 2):
            raise ValueError("edge XOR mismatch")
    parity = decomp @ np.log1p(-2 * m.priors)
    return SimpleNamespace(
        check_matrix=m.edge_check_matrix,
        observables_matrix=m.edge_observables_matrix,
        priors=-0.5 * np.expm1(parity),
    )


def simulate(src, d):
    from ldpc.ckt_noise.dem_matrices import (
        detector_error_model_to_check_matrices as matrices,
    )

    old = json.loads(OLD.read_text())
    if any(version(k) != v for k, v in old["versions"].items()):
        raise ValueError("wrong dependency versions")
    if (
        subprocess.check_output(
            ["git", "-C", src, "rev-parse", "HEAD"], text=True
        ).strip()
        != base.COMMIT
        or sha((src / "qec_decoder/data.py").read_bytes()) != old["author_data_sha256"]
    ):
        raise ValueError("wrong source")
    sys.path.insert(0, str(src.resolve()))
    import qec_decoder as author

    c = author.make_surface_code_circuit(d, d, 0.005)
    ref = next(r for r in old["distances"] if r["d"] == d)
    if sha(str(c).encode()) != ref["circuit_sha256"]:
        raise ValueError("circuit mismatch")
    before = columns(
        matrices(
            c.detector_error_model(decompose_errors=False),
            allow_undecomposed_hyperedges=True,
        )
    )
    dem = c.detector_error_model(decompose_errors=True)
    m = matrices(dem)
    after = columns(m)
    if before.keys() != after.keys():
        raise ValueError("different hyperedges")
    edges = marginal(m)
    return dict(
        d=d,
        circuit_sha256=ref["circuit_sha256"],
        dem_sha256=sha(str(dem).encode()),
        hyperedges=len(before),
        edges=len(edges.priors),
        max_prior_delta=max(abs(q - after[k]) for k, q in before.items()),
        repeats=[base.run_repeat(c, edges, d, seed) for seed in base.SEEDS],
    )


def compare(records):
    old = json.loads(OLD.read_text())
    rows = []
    if [r["d"] for r in records] != [3, 5]:
        raise ValueError("incomplete distances")
    for rec, ref in zip(records, old["distances"], strict=True):
        d = rec["d"]
        if (
            rec["circuit_sha256"] != ref["circuit_sha256"]
            or rec["max_prior_delta"] > 1e-12
            or rec["hyperedges"] != ref["check_shape"][1]
            or [r["seed"] for r in rec["repeats"]] != list(base.SEEDS)
        ):
            raise ValueError("different inputs")
        for row, prev in zip(rec["repeats"], ref["repeats"], strict=True):
            if (
                row["shots"] != base.SHOTS
                or row["zero_syndrome"] != prev["zero_syndrome"]
                or row["convergence_residual_mismatch"]
            ):
                raise ValueError("unmatched repetitions")
        for cur, prev in zip(
            base.summarize(d, rec["repeats"])["comparison"],
            ref["comparison"],
            strict=True,
        ):
            if cur["algorithm"] != prev["algorithm"]:
                raise ValueError("different decoder")
            rows.append(
                {
                    **cur,
                    "full_hyperedge_pct": prev["mean_pct"],
                    "change_pp": cur["mean_pct"] - prev["mean_pct"],
                }
            )
    return dict(
        source_commit=base.COMMIT,
        versions=old["versions"],
        shots=2 * len(base.SEEDS) * base.SHOTS,
        model="original circuit sampling, independent edge marginals only for decoding",
        comparison=rows,
        records=records,
        paper_reproduced=False,
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--source", type=Path, help="author checkout for fresh simulations")
    args = ap.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    records = []
    for d in (3, 5):
        if args.source:
            record = simulate(args.source, d)
            args.output.with_name(f"d{d}.json").write_text(
                json.dumps(record, indent=2) + "\n"
            )
        else:
            record = json.loads((HERE / f"d{d}.json").read_text())
        records.append(record)
    result = compare(records)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(
            f, fieldnames=list(result["comparison"][0]), lineterminator="\n"
        )
        w.writeheader()
        w.writerows(result["comparison"])


if __name__ == "__main__":
    main()
