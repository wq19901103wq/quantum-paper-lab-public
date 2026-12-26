"""Fig. 5a frozen fast-drift policies normalized by three explicitly different references."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from mot import MOT, GAMMA_MHZ
from mot_adaptation import ARCHIVE, INIT, MODES, N, RATES, RESULTS, condition, inputs, verify
from mot_limits import LAST, load_paper, replay, write

OUT = RESULTS/'mot-reference-20261226'
REF = INIT/'evaluations/episode-000200.json'


def rules(peak, mode, rate, offsets):
    """Keep the same loading peak when isolating the effect of compensating only the drift."""
    shift = np.sign(float(rate))*5*GAMMA_MHZ
    def command(value):
        return np.r_[np.full(24, np.clip(-value/50, 0, 1)), 1.]
    return dict(constant=command(peak), shifted=command(peak-shift),
                previous=condition(mode, rate, offsets)[1])


def normalized(value, reference, zero_value, zero_reference):
    if min(reference, zero_value, zero_reference) <= 0:
        return None
    return (value/reference)/(zero_value/zero_reference)


def run(source, out):
    env = MOT(source/'exp_MOT_dataset/FluoImgs7_results', None)
    env.observe = lambda: None
    peak = json.loads(REF.read_text())['reference_loading_detuning']
    u, noise = inputs()
    paper = load_paper(RESULTS/'mot-fig5a-20261211/drift-and-paper-curves.csv')
    with (ARCHIVE/'paired.csv').open() as f:
        data = list(csv.DictReader(f))
    if len(data) != N*len(RATES)*len(MODES):
        raise ValueError('Wrong number of old trials')
    summary, details, errors = [], [], []
    with np.load(ARCHIVE/'actions.npz', allow_pickle=False) as saved:
        for mode in MODES:
            cache = {}
            for rate in RATES:
                current = [r for r in data if r['mode'] == mode and r['rate'] == rate]
                if [int(r['trial']) for r in current] != list(range(N)):
                    raise ValueError('Mismatched trial IDs')
                total, _ = condition(mode, rate, u)
                policy, err = verify(env, saved[f'{mode}_{rate}'], total, noise)
                errors.append(err)
                key = np.sign(float(rate))
                actions = rules(peak, mode, rate, u)
                if key not in cache:
                    cache[key] = {k: np.array([replay(env, s, a, g)[2] for s, g in zip(total, noise)])
                                  for k, a in actions.items()}
                values = dict(policy=policy, **cache[key])
                for name, x in [('offset_MHz', total), ('final', policy), ('fixed', values['previous'])]:
                    stored = np.array([float(r[name]) for r in current])
                    if not np.allclose(x, stored, atol=1e-9, rtol=0):
                        raise ValueError('Reference or policy mismatch')
                means = {k: float(v.mean()) for k,v in values.items()}
                if rate == '0':
                    zero = means
                target = paper[str(float(rate))][LAST]/paper['0.0'][LAST]
                ratios = dict(raw=normalized(means['policy'],1.,zero['policy'],1.))
                for k in actions:
                    ratios[k] = normalized(means['policy'],means[k],zero['policy'],zero[k])
                summary.append(dict(mode=mode, rate=float(rate), paper=target, means=means,
                                    zeros={k:int(np.count_nonzero(v==0)) for k,v in values.items()},
                                    loading_MHz={k:float(-50*a[0]) for k,a in actions.items()},
                                    ratios=ratios,
                                    delta={k:None if v is None else v-target for k,v in ratios.items()}))
                details.extend([mode, rate, i, total[i], *[v[i] for v in values.values()]] for i in range(N))
    out.mkdir(exist_ok=True, parents=True)
    with (out/'trials.csv').open('w', newline='') as f:
        w=csv.writer(f, lineterminator='\n')
        w.writerow('mode rate trial offset_MHz policy constant shifted previous'.split())
        w.writerows(details)
    write(out/'metrics.json', dict(status='passed', paper_reproduced=False, trials=N,
                                   peak=peak, max_replay_error=max(errors), groups=summary))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--out', type=Path, default=OUT)
    args = p.parse_args()
    run(args.source, args.out)
