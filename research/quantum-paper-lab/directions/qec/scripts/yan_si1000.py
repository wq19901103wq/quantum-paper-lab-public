"""Yan et al., Table 20. Test the four Stim noise slots specified in protocol.md."""
import argparse
import csv
import json
import math
import statistics
from pathlib import Path

import pymatching
import stim

from decoder_metrics import logical_error_counts

# Published p.33: rows in decreasing order of p_base. All rates in percent.
PAPER = {
    5: ((2.84, .08), (1.28, .02), (.39, .01), (.05, .00)),
    7: ((2.17, .05), (.72, .01), (.14, .00), (.01, .00)),
}
BUDGET = {4: 50_000, 3: 200_000, 2: 500_000, 1: 5_000_000}
CHUNK = 10_000


def circuit(distance, p):
    return stim.Circuit.generated(
        "surface_code:rotated_memory_z", distance=distance, rounds=distance,
        after_clifford_depolarization=p, after_reset_flip_probability=2*p,
        before_round_data_depolarization=2*p, before_measure_flip_probability=5*p)


def trial(code, decoder, seed, shots):
    sampler = code.compile_detector_sampler(seed=seed)
    errors = 0
    for offset in range(0, shots, CHUNK):
        syndromes, truth = sampler.sample(min(shots-offset, CHUNK), separate_observables=True)
        errors += logical_error_counts(decoder.decode_batch(syndromes), truth)['errors']
    return dict(seed=seed, shots=shots, errors=errors, ler_pct=100*errors/shots)


def summary(d, k, trials):
    m, sd = PAPER[d][4-k]
    n = BUDGET[k]
    if len(trials) != 3 or len({x['seed'] for x in trials}) != 3 or any(
            x['shots'] != n or not 0 <= x['errors'] <= n for x in trials):
        raise ValueError("three complete independent runs required")
    rates = [100*x['errors']/n for x in trials]
    margin = .005 + 3*math.sqrt((sd**2 + m*(100-m)/n)/3)
    delta = statistics.mean(rates)-m
    return dict(distance=d, p_base=k/1000, shots_per_trial=n, paper_pct=m,
                paper_sd_pct=sd, mean_pct=statistics.mean(rates),
                sd_pct=statistics.stdev(rates), delta_pp=delta,
                margin_pp=margin, within=abs(delta) <= margin)


def run():
    results = []
    for d in PAPER:
        for k, n in BUDGET.items():
            code = circuit(d, k/1000)
            decoder = pymatching.Matching.from_detector_error_model(
                code.detector_error_model(decompose_errors=True))
            trials = [trial(code, decoder, 2026121500 + 100*d + 10*k+i, n)
                      for i in (1, 2, 3)]
            row = summary(d, k, trials)
            print(row, flush=True)
            results.append(dict(**row, trials=trials))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    path = parser.parse_args().output
    path.parent.mkdir(exist_ok=True, parents=True)
    rows = run()
    data = dict(paper_reproduced=False, scope="Table 20 MWPM, four-slot mapping",
                shots=sum(t['shots'] for r in rows for t in r['trials']),
                within=sum(r['within'] for r in rows), rows=rows)
    path.write_text(json.dumps(data, indent=2)+'\n')
    with path.with_name("comparison.csv").open('w', newline='') as f:
        writer = csv.DictWriter(f, [k for k in rows[0] if k != 'trials'],
                                extrasaction='ignore', lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
