"""Offline full Lindblad replay; local extensions, not original IU training."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / 'results/rydberg-fidelity-guard-20261031/metrics.json'
NAMES = tuple(f'origin{o}-lambda10-seed{s}' for o in range(2) for s in range(2, 6))
PAPER_F, PAPER_T = 0.99910, 0.336
F_TOL, T_TOL, END_TOL = 0.000005, 0.0005, 1e-8


def number(x):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
        raise ValueError('expected finite real number')
    return float(x)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate JSON key: ' + key)
        result[key] = value
    return result


def load_json(path):
    def reject(x):
        raise ValueError('non-finite JSON constant: ' + x)
    return json.loads(Path(path).read_text(encoding='utf-8'),
                      parse_constant=reject, object_pairs_hook=unique_object)


def score(row):
    values = list(map(number, row['basis_fidelities']))
    if len(values) != 4:
        raise ValueError('expected four basis fidelities')
    mean, leakage = number(row['basis_fidelity']), number(row['leakage'])
    if any(x < -1e-8 or x > 1 + 1e-8 for x in values + [mean, leakage]):
        raise ValueError('probability outside numerical bounds')
    if abs(sum(values) / 4 - mean) > 1e-12:
        raise ValueError('basis mean inconsistent with four inputs')
    return mean


def validate_reference(reference):
    params = reference['parameters']
    if params['intervals'] != 100 or abs(number(params['duration']) - 0.4) > 1e-14:
        raise ValueError('expected 100 segments over 0.4 us')
    records = reference['records']
    if len(records) != 8 or {r['name'] for r in records} != set(NAMES):
        raise ValueError('reference must contain all eight archived names')
    for record in records:
        score(record['exact'])
    return params, {r['name']: r for r in records}


def validate_pulses(pulses, params):
    if not isinstance(pulses, dict) or set(pulses) != set(NAMES):
        raise ValueError('expected exactly eight archived pulse names')
    dt = number(params['duration']) / params['intervals']
    limits = [number(params['omega_c_max']), number(params['omega_t_max'])]
    if any(x <= 0 for x in limits):
        raise ValueError('amplitude limits must be positive')
    for name in NAMES:
        pulse = pulses[name]
        if pulse['units'] != ['rad/us', 'rad/us', 'rad', 'rad']:
            raise ValueError(name + ': incorrect units')
        if abs(number(pulse['dt_us']) - dt) > 1e-14:
            raise ValueError(name + ': incorrect time step')
        controls = pulse['controls']
        if not isinstance(controls, list) or len(controls) != 100:
            raise ValueError(name + ': expected 100 controls')
        for row in controls:
            if not isinstance(row, list) or len(row) != 4:
                raise ValueError(name + ': expected four controls per segment')
            a, b, c, d = map(number, row)
            if not (0 <= a <= limits[0] and 0 <= b <= limits[1]
                    and -math.pi <= c <= math.pi and -math.pi <= d <= math.pi):
                raise ValueError(name + ': control outside physical bounds')
    return dt


def summarize(name, result, history, archived, dt):
    if len(history) != 100 or abs(number(dt) - 0.004) > 1e-14:
        raise ValueError('expected 100 segment ends at dt=0.004 us, excluding t=0')
    values = [score(row) for row in history]
    endpoint = score(result)
    if abs(endpoint - values[-1]) > 1e-12:
        raise ValueError(name + ': result/history endpoint mismatch')
    error = abs(endpoint - score(archived['exact']))
    if error > END_TOL:
        raise ValueError(name + ': archived endpoint error ' + str(error))
    best = max(range(100), key=lambda i: values[i])  # earliest exact tie
    rows = []
    for selection, index in (('paper_cutoff', 83), ('local_best', best)):
        time, fidelity = (index + 1) * dt, values[index]
        rows.append(dict(name=name, selection=selection, segment_end=index + 1,
                         time_us=time, paper_time_us=PAPER_T,
                         basis_fidelity=fidelity, paper_basis_fidelity=PAPER_F,
                         delta_basis_fidelity=fidelity - PAPER_F,
                         delta_percentage_points=100 * (fidelity - PAPER_F),
                         delta_time_us=time - PAPER_T,
                         leakage=history[index]['leakage'],
                         basis_fidelities=history[index]['basis_fidelities'],
                         fidelity_within_print_tolerance=abs(fidelity - PAPER_F) <= F_TOL,
                         time_within_print_tolerance=abs(time - PAPER_T) <= T_TOL,
                         endpoint_absolute_error=error, paper_reproduced=False))
    return dict(name=name, endpoint=result, history=history, comparison=rows)


def simulate(job):
    # Heavy imports stay at the execution boundary.
    import numpy as np
    from rydberg_control import Dynamics, Parameters, replay
    name, pulse, params, archived, dt = job
    dynamics = Dynamics(Parameters(**params))
    if abs(dynamics.p.dt - dt) > 1e-14:
        raise ValueError('Dynamics time step differs from pulse')
    result, history = replay(dynamics, np.asarray(pulse['controls'], dtype=float),
                             exact=True, include_superpositions=False)
    return summarize(name, result, history, archived, dt)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_outputs(output, payload):
    encoded = json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
    output = Path(output)
    if output.name == 'comparison.csv':
        raise ValueError('metrics output cannot overwrite comparison.csv')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(encoded, encoding='utf-8', newline='\n')
    rows = [row for record in payload['records'] for row in record['comparison']]
    with (output.parent / 'comparison.csv').open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow(dict(row, basis_fidelities=json.dumps(row['basis_fidelities'], allow_nan=False)))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pulses', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=1)
    args = parser.parse_args(argv)
    if args.workers < 1:
        parser.error('--workers must be positive')
    outputs = [args.output.resolve(), (args.output.parent / 'comparison.csv').resolve()]
    if any(p in (args.pulses.resolve(), REFERENCE.resolve()) for p in outputs):
        parser.error('outputs must not overwrite inputs')
    if any(p.parent in {REFERENCE.resolve().parent, args.pulses.resolve().parent} and p.exists() for p in outputs):
        parser.error('refusing to overwrite archived results')
    reference = load_json(REFERENCE)
    params, archived = validate_reference(reference)
    pulses = load_json(args.pulses)
    dt = validate_pulses(pulses, params)
    jobs = [(name, pulses[name], params, archived[name], dt) for name in NAMES]
    if args.workers == 1:
        records = list(map(simulate, jobs))
    else:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max_workers=min(args.workers, 8)) as pool:
            records = list(pool.map(simulate, jobs))
    payload = dict(
        paper_reproduced=False, parameters=params, records=records,
        source=dict(pulses_sha256=digest(args.pulses), reference_sha256=digest(REFERENCE),
                    reference='results/rydberg-fidelity-guard-20261031/metrics.json', reuse='scripts/rydberg_control.py; full Lindblad'),
        paper=dict(version='arXiv:2605.04628v1', locator='Table 1 Case I; Appendix B.1 Eq.15',
                   url='https://arxiv.org/html/2605.04628v1#S3.T1',
                   basis_fidelity=PAPER_F, time_us=PAPER_T,
                   fidelity_tolerance=F_TOL, time_tolerance_us=T_TOL,
                   method='IU/TRPO; xi=0.1; 25000 epochs; best cutoff'),
        formula='Fbasis=sum_b <CNOT b|rho_b|CNOT b>/4; no survival renormalization',
        selection='All eight retained; earliest maximum over 100 segment ends; no t=0',
        limitations=[
            'Local extension, not original IU reproduction; author code/configuration unavailable.',
            'Warm starts selected from prior search; Haar objective, leakage penalty and fidelity guard.',
            '128 episodes / 12800 steps per group; epochs not equated to local episodes.',
            'Prior CMA: 4096 evaluations overall, selected group 1024; further prior training.',
            'Leakage auxiliary only; no thermal-motion simulation; no new training.'],
        archived_context={key: reference[key] for key in (
            'selection', 'steps_per_run', 'new_training_steps', 'reused_training_steps',
            'extra_guard_rollouts', 'sources', 'reused_source') if key in reference})
    write_outputs(args.output, payload)


if __name__ == '__main__':
    main()
