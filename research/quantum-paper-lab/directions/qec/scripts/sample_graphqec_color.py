"""Replay the three TCd3 decoders on the initial release's common grid."""
import argparse
import csv
import hashlib
import json
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

import numpy as np
import torch

from graphqec_cpu import install

COMMIT = "51c40743d9cb83a468c4512e34752ea807f1ce21"
MODEL = "1eae6aa6f64775173fafe059b99780cae5a0cad89366d36f25a2f3377be0fd17"
INITIAL = "b1cab7acaafb7eb2b128b566cd14d606c5185910c4380b2f17e97974e40028b5"
UPDATED = "a6868e63985e56ca97005e77799d8d8005ed8c8b7a2ae07ca65bcbdb21790d0b"
METHODS = ("GraphQEC", "BPOSD", "ConcatMatching")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def reference(file, updated=False):
    if digest(file.read_bytes()) != (UPDATED if updated else INITIAL):
        raise ValueError("unexpected accuracy table")
    with file.open() as f:
        rows = list(csv.DictReader(f))
    result = {}
    for line, r in enumerate(rows, 2):
        if r["profile"] != "[[7,1,3]]" or r["decoder"] not in METHODS:
            continue
        p, n, k = (("physical_error_rate", "total_sampled_shots", "failed_logical_qubits")
                   if updated else ("p", "sampled shots", "failed qubits"))
        key = r["decoder"], round(float(r[p]), 4)
        if key in result or int(r["rmax"]) != 2:
            raise ValueError(key)
        result[key] = dict(line=line, shots=int(r[n]), errors=int(r[k]))
    return result


def load_network(code, root, path):
    from graphqec.decoder.nn import get_model
    from safetensors.torch import load_file
    if digest(path.read_bytes()) != MODEL:
        raise ValueError("wrong TCd3 checkpoint")
    cfg = json.loads((root/"configs/benchmark/repro/TCd3_acc_release.json").read_text())
    cfg["decoder"].pop("chkpt")
    graph = code.get_tanner_graph().to(torch.device("cpu"))
    model = get_model(tanner_graph=graph, regional_compile=False, **cfg["decoder"])
    weights = {k.removeprefix("_orig_mod."): v for k, v in load_file(path).items()}
    for name in ("data_to_check", "data_to_logical"):
        if name in weights:
            torch.testing.assert_close(weights.pop(name), torch.as_tensor(getattr(graph[...], name)),
                                       rtol=0, atol=0)
    model.load_state_dict(weights, strict=True)
    model.eval()
    return model


def decoder(method, code, dem, model):
    if method == "GraphQEC":
        return lambda s: model.decode(s, batch_size=125)
    if method == "ConcatMatching":
        from graphqec.decoder.concat_matching import ConcatMatching
        cm = ConcatMatching([dem], [code.get_check_colors(2)], [code.get_check_basis(2)],
                            code.logical_basis)
        return lambda s: cm.decode(s, batch_size=10000)
    # Use the upstream worker's constructor and parity readout in one process.
    from graphqec.decoder.bposd import BPOSD, _create_decoder
    bp = BPOSD(dem, max_iter=3000, osd_order=10, n_process=1)
    d = dem.num_detectors

    def decode(s):
        b = _create_decoder(bp.detector_graphs[d], bp.priors[d], 3000, 10, 1)
        errs = np.stack([b.decode(row) for row in s]).astype(np.int8)
        return ((errs @ bp.obs_graphs[d].T) % 2).astype(bool)
    return decode


def sample(method, dem, shots, decode, cache):
    """Memoize predictions only. Never collapse the sampled logical truth."""
    parts = []
    nn = method == METHODS[0]
    if nn:
        sampler = dem.compile_sampler(seed=424242)
    for pos in range(0, shots, 80000 if nn else 10000):
        if not nn:
            sampler = dem.compile_sampler(seed=424242 + pos // 10000)
        parts.append(sampler.sample(min(80000 if nn else 10000, shots-pos))[:2])
    s, y = (np.concatenate(xs) for xs in zip(*parts))
    d = dem.num_detectors
    if s.shape != (shots, d) or y.shape != (shots, 1) or d > 18:
        raise ValueError("TCd3 detector or observable shape changed")
    codes = s.astype(np.int32) @ (1 << np.arange(d, dtype=np.int32))
    unique, first = np.unique(codes, return_index=True)
    unseen = cache[unique] < 0
    if unseen.any():
        pred = decode(s[first[unseen]])
        if pred.shape != (int(unseen.sum()), 1):
            raise ValueError(pred.shape)
        cache[unique[unseen]] = pred[:, 0]
    decoded = cache[codes].astype(bool)
    direct = decode(s[:1000])
    if not np.array_equal(decoded[:1000, None], direct):
        raise ValueError("direct and cached decoding disagree")
    errors = decoded != y[:, 0]
    return dict(shots=shots, errors=int(errors.sum()), distinct=len(unique),
                new=int(unseen.sum()), checked=len(direct), detectors=d,
                dem_sha256=digest(str(dem).encode()), predictions_sha256=digest(decoded.tobytes()),
                input_sha256=digest(s.tobytes()+y.tobytes()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("upstream", "checkpoint", "initial", "updated", "output"):
        parser.add_argument("--"+arg, required=True, type=Path)
    a = parser.parse_args()
    root = a.upstream.resolve()
    git = ["git", "-C", str(root)]
    if (subprocess.check_output(git+["rev-parse", "HEAD"], text=True).strip() != COMMIT
            or subprocess.check_output(git+["status", "--porcelain", "--untracked-files=no"])):
        raise ValueError("expected clean author checkout")
    sys.path.insert(0, str(root))
    install()
    from graphqec.qecc import get_code
    env = {k: version(k) for k in ("torch", "numpy", "stim", "ldpc", "pymatching",
                                   "scipy", "einops", "safetensors")}
    for k, v in dict(stim="1.15.0", ldpc="2.3.6", pymatching="2.2.2", torch="2.5.1").items():
        if env[k] != v:
            raise ValueError(env)
    torch.set_num_threads(2)
    original, updated = reference(a.initial), reference(a.updated, True)
    zx = get_code("TriangleColorCode", profile_name="[[7,1,3]]", check_basis="ZX")
    z = get_code("TriangleColorCode", profile_name="[[7,1,3]]", check_basis="Z")
    model = load_network(zx, root, a.checkpoint)
    rows = []
    data = dict(upstream=COMMIT, checkpoint=MODEL, initial=INITIAL, updated=UPDATED,
                environment=env, parameters=sum(x.numel() for x in model.parameters()), rows=rows)
    for method in METHODS:
        code = z if method == "BPOSD" else zx
        cache = np.full(1 << 18, -1, dtype=np.int8)
        for i in range(2, 16):
            p = i/2000
            dem = code.get_dem(2, physical_error_rate=p)
            if method != METHODS[0]:  # baseline weights depend on physical error rate
                cache.fill(-1)
            ref = original[method, p]
            result = sample(method, dem, ref["shots"], decoder(method, code, dem, model), cache)
            rows.append(dict(method=method, p=p, original=ref, v2=updated.get((method, p)), **result))
            print(method, p, result["shots"], result["errors"], result["new"], flush=True)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(data, indent=2)+"\n")


if __name__ == "__main__":
    main()
