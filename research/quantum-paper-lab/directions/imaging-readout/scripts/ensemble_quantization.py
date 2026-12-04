"""Author frozen-model int8 comparison, including packed weights.

Only the sample-independent histogram is chunked. All 10000 trajectories
remain together at every dynamic quantized Linear layer, as in plots.ipynb.
"""
import argparse
import copy
import io
import json
import platform
import resource
import sys
import time
from pathlib import Path

import numpy as np
import torch

from ensemble_author_inference import load_neural_classes, sha


class HistogramChunks(torch.nn.Module):
    def __init__(self, layer, size):
        super().__init__()
        self.layer, self.size = layer, size

    def forward(self, x):
        return torch.cat([self.layer(y) for y in x.split(self.size)], dim=0)


def tensor_storage(value):
    """Tensor payload and quantization metadata, not process/runtime memory."""
    payload = metadata = 0
    if isinstance(value, torch.Tensor):
        payload = value.numel()*value.element_size()
        if value.is_quantized:
            if value.qscheme() in (torch.per_tensor_affine, torch.per_tensor_symmetric):
                metadata = 16  # scale float64 and zero-point int64
            else:
                metadata = sum(t.numel()*t.element_size() for t in
                               (value.q_per_channel_scales(), value.q_per_channel_zero_points()))+8
    elif isinstance(value, dict):
        for v in value.values():
            p, m = tensor_storage(v)
            payload += p
            metadata += m
    elif isinstance(value, (tuple, list)):
        for v in value:
            p, m = tensor_storage(v)
            payload += p
            metadata += m
    return payload, metadata


def model_size(model):
    naive = sum(t.numel()*t.element_size() for t in
                list(model.parameters())+list(model.buffers()))
    state = model.state_dict()
    payload, metadata = tensor_storage(state)
    stream = io.BytesIO()
    torch.save(state, stream)
    return dict(parameters_and_buffers_bytes=naive, state_tensor_payload_bytes=payload,
                quantization_metadata_bytes=metadata, serialized_state_dict_bytes=stream.tell(),
                author_printed_MB=naive/1024**2, author_printed_kB=naive/1024**2*1000)


def bounded_histogram(model, size):
    for member in model.models:
        layer = member.hidden_layers[0]
        assert type(layer).__name__ == 'SoftHistogramLayer'
        member.hidden_layers[0] = HistogramChunks(layer, size)
    return model


def timing(model, raw, repeats):
    records = []
    for n in range(1, 10):
        x = torch.from_numpy(np.array(raw[0, :n], dtype=np.float32))
        elapsed = []
        # No explicit warmup, following the author's 20 calls per batch size.
        for _ in range(repeats):
            start = time.perf_counter()
            # Match the author's NN_inference wrapper, including .to and no_grad.
            batch = x.to('cpu')
            with torch.no_grad():
                model(batch)
            elapsed.append(time.perf_counter()-start)
        records.append(dict(trajectories=n, mean_seconds=float(np.mean(elapsed)),
                            median_seconds=float(np.median(elapsed)), raw_seconds=elapsed))
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'data', 'labels', 'models-root', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--threads', type=int, default=1)
    parser.add_argument('--histogram-chunk', type=int, default=128)
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=args.resume)
    start = time.perf_counter()
    torch.set_num_threads(args.threads)
    assert 'qnnpack' in torch.backends.quantized.supported_engines
    torch.backends.quantized.engine = 'qnnpack'
    omissions = load_neural_classes(args.source.resolve())
    ids = dict(clean='m-f0c9f1655f5d4c909e65c84d3f32e10b',
               noisy_memory_benchmark='m-47efdcffdd96488385fe2ce39f68b7ee')
    paths = {n: args.models_root/'317560054260808253/models'/i/'artifacts/data/model.pth'
             for n, i in ids.items()}
    raw = np.load(args.data, mmap_mode='r')
    labels = np.load(args.labels)
    assert raw.shape == (40, 10000, 48) and labels.shape == (40,)
    identity = dict(input_hashes={n: sha(p) for n, p in paths.items()},
                    data_sha256=sha(args.data), labels_sha256=sha(args.labels),
                    torch=torch.__version__, engine='qnnpack', threads=args.threads,
                    histogram_chunk=args.histogram_chunk, linear_batch_size=10000,
                    source_hashes={n: sha(args.source/'ml'/n) for n in ('models.py', 'layers.py')})
    ident_path = args.output/'identity.json'
    if ident_path.exists():
        assert json.loads(ident_path.read_text()) == identity
    else:
        ident_path.write_text(json.dumps(identity, indent=2))
    sizes, timings, checks, records = {}, {}, {}, []
    for name, path in paths.items():
        model = torch.load(path, map_location='cpu', weights_only=False).eval()
        quantized = torch.ao.quantization.quantize_dynamic(model, {torch.nn.Linear}, dtype=torch.qint8)
        sizes[name] = {n: model_size(m) for n, m in [('float32', model), ('int8', quantized)]}
        print(json.dumps(dict(model=name, storage=sizes[name])), flush=True)
        if name != 'clean':
            continue
        with torch.no_grad():
            for mode, original in [('float32', model), ('int8', quantized)]:
                timing_path = args.output/f'timing-{mode}.json'
                if timing_path.exists():
                    timings[mode] = json.loads(timing_path.read_text())
                else:
                    # Avoid an outer disabled-grad context during timed calls.
                    with torch.enable_grad():
                        timings[mode] = timing(original, raw, 20)
                    timing_path.write_text(json.dumps(timings[mode], indent=2))
                bounded = bounded_histogram(copy.deepcopy(original), args.histogram_chunk)
                x = torch.from_numpy(np.array(raw[20, :257], dtype=np.float32))
                expected, actual = original(x), bounded(x)
                checks[mode] = max(float((a-b).abs().max()) for a, b in zip(actual, expected))
                for a, b in zip(actual, expected):
                    torch.testing.assert_close(a, b, rtol=1e-6, atol=1e-6)
                for k, delta in enumerate(labels):
                    point_path = args.output/f'{mode}-{k:02d}.npz'
                    meta_path = point_path.with_suffix('.json')
                    if point_path.exists() and meta_path.exists():
                        row = json.loads(meta_path.read_text())
                    else:
                        x = torch.from_numpy(np.array(raw[k], dtype=np.float32))
                        begin = time.perf_counter()
                        mu, var = bounded(x)
                        elapsed = time.perf_counter()-begin
                        assert torch.isfinite(mu).all() and torch.isfinite(var).all()
                        err = mu.double().ravel().numpy()-delta
                        # Keep the original float32 RMSELoss (including 1e-8).
                        paper_rmse = ((mu-torch.tensor(delta, dtype=torch.float32))**2).mean().add(1e-8).sqrt()
                        row = dict(mode=mode, point=k, delta=float(delta), samples=10000,
                                   rmse=float(paper_rmse), rmse_float64=float(np.sqrt(np.mean(err**2))),
                                   bias=float(err.mean()), inference_seconds=elapsed)
                        with (args.output/'point.tmp').open('wb') as f:
                            np.savez_compressed(f, mean=mu.numpy(), variance=var.numpy())
                        (args.output/'point.tmp').replace(point_path)
                        meta_path.write_text(json.dumps(row, indent=2))
                    records.append(row)
                    print(json.dumps(row), flush=True)
                    (args.output/'progress.json').write_text(json.dumps(row, indent=2))
    metrics = dict(primary_metric='Per-detuning RMSE with author epsilon 1e-8; gamma=1',
                   records=records, model_storage=sizes, timings=timings,
                   histogram_chunk_max_abs_difference=checks,
                   mean_point_rmse={m: float(np.mean([r['rmse'] for r in records if r['mode']==m]))
                                    for m in ('float32', 'int8')}, paper_reproduced=False)
    (args.output/'metrics.json').write_text(json.dumps(metrics, indent=2))
    run = dict(status='passed', command=sys.argv, paper_reproduced=False, identity=identity,
               scope='Frozen author weights: clean ensemble float32/INT8 accuracy, CPU timing, and packed model storage',
               source_commit='b1affcb7c6033c2c6a18d5e772130c730afae471',
               source_url='https://github.com/amanuelanteneh/ensemble-param-est',
               paper_version='https://arxiv.org/html/2509.10756v3',
               compatibility_omissions=omissions, platform=platform.platform(), numpy=np.__version__,
               current_invocation_wall_seconds=time.perf_counter()-start,
               peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024),
               limitations=['Frozen author weights; no training', 'Author quantization backend not recorded; qnnpack used locally',
                            'Concurrent jobs affect timing; no isolated machine speed claim',
                            'Tensor payload and serialized state are storage, not runtime memory',
                            'Only sample-independent histogram is chunked; full 10000 batch retained for all Linear layers',
                            'Timing uses clean model; author memory cells switch to noisy-training model'])
    (args.output/'run.json').write_text(json.dumps(run, indent=2))


if __name__ == '__main__':
    main()
