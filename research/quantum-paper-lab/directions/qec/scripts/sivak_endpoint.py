"""Bound the fraction of optimal suppression at epoch 500 in Sivak Fig. 5b."""
import argparse
from pathlib import Path

import numpy as np
from scipy.stats import beta
from scipy.stats.contingency import odds_ratio

from sivak_scaling import DATA, DISTANCES, read, write_csv
from sivak_static_analysis import RUN, load

READ_ERROR = 6e-5


def limits(k, m, n, alpha):
    """Upper limits on ideal/final failure odds ratio, final risk and L*/L."""
    if not (0 <= k <= n and 0 <= m <= n and n > 0 and 0 < alpha < 1):
        raise ValueError('Invalid binomial counts or tail probability')
    table = [[k, n-k], [m, n-m]]
    theta = odds_ratio(table, kind='conditional').confidence_interval(
        confidence_level=1-alpha, alternative='less').high
    f = beta.isf(alpha, m+1, n-m) if m < n else 1.
    # The inverse parity conversion is convex and zero at zero.
    # For theta < 1, L*/L <= f*/f = theta/(1-f+theta*f), increasing in both.
    ratio = theta/(1-f+theta*f) if theta < 1 and f < .5 else None
    return theta, f, ratio


def compare(source=RUN):
    """Keep all seven distances, with separate optimal references for each side."""
    runs, floors, _ = load(source, parameters=(30,))
    return paired_limits(floors, {d: runs[30, d][-1] for d in DISTANCES})


def paired_limits(floors, finals):
    paper = read(DATA, 'endpoints')
    if not np.array_equal(paper.d, list(DISTANCES)):
        raise ValueError('Expected one reference per distance')
    alpha = .05/(2*len(paper))
    rows = []
    for ref in paper:
        d = int(ref.d)
        opt, end = floors[d], finals[d]
        if opt.shots != end.shots or opt.seed == end.seed:
            raise ValueError('Expected equal sample sizes and distinct evaluation seeds')
        theta, f, ratio = limits(opt.failures, end.failures, end.shots, alpha)
        power = 2/(d+1)
        q = (ref.floor/ref.last)**power
        low = q*((1-READ_ERROR)/(1+READ_ERROR))**power
        upper = ratio**power if ratio is not None else None
        gap = 100*(low-upper) if upper is not None and upper < low else None
        rows.append(dict(d=d, shots_each=end.shots, ideal_failures=opt.failures,
                         final_failures=end.failures, tail=alpha, odds_upper=theta,
                         final_risk_upper=f, paper_q=q, paper_q_low=low,
                         local_q_upper=upper, gap_lower_pp=gap))
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--source', type=Path, default=RUN)
    args = parser.parse_args()
    write_csv(args.output, compare(args.source))
