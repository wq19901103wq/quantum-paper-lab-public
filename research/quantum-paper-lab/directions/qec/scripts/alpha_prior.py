"""Check two leakage priors against paired observations, independently of the PDF."""
import argparse
import gzip
import json
from pathlib import Path
from statistics import median
import struct

from alpha_readout import analytic

INPUT = Path(__file__).resolve().parents[1]/'results/alpha-readout-20261215/prior.gz'


def recover(p):
    """Invert the conditional state-1 probability, which does not depend on w2."""
    if not .1 <= p <= .9:
        raise ValueError('Outside the preselected probability interval')
    lo, hi = 0., 1.
    for _ in range(42):
        z = (lo+hi)/2
        if analytic(z, 1)*(1-p) < p*analytic(z, 0):
            lo = z
        else:
            hi = z
    return (lo+hi)/2


def analyze(src):
    groups = []
    for split, count in [('train', 4096), ('eval', 1024), ('test', 2048)]:
        meta = json.loads(src.readline())
        if meta['split'] != split or meta['total'] != count*25*8:
            raise ValueError('Wrong shard')
        inferred, errors = [], {.005: [], .001: []}
        if groups:
            # Secondary check only. Never re-estimate the training prior on later splits.
            errors[groups[0]['median_prior']] = []
        previous = -1
        for _ in range(meta['n']):
            index, p, q = struct.unpack('<Iff', src.read(12))
            if not previous < index < meta['total']:
                raise ValueError('Duplicate or out of range')
            previous = index
            z = recover(p)
            if not (0 < q < 1):
                continue
            a, b, c = [analytic(z, s) for s in range(3)]
            ratio = 2*c/(a+b)
            inferred.append(q/(q+(1-q)*ratio))
            for w, values in errors.items():
                prediction = w*ratio/(1-w+w*ratio)
                values.append(abs(prediction/q-1))
        meta.update(invalid_post2=meta['n']-len(inferred), median_prior=median(inferred),
                    min_prior=min(inferred), max_prior=max(inferred),
                    candidates={str(w): dict(within_1pct=sum(v <= .01 for v in values),
                                             median_relative_error=median(values),
                                             max_relative_error=max(values))
                                for w, values in errors.items()})
        groups.append(meta)
    if src.read(1):
        raise ValueError('Trailing data')
    return groups


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    with gzip.open(INPUT, 'rb') as src:
        groups = analyze(src)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(groups, indent=2, allow_nan=False)+'\n')
