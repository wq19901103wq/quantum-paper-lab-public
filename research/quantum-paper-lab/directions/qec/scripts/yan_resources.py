"""Yan et al., PMLR 306, Table 2. Count retained TCN MACs, bound layerwise clocks."""
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results/yan-resources-20261215"
# distance: (pruning %, reported MACs, half last digit, VP1802 cycles, VP1902 cycles)
PAPER = {3: (80, 983000, 500, 20, 10), 5: (70, 5500000, 50000, 75, 35),
         7: (80, 36700000, 50000, 486, 195), 9: (80, 59000000, 50000, 779, 314)}
PE = {"VP1802": 84022, "VP1902": 211507}


def measure(source):
    """Trace a single inference. No trained weights are needed for dimensions."""
    import torch
    source = source.resolve()
    meta = json.loads((ROOT / "results/yan-tables-20261211/run.json").read_text())
    for name, digest in meta["source_sha256"].items():
        if hashlib.sha256((source / "qec_decoder" / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"author source mismatch: {name}")
    sys.path.insert(0, str(source))
    import qec_decoder as author
    from qec_decoder.compression import apply_global_l1_pruning, get_prunable_modules
    if Path(author.__file__).resolve().parent != source / "qec_decoder":
        raise ValueError("unexpected package location")
    torch.set_num_threads(1)
    rows = []
    for d, (prune, *_) in PAPER.items():
        torch.manual_seed(17)
        circuit = author.make_surface_code_circuit(d, d, .005)
        model = author.TCNDecoder(1, d, d, circuit, ratio=.5 if d < 7 else 1.).eval()
        count = sum(p.numel() for p in model.parameters())
        modules = dict(get_prunable_modules(model, protect_last_layer=False))
        apply_global_l1_pruning(model, prune/100)
        layers = []

        def hook(layer, args, out):
            weights = layer.weight.numel()
            uses, remainder = divmod(out.numel(), layer.weight.shape[0])
            if remainder:
                raise ValueError("fractional weight reuse")
            mask = getattr(layer, "weight_mask", None)
            layers.append(dict(name=next(k for k, m in modules.items() if m is layer),
                               weights=weights, uses=uses, shape=list(out.shape),
                               retained=int(mask.sum()) if mask is not None else weights,
                               protected=mask is None))

        handles = [layer.register_forward_hook(hook) for layer in modules.values()]
        with torch.no_grad():
            model(torch.zeros((1, circuit.num_detectors)))
        for h in handles:
            h.remove()
        rows.append(dict(d=d, num_parameters=count, grid=model.get_arch_info()["input_shape"],
                         layers=layers))
    return dict(commit=meta["source_commit"], seed=17, rows=rows)


def ceildiv(a, b):
    return (a+b-1)//b


def cycles(n, layers, final, parallel):
    """Bounds valid even when the layerwise sparsities differ."""
    base = ceildiv(n, parallel) + ceildiv(final, parallel)
    return base * 11 / 10, (base + layers - 1) * 11 / 10


def compare(trace):
    d = trace["d"]
    prune, reported, delta, *clocks = PAPER[d]
    layers = trace["layers"]
    grid = trace["grid"]
    c = 32 if d < 7 else 64
    # Table 6: four spatial convolutions, two temporal convolutions and a projection.
    expected = [9*c*c, 9*c*c, 18*c*c, 36*c*c, 12*c*c, 12*c*c, 4*c*c, 2*c]
    if [l["weights"] for l in layers] != expected:
        raise ValueError("TCN differs from Table 6")
    spatial = grid["H"] * grid["W"]
    positions = spatial * grid["T"]
    if [l["uses"] for l in layers] != [positions]*7 + [1]:
        raise ValueError("shared-position assumption failed")
    if [l["protected"] for l in layers] != [False]*7+[True]:
        raise ValueError("unexpected pruning scope")
    final = expected[-1]
    retained = sum(l["retained"] for l in layers[:-1])
    if retained*100 != sum(expected[:-1])*(100-prune) or layers[-1]["retained"] != final:
        raise ValueError("wrong global mask size")
    rows = []
    for variant, length in (("author_grid", grid["T"]), ("table6_r", d)):
        volume = spatial * length
        macs = volume * retained + final
        row = dict(d=d, variant=variant, pruned_pct=prune, positions=volume,
                   retained_shared=retained, final=final, paper_macs=reported, macs=macs,
                   difference=macs-reported, within_rounding=abs(macs-reported)<=delta,
                   min_positions=ceildiv(reported-delta-final, retained),
                   max_positions=(reported+delta-final)//retained)
        for (platform, width), target in zip(PE.items(), clocks):
            low, high = cycles(macs-final, len(layers)-1, final, width)
            row[platform+"_paper"] = target
            row[platform+"_low"] = low
            row[platform+"_high"] = high
            row[platform+"_excluded"] = target+.5 < low or target-.5 > high
        rows.append(row)
    return rows


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source", type=Path)
    cli.add_argument("--outdir", type=Path, required=True)
    args = cli.parse_args()
    trace = measure(args.source) if args.source else json.loads((RESULTS / "layers.json").read_text())
    if [r["d"] for r in trace["rows"]] != list(PAPER):
        raise ValueError("expected all four distances")
    rows = [row for x in trace["rows"] for row in compare(x)]
    result = dict(paper_reproduced=False, scope="Table 2 TCN only, count mask entries, no QAT",
                  within_rounding={v: sum(r["within_rounding"] for r in rows if r["variant"]==v)
                                   for v in ("author_grid", "table6_r")},
                  cycle_test="outer bounds only, not fitted per-layer masks", comparison=rows)
    result["passed"] = all(r["within_rounding"] and
        not any(r[k+"_excluded"] for k in PE) for r in rows if r["variant"]=="author_grid")
    args.outdir.mkdir(parents=True, exist_ok=True)
    for key, obj in (("metrics", result), ("layers", trace)):
        (args.outdir / (key+".json")).write_text(json.dumps(obj, indent=2)+"\n")
    with (args.outdir / "comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    if not result["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
