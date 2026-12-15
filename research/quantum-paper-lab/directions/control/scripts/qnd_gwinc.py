"""Recover Fig. 4 paths and simulate them with pygwinc 0.6.2."""
import argparse
import csv
import hashlib
from pathlib import Path

import numpy as np
from gwinc.noise import quantum as q
from gwinc.struct import Struct

DIGEST = 'c97de759dd67d80d5fb69ddd3074eb5c9f542397e746f78c07b0d0c0ccbcd680'
# One-based EPS moveto lines, after splitting on all Mac/Unix line endings.
STARTS = {'SQL': (4439,), 'conv': (4466, 4470), 'si': (4520, 4524),
          'vo': (4574,), 'sv': (4613,), 'fixed': (4740, 4792, 4845)}


def vertices(path):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError('Expected Fig4.eps from gr-qc/0008026v1 or v2')
    lines = data.decode('latin1').splitlines()
    for mode, starts in STARTS.items():
        points = []
        for start in starts:
            n = start
            while lines[n-1] != 'S':
                u, v, op = lines[n-1].split()
                if op != ('m' if n == start else 'l'):
                    raise ValueError(n)
                if n == start and points:
                    if (u, v) != points[-1][1:3]:
                        raise ValueError('Disconnected paths')
                else:
                    x = 10**(2*(float(u)-216.8252)/(455.624-216.8252)-1)
                    y = 10**(2*(float(v)-363.9834)/(487.9536-363.9834)-1)
                    points.append((n, u, v, x, y))
                n += 1
        yield mode, points


def simulate(x, mode):
    length, mass, omega, gamma = 4000., 30., 1.8e15, 2*np.pi*100
    c = q.const.c
    f = 100*x
    h_ref = np.sqrt(8*q.const.hbar/(mass*(gamma*length)**2))
    if mode == 'SQL':
        return np.sqrt(8*q.const.hbar/(mass*(2*np.pi*f*length)**2))/h_ref
    # Fully transmitting signal recycling mirror, zero detuning and losses.
    optics = Struct(BSLoss=0., coupling=1., Loss=0., PhotoDetectorEfficiency=1.,
                    SRM=Struct(CavityLength=0., Transmittance=1., Tunephase=np.pi),
                    ITM=Struct(Transmittance=4*length*gamma/c))
    ifo = Struct(Laser=Struct(Wavelength=2*np.pi*c/omega),
                 Infrastructure=Struct(Length=length), TCS=Struct(SRCloss=0.),
                 Suspension=Struct(Stage=[Struct(Mass=mass)]), Optics=optics)
    variational = mode in ('sv', 'vo')
    p = 10 if variational else 1
    power = Struct(pbs=p*mass*length**2*gamma**4/(4*omega))
    coeff, matrix, signal, loss = q.shotradSignalRecycledBnC(f, ifo, power)
    if np.any(loss):
        raise ValueError('Unexpected optical losses')
    k = 2*p/(x*x*(1+x*x))
    db = 10 if mode in ('si', 'sv', 'fixed') else 0
    params = Struct(SQZ_DB=db, ANTISQZ_DB=db, lambda_in=0., sqzType='Freq Independent')
    # Supply the ideal input angle array directly. No extra filter cavities.
    alpha = {'si': -np.arctan(1/k), 'sv': np.pi/2, 'fixed': -np.pi/4}.get(mode, 0.)
    noise = q.propagate_noise_fc_ifo(f, ifo, matrix, {}, params, alpha+0*x)['ASvac']
    v = np.array([k if variational else 0*x, np.ones_like(x)])

    def projected_power(field):
        return np.sum(abs(np.einsum('if,ijf->jf', v, field))**2, axis=0)

    return np.sqrt(coeff*projected_power(noise)/projected_power(signal))/h_ref


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('eps', type=Path)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    rows = []
    for name, points in vertices(args.eps):
        amplitudes = simulate(np.array([pt[3] for pt in points]), name)
        rows.extend((name, *pt, format(a, '.13g')) for pt, a in zip(points, amplitudes, strict=True))
    with args.output.open('w', encoding='utf-8', newline='') as out:
        w = csv.writer(out, lineterminator='\n')
        w.writerow(('curve', 'eps_line', 'u', 'v', 'x', 'paper', 'gwinc'))
        w.writerows(rows)
