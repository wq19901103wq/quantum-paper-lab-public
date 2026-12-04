"""Inspect saved QRM failures without replacing the four-pass experiment."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from qrm import plan, replay


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    cases, batch_count, first_failure = 0, 0, None
    # The first size has 100 small archived cases; no new sampling is needed.
    with gzip.open(args.input / 'cases.jsonl.gz', 'rt') as stream:
        for line in stream:
            case = json.loads(line)
            if case['width'] != 8:
                break
            state = np.array(case['initial'])
            for batch in case['batches']:
                sources = {tuple(m[1]) for m in batch['moves']}
                rows = {r for r, _ in sources}
                columns = {c for _, c in sources}
                picked = {(r, c) for r in rows for c in columns if state[r, c] >= 0}
                if picked != sources:
                    raise AssertionError('Cartesian AOD selection picks unintended atoms')
                state = replay(state, [batch])
                batch_count += 1
            np.testing.assert_array_equal(state, case['final'])
            cases += 1
            if (first_failure is None and not case['defect_free']
                    and case['quadrant_count_capacity'] == case['target_sites']):
                extended = plan(np.array(case['initial']) >= 0, case['target_side'], 64)
                np.testing.assert_array_equal(
                    replay(extended['initial'], extended['batches']), extended['final'])
                final = (extended['final'] >= 0).astype(int)
                first_failure = dict(trial=case['trial'], seed=case['seed'],
                    atoms_per_quadrant=case['atoms_per_quadrant'],
                    initial_occupancy=(np.array(case['initial']) >= 0).astype(int).tolist(),
                    final_occupancy=final.tolist(),
                    filled_after_original_four=case['filled'],
                    filled_after_64=extended['progress'][-1]['filled'],
                    unchanged_occupancy=np.array_equal(final, np.array(case['final']) >= 0),
                    extended_progress=extended['progress'],
                    selection_rule='first archived width-8 failure with adequate quadrant counts')
    if first_failure is None:
        raise AssertionError('expected archived failure not found')
    metrics = dict(paper_reproduced=False, reused_cases=cases,
        aod_cartesian_batches_checked=batch_count, first_failure=first_failure,
        scope='Post-hoc local-policy diagnostic; no new statistical sample or author schedule',
        interpretation='Adequate counts do not ensure fill. This case stays at 15/16 even after 64 passes; the vacancy lacks an inward row/column donor.',
        input_metrics_sha256=hashlib.sha256((args.input/'metrics.json').read_bytes()).hexdigest())
    (args.output/'metrics.json').write_text(json.dumps(metrics, indent=2)+'\n')
    (args.output/'run.json').write_text(json.dumps(dict(status='passed', exit_code=0,
        paper_reproduced=False, command=[sys.executable, *sys.argv], scope=metrics['scope'],
        source_sha256={name:hashlib.sha256((Path(__file__).parent/name).read_bytes()).hexdigest()
            for name in ('qrm.py', 'diagnose_qrm.py')}), indent=2)+'\n')
    print(json.dumps({k:v for k,v in metrics.items() if k!='first_failure'}), flush=True)
    print('first failure', first_failure['trial'], 'four/64-pass filled',
          first_failure['filled_after_original_four'], first_failure['filled_after_64'])


if __name__ == '__main__':
    main()
