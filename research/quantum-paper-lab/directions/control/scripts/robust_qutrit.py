"""Three-level transmon refinement and 20 ns DRAG comparison (DOI 10.1103/4zzl-qbsf).

Local approximation to Sec. III B and Appendix E.2 of Phys. Rev. Applied 26, 034070:
the qutrit Hamiltonian uses Delta = 2*pi*alpha_s*T_p (alpha_s = -222.34 MHz)
and dipole ratio lambda = 1.37 over dimensionless t in [-pi, pi]. Starting
from the two-level 10,000-update neural pulse, we continue training on the
qutrit with a local diagonal-entry loss plus an explicit |2>-population
penalty, and compare the max_beta p1 > 0.99 detuning window with the paper's
robust [-16.5, 22] MHz and DRAG [-13.5, 5] MHz intervals.
"""
import argparse
import hashlib
import json
import math
import platform
import resource
import sys
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn

from robust_gate import Pulse, save_json
from robust_windows import bands


def qutrit_propagate(iq, delta, steps=128, lam=1.37, delta_anharmonicity=-2 * math.pi * 222.34 * 0.060):
    """Exact midpoint 3x3 exponentials in the drive frame.

    iq: complex tensor (batch, steps) with Omega(t) = I(t) + i Q(t); the drive
    phase e^{i delta t} is absorbed into H_11 = -delta and H_22 = Delta - 2*delta.
    """
    batch, segments = iq.shape
    dt = 2 * math.pi / segments
    half = iq / 2
    h = torch.zeros(batch, segments, 3, 3, dtype=torch.complex128)
    h[:, :, 0, 1] = half.conj()
    h[:, :, 1, 0] = half
    h[:, :, 1, 2] = lam * half.conj()
    h[:, :, 2, 1] = lam * half
    h[:, :, 1, 1] = -delta[:, None]
    h[:, :, 2, 2] = delta_anharmonicity - 2 * delta[:, None]
    values, vectors = torch.linalg.eigh(dt * h)
    increments = (vectors * torch.exp(-1j * values)[..., None, :]) @ vectors.conj().swapaxes(-1, -2)
    unitary = torch.eye(3, dtype=torch.complex128).expand(batch, 3, 3).clone()
    for index in range(segments):
        unitary = increments[:, index] @ unitary
    return unitary


def neural_iq(model, steps):
    t = (torch.arange(steps, dtype=torch.float64) + .5) * (2 * math.pi / steps) - math.pi
    amp, phase = model(t)
    return steps, amp * torch.exp(1j * phase)


def drag_iq(kind, steps, scale, tp_us):
    """Standard 20 ns pi/2 DRAG baseline: I = 1/4 * envelope, Q = -scale * dI / Delta."""
    t = (torch.arange(steps, dtype=torch.float64) + .5) * (2 * math.pi / steps) - math.pi
    delta = -2 * math.pi * 222.34 * tp_us
    if kind == "hann":
        shape, deriv = .25 * (1 - torch.cos(t)), .25 * torch.sin(t)
    elif kind == "gaussian":
        width = 2 * math.pi / 5
        shape = math.pi / 2 / (math.sqrt(2 * math.pi) * width) * torch.exp(-.5 * (t / width) ** 2)
        deriv = -(t / width ** 2) * shape
    else:
        raise ValueError(kind)
    return shape + 1j * (-scale * deriv / delta)


def rectangular_iq(steps):
    return torch.full((steps,), .25, dtype=torch.complex128)


def max_transfer(unitary, betas):
    """Ramsey sequence U exp(i beta sigma_z/2) U; returns max over beta for each shot."""
    phases = torch.stack([torch.exp(1j * betas / 2), torch.exp(-1j * betas / 2),
                          torch.ones_like(betas)], dim=-1)
    rotations = torch.diag_embed(phases)
    best = torch.zeros(len(unitary), dtype=torch.float64)
    for index in range(len(betas)):
        total = unitary @ rotations[index] @ unitary
        prob = total[:, 1, 0].abs() ** 2
        best = torch.maximum(best, prob)
    return best


def window_mhz(detuning_mhz, transfer, threshold=.99):
    return bands(detuning_mhz.detach().cpu().numpy(), transfer.detach().cpu().numpy(), threshold)[1]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--checkpoint", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--iterations", type=int, default=5000)
    ap.add_argument("--batch", type=int, default=128)
    ap.add_argument("--segments", type=int, default=128)
    ap.add_argument("--lr", type=float, default=.001)
    ap.add_argument("--seed", type=int, default=20261216)
    ap.add_argument("--threads", type=int, default=2)
    a = ap.parse_args()
    a.output.mkdir(parents=True, exist_ok=False)
    torch.set_num_threads(a.threads)
    torch.set_default_dtype(torch.float64)
    torch.manual_seed(a.seed)
    start = time.perf_counter()
    run = {"status": "running", "paper_reproduced": False, "command": sys.argv,
           "experiment": {"id": "control-robust-qutrit", "direction": "control",
                          "script": "scripts/robust_qutrit.py", "environment": ".venv"},
           "versions": {"python": platform.python_version(), "torch": torch.__version__,
                        "numpy": np.__version__},
           "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    save_json(a.output / "run.json", run)

    saved = torch.load(a.checkpoint, map_location="cpu", weights_only=False)
    model = Pulse()
    model.load_state_dict(saved["model"] if "model" in saved else saved)
    initial_state = {k: v.clone() for k, v in model.state_dict().items()}

    delta_mhz = torch.linspace(-25., 30., 551)
    delta_dimless = delta_mhz * .060
    betas = torch.linspace(0., 2 * math.pi, 181)
    records = {}

    def evaluate(label, iq_fn, tp_us=.060):
        scaled_delta = delta_dimless * (tp_us / .060)
        iq = iq_fn(a.segments).expand(len(scaled_delta), -1)
        u = qutrit_propagate(iq, scaled_delta,
                             a.segments, delta_anharmonicity=-2 * math.pi * 222.34 * tp_us)
        transfer = max_transfer(u, betas)
        win = window_mhz(delta_mhz, transfer)
        records[label] = {"window_99_mhz": win, "window_width_mhz": None if win is None else win[1] - win[0],
                          "mean_transfer": float(transfer.mean()), "min_transfer": float(transfer.min())}
        np.savez(a.output / f"curve-{label}.npz", detuning_mhz=delta_mhz.numpy(), max_transfer=transfer.numpy())
        print(json.dumps({label: records[label]}), flush=True)

    model.eval()
    with torch.no_grad():
        evaluate("rectangular-60ns", rectangular_iq)
        for scale in (0.0, 1.0, -1.0):
            evaluate(f"drag20-hann-s{scale:+.0f}", lambda s, sc=scale: drag_iq("hann", s, sc, .020), tp_us=.020)
        for scale in (1.0, -1.0, 2.0, -2.0):
            evaluate(f"drag20-gauss-s{scale:+.0f}", lambda s, sc=scale: drag_iq("gaussian", s, sc, .020), tp_us=.020)
        _, initial_iq = neural_iq(model, a.segments)
        evaluate("two-level-nn-on-qutrit", lambda s: neural_iq(model, s)[1])

    model.train()
    optimizer = torch.optim.Adam(model.parameters(), lr=a.lr)
    with (a.output / "training.jsonl").open("w") as log:
        for step in range(1, a.iterations + 1):
            detuning = torch.rand(a.batch) * 1.9 - .8
            steps, iq = neural_iq(model, a.segments)
            u = qutrit_propagate(iq.expand(a.batch, -1), detuning, steps)
            # Historical local proxies, not the Pauli coefficients of Eq. (2).
            u00 = u[:, 0, 0]
            half_diff = (u00 - u[:, 1, 1]) / 2
            leakage = u[:, 2, 0].abs() ** 2 + u[:, 2, 1].abs() ** 2
            loss = (half_diff.real ** 2 + (u00.real - 2 ** -.5) ** 2 + 2 * leakage).mean()
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            optimizer.step()
            if step == 1 or step % 100 == 0 or step == a.iterations:
                row = {"step": step, "loss": float(loss.item()),
                       "leakage": float(leakage.mean().item()),
                       "seconds": time.perf_counter() - start}
                log.write(json.dumps(row) + "\n")
                log.flush()
                print(json.dumps(row), flush=True)
            if step % 1000 == 0 or step == a.iterations:
                torch.save({"model": model.state_dict(), "optimizer": optimizer.state_dict(),
                            "step": step, "rng": torch.get_rng_state()}, a.output / "checkpoint.pt")

    model.eval()
    with torch.no_grad():
        evaluate("qutrit-refined-nn", lambda s: neural_iq(model, s)[1])
        # 1024-segment convergence check on the final pulse.
        u_fine = qutrit_propagate(neural_iq(model, 1024)[1].expand(len(delta_dimless), -1),
                                  delta_dimless, 1024)
        transfer_fine = max_transfer(u_fine, betas)
        np.savez(a.output / "curve-qutrit-refined-nn-1024.npz",
                 detuning_mhz=delta_mhz.numpy(), max_transfer=transfer_fine.numpy())
        records["qutrit-refined-nn-1024"] = {
            "window_99_mhz": window_mhz(delta_mhz, transfer_fine),
            "max_transfer_diff_128_to_1024": float((transfer_fine - max_transfer(
                qutrit_propagate(neural_iq(model, a.segments)[1].expand(len(delta_dimless), -1),
                                 delta_dimless, a.segments), betas)).abs().max())}

    metrics = {"paper_reproduced": False,
               "paper_targets": {"robust_window_mhz": [-16.5, 22.0], "drag_window_mhz": [-13.5, 5.0]},
               "model": {"anharmonicity_mhz": -222.34, "dipole_ratio_lambda": 1.37,
                         "delta_definition": "H_11=-delta, H_22=Delta-2*delta; Delta=2*pi*alpha_s*T_p"},
               "local_differences": [
                   "Exact experimental DRAG envelope and coefficient unpublished; Hann pi/2 pulse with Q=-eta*dI/Delta tested.",
                   "Local qutrit loss uses Re(U00), Re((U00-U11)/2) and a leakage penalty, not Eq. (2) coefficients.",
                   "Real hardware decoherence (T1=131us, T2=64us) and experimental pulse distortions are excluded."],
               "iterations": a.iterations, "records": records,
               "seconds": time.perf_counter() - start,
               "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    save_json(a.output / "metrics.json", metrics)
    lines = ["method,window_99_low_mhz,window_99_high_mhz,paper_low_mhz,paper_high_mhz"]
    for label, rec in records.items():
        win = rec["window_99_mhz"]
        target = (-16.5, 22.0) if "nn" in label and "hann" not in label else (
            (-13.5, 5.0) if "drag" in label else ("", ""))
        lines.append(f"{label},{'' if win is None else win[0]},{'' if win is None else win[1]},{target[0]},{target[1]}")
    (a.output / "comparison.csv").write_text("\n".join(lines) + "\n")
    run.update(status="passed", exit_code=0, seconds=metrics["seconds"])
    save_json(a.output / "run.json", run)


if __name__ == "__main__":
    main()
