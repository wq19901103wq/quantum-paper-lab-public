"""Reuse Pulser/QuTiP dynamics and SciPy optimization; no replacement physics engine."""
import argparse
import json
from pathlib import Path
import numpy as np
from scipy.optimize import minimize_scalar
from pulser import Register, Pulse, Sequence
from pulser.devices import MockDevice
from pulser_simulation import QutipEmulator


def simulate(area, separation=None, time_us=None):
    # Pulser uses rad/us and ns. 1000 ns = 1 us, so area equals amplitude here.
    """返回 Pulser/QuTiP 模拟的布居概率；一原子为 [r,g]，两原子为 [rr,rg,gr,gg]。

    area 对应 1 微秒脉冲的幅度（rad/微秒）；separation 单位微米，time_us
    单位微秒。None 表示完整脉冲结束；采用无噪声 MockDevice，不是实机门。"""
    coordinates = {'a': (0, 0)} if separation is None else {'a': (0, 0), 'b': (separation, 0)}
    seq = Sequence(Register(coordinates), MockDevice)
    seq.declare_channel('ryd', 'rydberg_global')
    seq.add(Pulse.ConstantPulse(1000, float(area), 0, 0), 'ryd')
    result = QutipEmulator.from_sequence(seq, sampling_rate=1.0).run(
        atol=1e-10, rtol=1e-9, max_step=.001)
    state = result.get_final_state() if time_us is None else result.get_state(time_us)
    probs = np.abs(state.full().ravel())**2  # Pulser basis: r, g per atom.
    np.testing.assert_allclose(probs.sum(), 1, atol=1e-6)
    return probs


def main():
    """核对 990 ns 处解析单原子演化，优化完整脉冲面积并检查两种间距下的阻塞。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    checks = []
    for area in (.2, np.pi/2, np.pi, 2*np.pi):
        # Pulser appends a zero-amplitude sample at the pulse end; QuTiP's cubic
        # interpolation smooths that boundary. Check the analytic constant drive
        # inside the flat part, before the edge, rather than treating it as ideal.
        time_us = .990
        p = float(simulate(area, time_us=time_us)[0])
        expected = float(np.sin(area*time_us/2)**2)
        assert abs(p-expected) < 2e-6, (area, p, expected)
        checks.append(dict(area=area, time_us=time_us, excited_probability=p, analytic=expected))
    history = []
    def loss(area):
        """返回完整脉冲的单原子激发不保真度，并记录 SciPy 的每次真实模拟调用。"""
        value = 1-float(simulate(area)[0])
        history.append(dict(area=float(area), infidelity=value))
        return value
    result = minimize_scalar(loss, bounds=(.2, 6), method='bounded', options={'xatol':1e-4})
    assert result.success and result.fun < 1e-5
    two = []
    for distance in (5., 30.):
        probabilities = simulate(np.pi, distance)
        two.append(dict(separation_um=distance, probabilities_rr_rg_gr_gg=probabilities.tolist()))
    assert two[0]['probabilities_rr_rg_gr_gg'][0] < .02
    assert two[1]['probabilities_rr_rg_gr_gg'][0] > .95
    with args.output.open('x') as stream:
        json.dump(dict(scope='ideal Pulser simulator plus bounded scalar optimization baseline; no DRL policy or hardware calibration',
            device='MockDevice', units='amplitude rad/us; duration 1000 ns; positions um',
            noise='none', analytic_checks=checks, optimum_area=float(result.x), infidelity=float(result.fun),
            solver=dict(atol=1e-10, rtol=1e-9, max_step_us=.001),
            endpoint_note='Pulser terminal zero sample is interpolated; analytic check is at 990 ns, optimization uses the complete simulated pulse.',
            optimization=history, blockade_checks=two), stream, indent=2)
    print('Analytic single-atom evolution, optimized pi pulse and two-atom blockade checks passed.')


if __name__ == '__main__':
    main()
