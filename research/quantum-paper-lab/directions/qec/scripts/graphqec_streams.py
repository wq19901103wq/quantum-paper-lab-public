"""Replay detector and logical inputs for the five BB72 cross-version comparisons."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from graphqec_tail import CONFIG, COMMIT, band

RATES = (.0035, .004, .0045, .005, .0075)
SEEDS = range(424242, 424250)


def replay(upstream):
    if subprocess.check_output(["git", "-C", upstream, "rev-parse", "HEAD"], text=True).strip() != COMMIT:
        raise ValueError("wrong GraphQEC revision")
    if band.read(upstream / "configs/benchmark/bposd_acc/BB72.json") != CONFIG:
        raise ValueError("wrong BB72 configuration")
    sys.path.insert(0, str(upstream.resolve()))
    from graphqec.qecc import get_code
    import stim
    spec = CONFIG["code"].copy()
    code = get_code(spec.pop("code_type"), **spec)
    contexts = []
    for p in RATES:
        dem = code.get_dem(5, physical_error_rate=p)
        ranks = []
        for seed in SEEDS:
            syn, obs, _ = dem.compile_sampler(seed=seed).sample(10000)
            if syn.shape != (10000, 252) or obs.shape != (10000, 12):
                raise ValueError("wrong detector or observable shape")
            ranks.append(dict(seed=seed, syndrome=hashlib.sha256(syn.tobytes()).hexdigest(),
                              observables=hashlib.sha256(obs.tobytes()).hexdigest()))
        contexts.append(dict(stim=stim.__version__, shots_per_rank=10000, p=p,
                             detectors=252, observables=12, ranks=ranks))
    return contexts


def inputs(data, version):
    if [r["p"] for r in data] != list(RATES):
        raise ValueError("wrong grid")
    out = {}
    for record in data:
        if (record["stim"], record["detectors"], record["observables"],
            record["shots_per_rank"]) != (version, 252, 12, 10000):
            raise ValueError("unexpected sampler")
        ranks = record["ranks"]
        if [r["seed"] for r in ranks] != list(SEEDS):
            raise ValueError("unexpected seeds")
        digests = [(r["syndrome"], r["observables"]) for r in ranks]
        if len(set(digests)) != len(SEEDS) or any(len(bytes.fromhex(v)) != 32 for pair in digests for v in pair):
            raise ValueError("invalid or duplicate input digests")
        out[record["p"]] = digests
    return out


def match(folder):
    a = inputs(band.read(folder / "stim116.json"), "1.16.0")
    b = inputs(band.read(folder / "stim115.json"), "1.15.0")
    def hist(*sources):
        return {r["p"]: [k["wrong_bits_histogram"] for k in r["ranks"]]
                for source in sources for r in band.read(source / "metrics.json")["records"]}
    ah = hist(band.BAND / "raw", band.BAND / "table1", band.HIGH)
    bh = hist(band.BAND / "locked", folder / "raw")
    rows = []
    for p in RATES:
        pairs = [(i, a[p].index(d)) for i, d in enumerate(b[p]) if d in a[p]]
        rows.append(dict(p=p, matched=len(pairs), same_histogram=sum(bh[p][i] == ah[p][j] for i,j in pairs),
                         locked_to_other=pairs))
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--upstream", type=Path)
    group.add_argument("--folder", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    data = replay(args.upstream) if args.upstream else match(args.folder)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(data, indent=2)+"\n")
