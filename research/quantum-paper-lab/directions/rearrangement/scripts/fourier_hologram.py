"""AAAI 39967 Eqs. 3–4: phase-only U-Net and Fourier bottleneck.

This is a local reconstruction, not author code. Width, depth, modes, activation,
grid resolution and sampling are unpublished and must be recorded by the runner.
The two-corner rFFT implementation follows the public neuraloperator FNO guide:
https://neuraloperator.github.io/dev/theory_guide/fno.html
"""
import math

import numpy as np
import torch
from torch import nn


def farfield_intensity(phase):
    field = torch.exp(1j * phase)
    return torch.fft.fftshift(torch.fft.fft2(
        torch.fft.ifftshift(field, dim=(-2, -1)), norm='ortho'),
        dim=(-2, -1)).abs().square()


def npcc_loss(intensity, target):
    """Eq. 3, per image then batch mean; use all pixels, not only traps."""
    a = intensity.flatten(1)
    b = target.flatten(1)
    a = a - a.mean(1, keepdim=True)
    b = b - b.mean(1, keepdim=True)
    denominator = (a.square().sum(1) * b.square().sum(1)).sqrt().clamp_min(1e-12)
    return (1 - (a * b).sum(1) / denominator).mean()


class FourierBlock(nn.Module):
    def __init__(self, channels, modes):
        super().__init__()
        self.modes = modes
        # Real tensors with final real/imag axis also work with optimizer state.
        self.weights = nn.Parameter(torch.randn(2, channels, channels, modes, modes, 2)
                                    / channels)
        self.local = nn.Conv2d(channels, channels, 1)

    def forward(self, x):
        h, w = x.shape[-2:]
        m = min(self.modes, h // 2, w // 2 + 1)
        spectrum = torch.fft.rfft2(x, norm='ortho')
        out = torch.zeros_like(spectrum)
        weights = torch.view_as_complex(self.weights)
        out[:, :, :m, :m] = torch.einsum(
            'bixy,ioxy->boxy', spectrum[:, :, :m, :m], weights[0, :, :, :m, :m])
        out[:, :, -m:, :m] = torch.einsum(
            'bixy,ioxy->boxy', spectrum[:, :, -m:, :m], weights[1, :, :, :m, :m])
        return torch.relu(torch.fft.irfft2(out, s=(h, w), norm='ortho') + self.local(x))


def conv_pair(inputs, outputs):
    return nn.Sequential(nn.Conv2d(inputs, outputs, 3, padding=1), nn.ReLU(),
                         nn.Conv2d(outputs, outputs, 3, padding=1), nn.ReLU())


class PhaseUNet(nn.Module):
    """Common encoder/decoder; only the bottleneck differs in the ablation."""
    def __init__(self, width=8, depth=2, modes=4, fourier=True):
        super().__init__()
        self.stem = conv_pair(1, width)
        self.down = nn.ModuleList()
        self.up = nn.ModuleList()
        self.merge = nn.ModuleList()
        widths = [width * 2**i for i in range(depth + 1)]
        for a, b in zip(widths, widths[1:]):
            self.down.append(nn.Sequential(nn.Conv2d(a, b, 3, stride=2, padding=1),
                                           nn.ReLU(), conv_pair(b, b)))
        self.bottleneck = (FourierBlock(widths[-1], modes) if fourier
                           else conv_pair(widths[-1], widths[-1]))
        for a, b in zip(widths[::-1], widths[-2::-1]):
            self.up.append(nn.ConvTranspose2d(a, b, 2, stride=2))
            self.merge.append(conv_pair(2 * b, b))
        self.output = nn.Conv2d(width, 1, 1)

    def forward(self, target):
        x = self.stem(target)
        skips = []
        for layer in self.down:
            skips.append(x)
            x = layer(x)
        x = self.bottleneck(x)
        for up, merge, skip in zip(self.up, self.merge, reversed(skips)):
            x = merge(torch.cat([up(x), skip], dim=1))
        return math.pi * torch.tanh(self.output(x))


def static_targets(count, image, spots, seed):
    """Equal unit-intensity traps on a randomly occupied, two-pixel grid.

    Local sampling convention: draw without replacement from the central 80%
    square grid, so every image has the requested number of distinct traps.
    """
    rng = np.random.default_rng(seed)
    axis = np.arange(max(1, image // 10), image - image // 10, 2)
    rows, cols = np.meshgrid(axis, axis, indexing='ij')
    positions = np.stack([rows.ravel(), cols.ravel()], axis=1)
    if spots > len(positions):
        raise ValueError(f'{spots} traps do not fit the {len(positions)} grid sites')
    targets = np.zeros((count, 1, image, image), dtype=np.float32)
    for target in targets:
        chosen = positions[rng.choice(len(positions), size=spots, replace=False)]
        target[0, chosen[:, 0], chosen[:, 1]] = 1
    return targets


def optical_metrics(intensity, target):
    """Paper e/u/s: unitless efficiency and uniformity, percent SD."""
    intensity, target = np.asarray(intensity), np.asarray(target)
    powers = intensity[target > 0]
    amplitude = np.sqrt(powers)
    return dict(efficiency=float(powers.sum() / intensity.sum()),
                uniformity=float(1 - (amplitude.max() - amplitude.min()) /
                                 max(amplitude.max() + amplitude.min(), 1e-30)),
                percent_std=float(100 * powers.std() / max(powers.mean(), 1e-30)))
