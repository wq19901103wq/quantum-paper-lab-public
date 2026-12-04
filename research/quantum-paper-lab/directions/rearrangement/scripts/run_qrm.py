"""Run a declared QRM functional reconstruction; retain every input and move."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import platform
import sys
import time

import numpy as np
from qrm import plan, replay


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--trials', type=int, default=100)
    args = parser.parse_args()
    if args.trials < 1:
        parser.error('positive trials required')
    args.output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    records = []
    archive = args.output / 'cases.jsonl.gz'
    with gzip.open(archive, 'xt') as stream:
        for width, target in ((8,4), (10,6), (20,12), (30,18), (50,30), (70,42), (90,54)):
            group = []
            for trial in range(args.trials):
                seed = [20261102, width, trial]
                occupancy = np.random.default_rng(seed).random((width, width)) < .5
                begin = time.perf_counter()
                result = plan(occupancy, target, iterations=4)
                plan_seconds = time.perf_counter() - begin
                final_replay = replay(result['initial'], result['batches'])
                if not np.array_equal(final_replay, result['final']):
                    raise AssertionError('physical replay differs from planner')
                if not np.array_equal(np.sort(result['initial'][result['initial'] >= 0]),
                                      np.sort(result['final'][result['final'] >= 0])):
                    raise AssertionError('particle count/identity changed')
                filled = result['progress'][-1]['filled']
                record = dict(width=width, target_side=target, trial=trial, seed=seed,
                    atoms=int(occupancy.sum()), target_sites=target*target, filled=filled,
                    defect_free=filled == target*target, fill_fraction=filled/(target*target),
                    quadrant_count_capacity=result['quadrant_count_capacity'],
                    atoms_per_quadrant=result['atoms_per_quadrant'], progress=result['progress'],
                    commands=len(result['batches']), unit_atom_moves=sum(len(b['moves']) for b in result['batches']),
                    planning_seconds=plan_seconds, replay_equal=True)
                group.append(record)
                stream.write(json.dumps(dict(**record, initial=result['initial'].tolist(),
                    final=result['final'].tolist(), batches=result['batches']), separators=(',', ':'))+'\n')
            summary = dict(width=width, target_side=target, trials=args.trials,
                defect_free=sum(r['defect_free'] for r in group),
                count_feasible=sum(r['quadrant_count_capacity'] == target*target for r in group),
                fill_fraction_mean=float(np.mean([r['fill_fraction'] for r in group])),
                filled_min=min(r['filled'] for r in group),
                commands_mean=float(np.mean([r['commands'] for r in group])),
                planning_seconds_median=float(np.median([r['planning_seconds'] for r in group])))
            records.append(dict(summary=summary, records=group))
            print(json.dumps(summary), flush=True)
    metrics = dict(paper='arxiv:2411.12401v1', paper_reproduced=False,
        scope='QRM discrete movement reconstruction under an explicit local enable policy; no HLS timing',
        config=dict(loading_probability=.5, max_iterations=4, trials_per_size=args.trials,
            input_distribution='unconditional Bernoulli; no rejection of deficient quadrants',
            normalization='bottom right following Fig.4; §III-B text says bottom left',
            enable_policy='target slots only; one prefix shift per vacant slot per pass',
            scan_order='center outward; horizontal then vertical; no cross-quadrant transfer',
            target_sizes='8→4 and 50→30 from paper examples; other sizes use local 60% rule'),
        metric_definitions=dict(fill_fraction='occupied target sites / target sites, no loss model',
            planning_seconds='Python planning only; excludes replay/serialization; not FPGA latency',
            commands='same-direction unit-step parallel batches; empty batches omitted',
            unit_atom_moves='sum of moved atoms over batches',
            count_feasible='each quadrant contains at least target_side²/4 atoms; necessary not sufficient'),
        paper_targets=dict(timing_microseconds={'10':.8, '50':1., '90':1.9},
            acceleration_vs_cpu={'50':54, '90':134},
            status='not reproduced: original HLS schedule and cycle/resource model unavailable'),
        limitations=['No confirmed author code or original test vectors.',
            'Manual s_en schedule unspecified; Fig.6 command labels conflict with prose.',
            'Only functional motion, not cycle/BRAM/LUT/FF simulation or transport losses.',
            'Trial count and seed local; additional target sizes are diagnostic.'],
        versions=dict(python=platform.python_version(), numpy=np.__version__),
        results=records, cases_archive=archive.name,
        archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
        total_wall_seconds=time.perf_counter()-started)
    (args.output/'metrics.json').write_text(json.dumps(metrics, indent=2)+'\n')
    (args.output/'run.json').write_text(json.dumps(dict(status='passed', exit_code=0,
        command=[sys.executable, *sys.argv], scope=metrics['scope'], paper_reproduced=False,
        source_sha256={name:hashlib.sha256((Path(__file__).parent/name).read_bytes()).hexdigest()
                       for name in ('qrm.py','run_qrm.py')}), indent=2)+'\n')


if __name__ == '__main__':
    main()
