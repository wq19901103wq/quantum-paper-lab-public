"""Independently check the 50 teacher-agreement counts with the authors' own CSV evaluator."""
import argparse
import json
import tempfile
from pathlib import Path

import pandas as pd

from decoder.pymatching.label_generator import LabelGenerator
from evaluation.adaptive_decoder import AdaptiveDecoder
from simulator.circuit_generator import CircuitGenerator
from gate_eval import infer, load_model
from gate_train import N, SEEDS, circuit, key, sample, stream


def check(work, upstream, archive):
    count = 0
    with tempfile.TemporaryDirectory() as tmp:
        for seed in SEEDS:
            name = key('repo', 7, 10, seed)
            c = CircuitGenerator(upstream/'configs/default.yaml').generate(7, 7, .001)
            assert c == circuit('repo', 7, 10)
            model = load_model(work/name, c.num_detectors, archive['fits'][name])
            for stage, kind in enumerate(('file', 'held')):
                x, _ = sample(c, N, stream(7, 10, seed, stage))
                label = LabelGenerator(c.detector_error_model()).generate_labels(x).ravel()
                pred, conf, _ = infer(model, x)
                p = Path(tmp)/'predictions.csv'
                pd.DataFrame(dict(confidence=conf.astype(float),
                                  correct=(pred == label).astype(int))).to_csv(p, index=False)
                decoder = AdaptiveDecoder(p)
                for row in archive['scores'][name][kind]['gate']:
                    result = decoder.evaluate(row['threshold'])
                    assert round((1-result['accuracy'])*N) == row['disagree']
                    assert round(result['matching_fraction']*N) == row['sent']
                    count += 1
    print('Author evaluator agreed on', count, 'routing and disagreement counts.')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--work', type=Path, required=True)
    ap.add_argument('--upstream', type=Path, required=True)
    ap.add_argument('--metrics', type=Path, required=True)
    args = ap.parse_args()
    check(args.work, args.upstream, json.loads(args.metrics.read_text()))
