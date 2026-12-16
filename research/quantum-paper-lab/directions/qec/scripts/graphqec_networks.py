"""Combine complete neural prediction blocks with the classical Table 1 columns."""

import argparse
import ast
import hashlib
import json
from pathlib import Path
import re

from graphqec_bp import (
    UPSTREAM,
    DISTANCES,
    DATA,
    archived,
    analyze as baselines,
    compare,
    save,
)

HERE = DATA.parent / "graphqec-networks-20261216"
SAMPLER = Path(__file__).with_name("sample_graphqec_large.py")


def manifest():
    # Offline aggregation never imports Torch or the external training code.
    (assignment,) = [
        s
        for s in ast.parse(SAMPLER.read_text()).body
        if isinstance(s, ast.Assign)
        and isinstance(s.targets[0], ast.Name)
        and s.targets[0].id == "MANIFEST"
    ]
    return ast.literal_eval(assignment.value)


def aggregate(folder, d):
    parts = []
    for f in folder.glob(f"nn{d}-*.json"):
        part = json.loads(f.read_text())
        if type(part["index"]) is not int or f.name != f"nn{d}-{part['index']}.json":
            raise ValueError("network block stored under the wrong index")
        parts.append(part)
    if not parts or any(x["meta"] != parts[0]["meta"] for x in parts):
        raise ValueError("missing or inconsistent network metadata")
    return dict(
        meta=parts[0]["meta"],
        blocks=sorted(
            [
                dict(
                    index=r["index"],
                    errors=r["errors"],
                    predictions_sha256=r["predictions_sha256"],
                )
                for r in parts
            ],
            key=lambda r: r["index"],
        ),
    )


def check(d, record):
    meta = record["meta"]
    shots, config, weights = manifest()[d]
    n = (3 * d * d + 1) // 4
    expected = dict(
        d=d,
        seed=424242,
        shots=shots,
        config=config,
        checkpoint=weights,
        parameters={7: 11_085_429, 9: 28_028_273, 11: 28_039_793}[d],
        detectors=(n - 1) * d,
        upstream=UPSTREAM,
        implementation=hashlib.sha256(SAMPLER.read_bytes()).hexdigest(),
        environment=dict(
            numpy="1.26.4",
            stim="1.15.0",
            torch="2.5.1",
            scipy="1.12.0",
            einops="0.8.1",
            safetensors="0.8.0",
        ),
    )
    if any(meta.get(k) != v for k, v in expected.items()):
        raise ValueError(
            "unexpected checkpoint, environment, number of rounds or budget"
        )
    blocks = record["blocks"]
    if len(blocks) != shots // 1000 or any(
        type(r["index"]) is not int or r["index"] != i for i, r in enumerate(blocks)
    ):
        raise ValueError("incomplete or repeated network blocks")
    if any(
        type(r["errors"]) is not int or not 0 <= r["errors"] <= 1000 for r in blocks
    ):
        raise ValueError("invalid block count")
    hashes = [r["predictions_sha256"] for r in blocks] + [
        meta[k] for k in ("input_sha256", "dem_sha256")
    ]
    if not all(re.fullmatch("[a-f0-9]{64}", h) for h in hashes):
        raise ValueError("invalid prediction or input digest")
    return compare(d, "GraphQEC", shots, sum(r["errors"] for r in blocks))


def analyze(data=HERE, cache=None):
    classical = baselines()["comparison"]
    rows = []
    for d in DISTANCES:
        if d <= 5:
            net = archived(d, "GraphQEC")
        else:
            f = data / f"nn{d}.json"
            raw = aggregate(cache, d) if cache else json.loads(f.read_text())
            net = check(d, raw)
            if cache:
                data.mkdir(parents=True, exist_ok=True)
                f.write_text(json.dumps(raw, indent=2, allow_nan=False) + "\n")
        rows.append(net)
        rows.extend(r for r in classical if r["d"] == d)
    networks = [r for r in rows if r["method"] == "GraphQEC"]
    return dict(
        paper_reproduced=False,
        new_shots=sum(r["shots"] for r in networks if r["d"] > 5),
        training=False,
        network_within=sum(r["within"] for r in networks),
        total_within=sum(r["within"] for r in rows),
        total_shots=sum(r["shots"] for r in rows),
        network_lowest=[
            r["d"]
            for r in networks
            if r["local"] < min(b["local"] for b in classical if b["d"] == r["d"])
        ],
        comparison=rows,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, default=HERE)
    p.add_argument(
        "--cache",
        type=Path,
        help="Merge the raw 1000-shot blocks beside the requested output",
    )
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    save(
        analyze(args.output.parent if args.cache else args.data, args.cache),
        args.output,
    )
