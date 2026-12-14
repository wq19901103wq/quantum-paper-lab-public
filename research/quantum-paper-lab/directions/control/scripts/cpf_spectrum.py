"""Independent frequency-domain Fig. 2 calculation, Python standard library only.

Run: python3 research/quantum-paper-lab/directions/control/scripts/cpf_spectrum.py
Fourier convention exp(-i*w*t): D=(1/2+iw)(a*gamma+iw)+g*g,
C/F=-(a*gamma+iw)/D, E/F=ig/D, R=1+C/F.
Parseval integrates the entire causal output, including its post-T tail.
The DFT samples the continuous spectrum with spacing 2*pi/(padding*T).
Zero padding controls periodic-image error; midpoint sampling controls aliasing.
No original.csv values or empirical loss formula enter this calculation.
"""

import cmath
from functools import lru_cache
import json
import math


def fft(values):
    """Unnormalised radix-two forward FFT."""
    out = list(map(complex, values))
    n = len(out)
    if n < 1 or n & (n - 1):
        raise ValueError('FFT length must be a positive power of two')
    j = 0
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j ^= bit
        if i < j:
            out[i], out[j] = out[j], out[i]
    size = 2
    while size <= n:
        root = cmath.exp(-2j * math.pi / size)
        half = size // 2
        for start in range(0, n, size):
            phase = 1
            for k in range(start, start + half):
                left, right = out[k], phase * out[k + half]
                out[k], out[k + half] = left + right, left - right
                phase *= root
        size *= 2
    return out


@lru_cache(maxsize=32)
def spectrum(T, samples=4096, padding=8):
    """Unit-input-energy spectral quadrature (angular frequency, weight)."""
    pulse = [math.exp(-((i + .5) / samples - .5)**2 * 25)
             for i in range(samples)]
    n = samples * padding
    transformed = fft(pulse + [0.] * (n - samples))
    scale = n * math.fsum(x*x for x in pulse)
    dw = 2 * math.pi / (padding * T)
    return tuple(((k if k <= n//2 else k-n) * dw, abs(z)**2 / scale)
                 for k, z in enumerate(transformed))


def transfer(w, g, gamma, a):
    if g == 0:
        return 1 - 1 / (.5 + 1j*w), 0j
    d = a * gamma + 1j*w
    denominator = (.5 + 1j*w) * d + g*g
    return 1 - d / denominator, 1j*g / denominator


def solve(a, T, g, gamma=1., samples=4096, padding=8, cutoff=32.):
    empty_norm, coupled_norm, overlap0, overlap1, loss, mass = ([] for _ in range(6))
    for w, weight in spectrum(T, samples, padding):
        if abs(w) > cutoff:
            continue
        r0, _ = transfer(w, 0, gamma, a)
        r1, e = transfer(w, g, gamma, a)
        mass.append(weight)
        empty_norm.append(weight * abs(r0)**2)
        coupled_norm.append(weight * abs(r1)**2)
        overlap0.append(weight * r0.real)
        overlap1.append(weight * r1.real)
        loss.append(weight * 2*a*gamma * abs(e)**2)
    # Real input and resonant transfer give conjugate symmetry: overlaps real.
    n0, n1 = math.fsum(empty_norm), math.fsum(coupled_norm)
    F = ((2 - math.fsum(overlap0)/math.sqrt(n0)
          + math.fsum(overlap1)/math.sqrt(n1))/4)**2
    return dict(a=a, T=T, g=g, gamma=gamma, F=F, Ps=math.fsum(loss),
                spectral_mass=math.fsum(mass), energy_residual=n1+math.fsum(loss)-1)


def cases():
    for a in (1., .5):
        for T in (100, 120, 150, 180, 240):
            yield a, T, 3, 1.
        for g in range(2, 7):
            yield a, 120, g, 1.
        yield a, 120, 25/8, 5.2/8


def main():
    rows = []
    for args in cases():
        fine = solve(*args)
        coarse = solve(*args, samples=2048, padding=4, cutoff=16.)
        fine.update(delta_F=abs(fine['F']-coarse['F']),
                    delta_Ps=abs(fine['Ps']-coarse['Ps']))
        rows.append(fine)
    print('[\n' + ',\n'.join(json.dumps(row, allow_nan=False) for row in rows) + '\n]')


if __name__ == '__main__':
    main()
