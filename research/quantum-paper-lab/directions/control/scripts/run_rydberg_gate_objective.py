"""复用已存里德堡脉冲，计算保留泄漏损失的完整逻辑通道和相位诊断。

不重新训练或搜索，不改变原奖励。QuTiP 提供通道转换及 unitary-target
process_fidelity；Haar 平均另保留 Tr E(I)/d，不能套用保迹通道的 +1。
公式依据 Pedersen et al., quant-ph/0701138v1，式 (1)、(3)、(5)。
"""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import time

import numpy as np
import qutip as qt
from threadpoolctl import threadpool_limits

from rydberg_control import Dynamics, Parameters, initial_states, scores, logical_matrix_units, LOGICAL


CNOT_PERM = np.array([0, 1, 3, 2])
CNOT = qt.Qobj(np.eye(4)[:, CNOT_PERM])
ROOT = Path(__file__).resolve().parents[1]
ARCHIVES = [('rydberg-iu-20261028', 'records'),
            ('rydberg-diagnostics-20261028', 'ablations'),
            ('rydberg-pulse-search-20261029-restart1', 'records'),
            ('rydberg-exploration-20261029', 'records')]


def logical_channel(dynamics, pulse, exact=True):
    """按列堆叠次序 i+4j 传播 |i><j|，末端才投影，不重新归一化。

    非对角输入不是密度矩阵，但完整 Lindblad 生成元是复线性算子，
    可直接传播；advance 返回的实数占据积分在此不用。
    """
    if np.shape(pulse) != (dynamics.p.intervals, 4):
        raise ValueError('Pulse must cover the complete fixed-duration protocol')
    states = logical_matrix_units()
    for controls in pulse:
        states, _ = dynamics.advance(states, controls, exact=exact)
    projected = states[:, LOGICAL][:, :, LOGICAL]
    columns = projected.transpose(0, 2, 1).reshape(16, 16).T
    return qt.Qobj(columns, dims=[[[4], [4]], [[4], [4]]], superrep='super')


def channel_outputs(channel, states):
    """将列堆叠 superoperator 作用于一批四维输入，包括复相干项。"""
    columns = np.asarray(states).transpose(0, 2, 1).reshape(-1, 16).T
    return (channel.full() @ columns).T.reshape(-1, 4, 4).transpose(0, 2, 1)


def gate_metrics(channel):
    """原始通道指标及假想的单控制位相位修正；后者仅用于解释错误。

    Fe 是相对理想 CNOT 的未条件化 Choi 重叠；p=Tr E(I)/d。
    Fhaar=(d*Fe+p)/(d+1)，d=4。投影通道有泄漏时 p<1。
    T_ij=<U i| E(|i><j|) |U j>，Fe=sum(T)/d²，diag(T) 为基态得分。
    额外 D(theta)=diag(1,1,exp(i theta),exp(i theta)) 作用于输出；
    令 C=sum(T[2:,:2])，theta=-arg(C) 可解析最大化修正后的 Fe。
    """
    data = channel.full()
    coherence = np.array([[data[CNOT_PERM[i] + 4*CNOT_PERM[j], i + 4*j]
                           for j in range(4)] for i in range(4)])
    survival = float(np.trace(channel_outputs(channel, [np.eye(4)])[0]).real / 4)
    process = float(qt.process_fidelity(channel, CNOT))
    # Reconstruct the archived four-basis/six-real-superposition scores without
    # rerunning physical propagation, keeping their original scoring convention.
    inputs = initial_states(True)[:, LOGICAL][:, :, LOGICAL]
    logical_out = channel_outputs(channel, inputs)
    embedded = np.zeros((10, 16, 16), dtype=complex)
    embedded[:, LOGICAL[:, None], LOGICAL[None, :]] = logical_out
    result = scores(embedded)
    cross = coherence[2:, :2].sum()
    theta = float(-np.angle(cross)) if abs(cross) > 1e-12 else None
    corrected_process = float((coherence[:2, :2].sum().real
                               + coherence[2:, 2:].sum().real + 2*abs(cross)) / 16)
    result.update(process_fidelity=process, survival=survival,
                  haar_fidelity=(4*process + survival)/5,
                  hypothetical_control_phase=dict(
                      theta_rad=theta, cross_coherence_magnitude=float(abs(cross)),
                      process_fidelity=corrected_process,
                      haar_fidelity=(4*corrected_process + survival)/5,
                      implemented=False),
                  choi_min_eigenvalue=float(np.linalg.eigvalsh(qt.to_choi(channel).full()).min()))
    return result, coherence


def archived_pulses():
    """只读四次完整归档，排除 std1 的首批诊断；逐条保留来源及原评分。"""
    for directory, key in ARCHIVES:
        folder = ROOT / 'results' / directory
        metrics_path = folder / 'metrics.json'
        previous = json.loads(metrics_path.read_text())
        if previous['parameters'] != asdict(Parameters()):
            raise ValueError(f'Archived model differs: {metrics_path}')
        for row in previous[key]:
            if 'exact' not in row:  # std1 has one diagnostic update, no final pulse.
                continue
            name = row.get('name') or f"{row['mode']}-seed{row['seed']}"
            pulse_path = folder / 'artifacts' / name / 'pulse.json'
            payload = json.loads(pulse_path.read_text())
            if not np.isclose(payload.get('dt_us', Parameters().dt), Parameters().dt):
                raise ValueError(f'Archived segment duration differs: {pulse_path}')
            source = dict(metrics_path=str(metrics_path.relative_to(ROOT)),
                          metrics_sha256=hashlib.sha256(metrics_path.read_bytes()).hexdigest(),
                          pulse_path=str(pulse_path.relative_to(ROOT)),
                          pulse_sha256=hashlib.sha256(pulse_path.read_bytes()).hexdigest())
            yield name, np.array(payload['controls']), row['exact'], source
        if directory == 'rydberg-pulse-search-20261029-restart1':
            yield 'zero-drive', np.zeros((100, 4)), previous['zero_drive'], dict(
                metrics_path=str(metrics_path.relative_to(ROOT)),
                metrics_sha256=hashlib.sha256(metrics_path.read_bytes()).hexdigest(),
                pulse_path=None, definition='100 segments with all four controls zero')


def main():
    """完整重放 14 条旧脉冲和零驱动，保存通道、相干矩阵和指标。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    artifacts = args.output.parent / 'artifacts'
    artifacts.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    dynamics = Dynamics()
    records = []
    for name, pulse, original, source in archived_pulses():
        row_started = time.perf_counter()
        channel = logical_channel(dynamics, pulse)
        measured, coherence = gate_metrics(channel)
        differences = {key: float(np.max(np.abs(np.asarray(measured[key]) - original[key])))
                       for key in ('basis_fidelity', 'basis_fidelities', 'superposition_fidelity',
                                   'superposition_fidelities', 'leakage')}
        if max(differences.values()) > 1e-8:
            raise RuntimeError(f'{name}: channel does not reconstruct archived scores: {differences}')
        saved = artifacts / f'{name}.npz'
        np.savez_compressed(saved, superoperator=channel.full(), choi=qt.to_choi(channel).full(),
                            target_coherence=coherence)
        record = dict(name=name, source=source, original_exact=original, **measured,
                      archived_score_max_errors=differences,
                      channel_path=str(saved.relative_to(args.output.parent)),
                      elapsed_seconds=time.perf_counter()-row_started)
        records.append(record)
        print(json.dumps({k: record[k] for k in ('name', 'basis_fidelity', 'process_fidelity',
                                                'haar_fidelity', 'leakage', 'elapsed_seconds')}), flush=True)
    result = dict(scope='Complete logical channels of archived fixed pulses; no new training or search.',
                  paper_reproduced=False, parameters=asdict(dynamics.p), qutip_version=qt.__version__,
                  logical_basis=['00', '01', '10', '11'], vectorization='column stacking: i + 4*j',
                  definitions=dict(process='Tr(J_CNOT J_E)/16, no postselection or renormalization',
                                   survival='Tr E(I)/4', haar='(4*process + survival)/5',
                                   phase='Hypothetical perfect output D(theta); not an implemented pulse'),
                  sources=['https://arxiv.org/html/2605.04628v1#A2.SS1',
                           'https://arxiv.org/html/quant-ph/0701138v1',
                           'https://qutip.readthedocs.io/en/stable/_modules/qutip/core/metrics.html'],
                  notes=['Same physical decay, duration and archived pulse selections as previous runs.',
                         'Original returns and penalties are read from the archive, not recomputed here.',
                         'Haar fidelity is not a worst-case gate guarantee or a hardware measurement.',
                         'Extra ideal phase correction is diagnostic only; original scores remain primary.'],
                  records=records, elapsed_seconds=time.perf_counter()-started)
    with args.output.open('x') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


if __name__ == '__main__':
    with threadpool_limits(limits=1):
        main()
