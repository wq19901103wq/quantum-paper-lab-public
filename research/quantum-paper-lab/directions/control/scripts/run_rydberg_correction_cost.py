"""复用已保存的修正脉冲，以相同预算比较缩时与泄漏/占据成本。

参考 RydOpt 的占据积分、按保真度筛选再比较时长，以及 SchusterLab QOC
中途占据正则项；直接调用 pycma，不移植它们不同的哈密顿量和损失权重。
原 0.4 μs 前缀及四能级 Lindblad 模型不变；连接处不投影逻辑空间。
"""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import time

import cma
import numpy as np
from threadpoolctl import threadpool_limits

from optimization import run
from rydberg_control import Dynamics, Parameters, full_gate_scores
from run_rydberg_phase_correction import (correction_pulse, ramp_off, propagate,
                                         measured, write_json, channel_from_states)


ARCHIVE = Path(__file__).resolve().parents[1] / 'results/rydberg-phase-correction-20261029'
SEGMENTS = (80, 60, 40)
WEIGHT = .002
FIDELITY_TOLERANCE = .002
REFERENCES = [
    dict(repository='https://github.com/dflocher/rydopt',
         commit='ca98defe313fd2e67e09009ce07a591539da0912',
         files=['src/rydopt/simulation/rydberg_time.py',
                'src/rydopt/optimization/optimize.py', 'docs/examples/two_photon.ipynb']),
    dict(repository='https://github.com/SchusterLab/quantum-optimal-control',
         commit='7d6ce923673e0e625bdc943cd052f4e7d3934e6b',
         files=['quantum_optimal_control/core/regularization_functions.py'])]


def shortened_pulse(x, previous, segments, p=Parameters()):
    """压缩原九参数波形并限制每步变化；为末端幅度归零预留下降时间。

    dt 仍为 4 ns，目标幅度仍用 10 段下降。相位按实数区间限速，
    不借助 ±π 等价关系跳变；幅度的可达上界保证最后一段恰为零。
    """
    if not 10 <= segments <= 100:
        raise ValueError('segments must be between 10 and 100')
    full = np.vstack([previous, correction_pulse(x, previous, p)]) / p.scale
    times = np.arange(1, segments + 1)
    pulse = np.column_stack([np.interp(times * 100 / segments, np.arange(101), full[:, j])
                             for j in range(4)])
    pulse[:, 1] = full[0, 1] * np.maximum(1 - times / 10, 0)
    last = full[0].copy()
    for i, control in enumerate(pulse):
        control[:] = np.clip(control, last - p.xi, last + p.xi)
        # This analytic ramp already obeys xi; avoid roundoff from repeated clipping.
        control[1] = full[0, 1] * max(1 - (i + 1) / 10, 0)
        control[0] = min(control[0], (segments - i - 1) * p.xi)
        last = control.copy()
    return pulse * p.scale


class CostObjective:
    """原 Haar 目标与预先固定权重的代价目标，所有调用含初值均计数。"""
    dimension = 9

    def __init__(self, dynamics, states, previous, segments, arm, budget, stream, name):
        self.dynamics, self.states, self.previous = dynamics, states, previous
        self.segments, self.arm, self.budget = segments, arm, budget
        self.stream, self.name, self.trace = stream, name, []

    def __call__(self, x):
        if len(self.trace) >= self.budget:
            raise RuntimeError('Search budget exhausted')
        p = self.dynamics.p
        pulse = shortened_pulse(x, self.previous, self.segments, p)
        states, exposure, _ = propagate(self.dynamics, pulse, self.states)
        score = full_gate_scores(states)
        leakage = 1 - score['survival']
        penalty = float(exposure @ [p.gamma_e*p.eta_e, p.gamma_r*p.eta_r])
        loss = 1 - score['haar_fidelity']
        if self.arm == 'cost_aware':
            loss += leakage + WEIGHT * penalty
        row = dict(call=len(self.trace)+1, x=np.asarray(x).tolist(), loss=loss,
                   **score, leakage=leakage, extra_penalty=penalty,
                   extra_exposure_us=exposure.tolist())
        self.trace.append(row)
        self.stream.write(json.dumps(row, allow_nan=False)+'\n')
        self.stream.flush()
        if len(self.trace) == 1 or (len(self.trace)-1) % 32 == 0:
            best = min(self.trace, key=lambda r: r['loss'])
            print(json.dumps(dict(name=self.name, segments=self.segments, arm=self.arm,
                calls=len(self.trace), best_haar=best['haar_fidelity'],
                best_leakage=best['leakage'], best_extra_penalty=best['extra_penalty'])), flush=True)
        return loss


def main():
    """两条固定输入 × 三个时长 × 两个目标；完整重算各组选中脉冲。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--budget', type=int, default=257)
    args = parser.parse_args()
    if args.budget < 9 or (args.budget-1) % 8:
        parser.error('budget must be 1 + a positive multiple of 8')
    artifacts = args.output.resolve().parent / 'artifacts'
    artifacts.mkdir(parents=True, exist_ok=False)
    dynamics = Dynamics()
    p = dynamics.p
    archived_metrics = json.loads((ARCHIVE/'metrics.json').read_text())
    if archived_metrics['parameters'] != asdict(p):
        raise ValueError('Archived prefix and current physical parameters differ')
    started = time.perf_counter()
    records, sources, controls = [], {}, []
    for name in ('basis_fidelity-seed2', 'basis_fidelity-seed1'):
        old = ARCHIVE / 'artifacts' / name
        old_result = json.loads((old/'result.json').read_text())
        stored = json.loads((old/'pulse.json').read_text())
        prefix = np.array(stored['controls'][:stored['prefix_segments']])
        states = np.load(old/'base-states.npz')['states']
        base = old_result['original']
        old_corrected = old_result['corrected']
        sources[name] = dict(original=base, corrected_040=old_corrected,
            old_extra_penalty=old_result['extra_penalty'],
            hashes={str(f.relative_to(ARCHIVE)): hashlib.sha256(f.read_bytes()).hexdigest()
                    for f in (old/'pulse.json', old/'result.json', old/'base-states.npz')})
        for segments in SEGMENTS:
            off_states, off_exposure, _ = propagate(dynamics, ramp_off(prefix[-1], p)[:segments],
                                                    states, exact=True)
            off = measured(off_states, np.array(base['exposure_us'])+off_exposure, p)
            controls.append(dict(name=name, segments=segments, total_duration_us=.4+segments*p.dt,
                                 ramp_and_wait=off))
            for arm in ('haar_only', 'cost_aware'):
                dest = artifacts / f'{name}-{segments}-{arm}'
                dest.mkdir()
                with (dest/'trace.jsonl').open('x') as stream:
                    objective = CostObjective(dynamics, states, prefix[-1], segments,
                                              arm, args.budget, stream, name)
                    mean = np.array(old_result['selected_x'])
                    objective(mean)
                    run('cma_es', objective, 1, initial_mean=mean, sigma0=.3)
                best = min(objective.trace, key=lambda r: r['loss'])
                tail = shortened_pulse(best['x'], prefix[-1], segments, p)
                final, exposure, trajectory = propagate(dynamics, tail, states, exact=True, history=True)
                actual = measured(final, np.array(base['exposure_us'])+exposure, p)
                extra_penalty = actual['penalty'] - base['penalty']
                # This is a local acceptance rule, not a paper threshold or proof of optimality.
                qualifies = (actual['haar_fidelity'] >= old_corrected['haar_fidelity']-FIDELITY_TOLERANCE
                             and actual['leakage'] <= old_corrected['leakage']
                             and extra_penalty < old_result['extra_penalty'])
                full = np.vstack([prefix, tail])
                change = np.diff(np.vstack([prefix[-1], tail]) / p.scale, axis=0)
                record = dict(name=name, segments=segments, arm=arm, corrected=actual,
                    extra_duration_us=segments*p.dt, total_duration_us=len(full)*p.dt,
                    extra_penalty=extra_penalty, extra_exposure_us=exposure.tolist(),
                    extra_expected_emissions=actual['expected_emissions']-base['expected_emissions'],
                    qualifies=bool(qualifies), calls=len(objective.trace), selected_call=best['call'],
                    selected_x=best['x'], split_exact_haar_error=abs(best['haar_fidelity']-actual['haar_fidelity']),
                    split_exact_extra_penalty_error=abs(best['extra_penalty']-extra_penalty),
                    controls=dict(max_step_fraction=np.abs(change).max(0).tolist(),
                                  final_amplitudes=tail[-1,:2].tolist()))
                write_json(dest/'pulse.json', dict(dt_us=p.dt, prefix_segments=len(prefix),
                    units=['rad/us','rad/us','rad','rad'], controls=full.tolist(),
                    correction_controls=tail.tolist()))
                write_json(dest/'trajectory.json', trajectory)
                write_json(dest/'result.json', record)
                np.savez_compressed(dest/'corrected-channel.npz', states=final,
                                    superoperator=channel_from_states(final).full())
                records.append(record)
                print(json.dumps(dict(stage='complete', **record)), flush=True)
    write_json(args.output, dict(paper_reproduced=False, parameters=asdict(p),
        references=REFERENCES, archived_inputs=sources, records=records, controls=controls,
        optimizer=dict(library='pycma', version=cma.__version__, seed=1, sigma0=.3,
            population_size=8, calls_per_arm=args.budget, dimension=9, bounds=[-3,3],
            initial_mean='archived selected_x, independently reused for every arm and duration'),
        objectives=dict(haar_only='1-F_Haar', cost_aware='1-F_Haar + leakage + 0.002*extra_penalty'),
        selection=dict(max_haar_drop=FIDELITY_TOLERANCE, leakage='no greater than old 0.4 us correction',
            extra_penalty='strictly lower', duration='choose shortest qualifying result per input'),
        notes=['Only terminal physical projection; no ideal Z or virtual frame correction.',
               'All durations and both objective weights fixed before searching; no adaptive budget.',
               'Selected candidates are recomputed with full Lindblad dynamics without reselection.',
               'RydOpt and SchusterLab source were read, not installed or copied.',
               'Only two fixed inputs and one optimizer seed; not an RL or hardware reproduction.'],
        elapsed_seconds=time.perf_counter()-started))


if __name__ == '__main__':
    with threadpool_limits(limits=1):
        main()
