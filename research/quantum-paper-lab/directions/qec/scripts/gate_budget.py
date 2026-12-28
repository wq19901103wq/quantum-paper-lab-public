"""Post hoc. Freeze the trained d=7 models and compare at the published routed count."""
import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import pymatching
import torch

from gate_eval import infer, load_model, route
from gate_train import N, SEEDS, circuit, digest, key, sample, stream


def at_count(y, pred, conf, mwpm, k):
    # Fall back for exactly k samples. Also bound every assignment at a tied cut.
    order = np.argsort(conf, kind='stable')
    cutoff = conf[order[k-1]]
    improvement = (pred != y).astype(int) - (mwpm != y).astype(int)
    tied = np.sort(improvement[conf == cutoff])
    take = int(k - (conf < cutoff).sum())
    remain = int((pred != y).sum() - improvement[conf < cutoff].sum())
    return dict(sent=k, cutoff=float(cutoff), ties=len(tied), take=take,
                wrong=int((pred != y).sum() - improvement[order[:k]].sum()),
                best_tie=int(remain-tied[-take:].sum()), worst_tie=int(remain-tied[:take].sum()))


@torch.no_grad()
def online(model, x, graph, pred, expected):
    """Single-shot public API loop with a prebuilt graph. Include the branch and prediction."""
    entries = torch.tensor(x, dtype=torch.float32)
    out = np.empty(len(x), dtype=np.uint8)
    times = {}
    for policy in ('neural', 'gate', 'matching'):
        start = perf_counter()
        for i in range(len(x)):
            if policy != 'matching':
                confidence, label = model(entries[i:i+1]).softmax(1).max(1)
                if policy == 'neural' or confidence.item() >= .95:
                    out[i] = label.item()
                    continue
            out[i] = graph.decode(x[i])[0]
        times[policy] = dict(seconds=perf_counter()-start,
                             differs_from_batch=int((out != (pred if policy == 'neural' else expected[policy])).sum()))
    return times


def run(work, archive, output):
    torch.set_num_threads(1)
    records = {}
    for mode in ('paper', 'repo'):
        c = circuit(mode, 7, 10)
        graph = pymatching.Matching.from_detector_error_model(c.detector_error_model())
        for seed in SEEDS:
            name = key(mode, 7, 10, seed)
            model = load_model(work/name, c.num_detectors, archive['fits'][name])
            records[name] = {}
            for stage, group in enumerate(('file', 'held')):
                x, y = sample(c, N, stream(7, 10, seed, stage))
                pred, conf, _ = infer(model, x)
                teacher = graph.decode_batch(x)[:, 0]
                if group in archive['scores'][name]:
                    src = archive['scores'][name][group]
                    assert digest(x, y) == src['samples_sha256']
                    assert route(y, pred, conf, teacher, .95) == src['gate'][-1]
                selected = conf < .95
                actual = pred.copy()
                actual[selected] = graph.decode_batch(x[selected])[:, 0]
                assert np.array_equal(actual, np.where(selected, teacher, pred))
                item = records[name][group] = dict(
                    nn_wrong=int((pred != y).sum()), mwpm_wrong=int((teacher != y).sum()),
                    threshold=route(y, pred, conf, teacher, .95),
                    budgets=[at_count(y, pred, conf, teacher, k) for k in (3093, 3095)])
                if group == 'held' and seed == 42:
                    item['online'] = online(model, x, graph, pred, {'gate': actual, 'matching': teacher})
    output.write_text(json.dumps(records, indent=1)+'\n')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--work', type=Path, required=True)
    ap.add_argument('--results', type=Path, required=True)
    args = ap.parse_args()
    run(args.work, json.loads((args.results/'metrics.json').read_text()), args.results/'budget.json')
