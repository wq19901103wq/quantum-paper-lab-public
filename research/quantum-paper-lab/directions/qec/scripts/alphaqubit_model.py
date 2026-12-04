"""AlphaQubit 2024 scaling architecture, reconstructed from public Methods.

Source: doi:10.1038/s41586-024-08148-8, supplement algorithms 1--5 and
Extended Data Fig. 8. This is an independent PyTorch implementation, not
author weights/code. Noise generation and full training are separate tasks.
The scaling experiments omit attention bias. See ALPHAQUBIT_COMPARISON.md
for unspecified implementation choices; no claim of numerical equivalence.
"""
from dataclasses import dataclass
import math

import torch
from torch import nn
from torch.nn import functional as F


@dataclass(frozen=True)
class ScalingConfig:
    width: int = 256
    layers: int = 3
    heads: int = 4
    key_size: int = 32
    value_size: int = 32  # Not explicit in the table; local choice.
    conv_channels: int = 128
    dilations: tuple = (1, 2, 4)
    dense_widening: int = 5
    feature_layers: int = 2
    readout_layers: int = 4
    readout_width: int = 32
    readout_widening: int = 2
    input_features: int = 2  # measurement, temporal difference; optionally 4.


class ResidualMLP(nn.Module):
    """Two affine maps per residual block; GELU is a local completion choice."""

    def __init__(self, width, layers, widening=1):
        super().__init__()
        self.blocks = nn.ModuleList([
            nn.Sequential(nn.Linear(width, width * widening), nn.GELU(),
                          nn.Linear(width * widening, width))
            for _ in range(layers)])

    def forward(self, x):
        for block in self.blocks:
            x = x + block(x)
        return x


class StabilizerEmbedder(nn.Module):
    def __init__(self, count, config):
        super().__init__()
        width = config.width
        # One matrix equals the sum of scalar-feature linear projections.
        self.bulk_projection = nn.Linear(config.input_features, width)
        self.final_projection = nn.Linear(config.input_features, width)
        self.bulk_index = nn.Parameter(torch.empty(count, width))
        self.final_index = nn.Parameter(torch.empty(count, width))
        self.undefined_final = nn.Parameter(torch.empty(width))
        self.resnet = ResidualMLP(width, config.feature_layers)
        for value in (self.bulk_index, self.final_index, self.undefined_final):
            nn.init.normal_(value, std=0.02)

    def forward(self, features, *, final=False, defined=None):
        if not final:
            return self.resnet(self.bulk_projection(features) + self.bulk_index)
        if defined is None:
            raise ValueError('Final inputs require an explicit on-basis mask.')
        mask = torch.as_tensor(defined, device=features.device, dtype=torch.bool)
        if mask.ndim == 1:
            mask = mask.unsqueeze(0)
        # Undefined data may contain NaNs. Remove BEFORE projection/backprop.
        safe = torch.where(mask[..., None], features, torch.zeros_like(features))
        known = self.final_projection(safe) + self.final_index
        embedded = torch.where(mask[..., None], known, self.undefined_final)
        return self.resnet(embedded)


class Layout(nn.Module):
    """Explicit [y,x] stabilizer positions on a (distance+1)^2 grid."""

    def __init__(self, distance, coordinates):
        super().__init__()
        xy = torch.as_tensor(coordinates)
        if (distance < 3 or distance % 2 != 1
                or xy.shape != (distance * distance - 1, 2)
                or not torch.equal(xy, xy.long())
                or torch.any(xy < 0) or torch.any(xy > distance)):
            raise ValueError('Expected d^2-1 integer [y,x] positions in [0,d].')
        linear = xy[:, 0].long() * (distance + 1) + xy[:, 1].long()
        if linear.unique().numel() != linear.numel():
            raise ValueError('Stabilizer coordinates must be unique.')
        self.distance = distance
        self.register_buffer('indices', linear)

    def scatter(self, x, padding):
        side = self.distance + 1
        grid = padding.reshape(1, 1, -1).expand(x.shape[0], side * side, -1)
        return grid.index_copy(1, self.indices, x).reshape(x.shape[0], side, side, -1)

    def gather(self, grid):
        return grid.flatten(1, 2).index_select(1, self.indices)


class Attention(nn.Module):
    def __init__(self, config):
        super().__init__()
        self.heads, self.key_size = config.heads, config.key_size
        self.value_size = config.value_size
        self.query = nn.Linear(config.width, config.heads * config.key_size)
        self.key = nn.Linear(config.width, config.heads * config.key_size)
        self.value = nn.Linear(config.width, config.heads * config.value_size)
        self.output = nn.Linear(config.heads * config.value_size, config.width)

    def forward(self, x, bias=None):
        batch, count, _ = x.shape
        def split(projection):
            return projection(x).reshape(batch, count, self.heads, -1).transpose(1, 2)
        q, k, v = split(self.query), split(self.key), split(self.value)
        scores = q @ k.transpose(-1, -2)
        if bias is not None:
            scores = scores + bias  # Algorithm 1: add BEFORE scaling.
        weights = (scores / math.sqrt(self.key_size)).softmax(dim=-1)
        attended = (weights @ v).transpose(1, 2).reshape(batch, count, -1)
        return self.output(attended)


class GatedDense(nn.Module):
    def __init__(self, config):
        super().__init__()
        expanded = config.width * config.dense_widening
        if expanded % 2:
            raise ValueError('The gated width must be even.')
        self.first = nn.Linear(config.width, expanded)
        self.second = nn.Linear(expanded // 2, config.width)

    def forward(self, x):
        left, right = self.first(x).chunk(2, dim=-1)
        return self.second(F.gelu(left) * right)


class ScatteringConv(nn.Module):
    def __init__(self, config):
        super().__init__()
        self.padding = nn.Parameter(torch.zeros(config.width))
        self.norms = nn.ModuleList([nn.LayerNorm(config.width) for _ in config.dilations])
        self.convs = nn.ModuleList([nn.Conv2d(config.width, config.conv_channels, 3,
            padding=dilation, dilation=dilation) for dilation in config.dilations])
        self.projections = nn.ModuleList([
            nn.Conv2d(config.conv_channels, config.width, 1)
            if config.conv_channels != config.width else nn.Identity()
            for _ in config.dilations])

    def forward(self, x, layout):
        grid = layout.scatter(x, self.padding)
        for norm, conv, projection in zip(self.norms, self.convs, self.projections):
            delta = projection(F.gelu(conv(norm(grid).permute(0, 3, 1, 2))))
            grid = grid + delta.permute(0, 2, 3, 1)
        return layout.gather(grid)


class SyndromeTransformer(nn.Module):
    def __init__(self, config):
        super().__init__()
        self.attention_norm = nn.LayerNorm(config.width)
        self.attention = Attention(config)
        self.dense_norm = nn.LayerNorm(config.width)
        self.dense = GatedDense(config)
        self.conv = ScatteringConv(config)

    def forward(self, x, layout):
        x = x + self.attention(self.attention_norm(x))
        x = x + self.dense(self.dense_norm(x))
        return self.conv(x, layout)


class LineReadout(nn.Module):
    def __init__(self, config, logical_axis):
        super().__init__()
        if logical_axis not in ('row', 'column'):
            raise ValueError('logical_axis must be row or column.')
        # Grid axes are y,x. Perpendicular pooling: row -> y, column -> x.
        self.pool_axis = 1 if logical_axis == 'row' else 2
        self.padding = nn.Parameter(torch.zeros(config.width))
        self.conv = nn.Conv2d(config.width, config.width, 2)
        self.reduce = nn.Linear(config.width, config.readout_width)
        self.resnet = ResidualMLP(config.readout_width, config.readout_layers,
                                  config.readout_widening)
        self.output = nn.Linear(config.readout_width, 1)

    def forward(self, state, layout):
        grid = layout.scatter(state, self.padding).permute(0, 3, 1, 2)
        data = self.conv(grid).permute(0, 2, 3, 1)
        lines = self.reduce(data).mean(dim=self.pool_axis)
        return self.output(self.resnet(lines)).squeeze(-1)


class AlphaQubit(nn.Module):
    """Per-stabilizer recurrence with explicit bulk/final input distinction.

    Inputs: bulk [B,T,N,F], final [B,N,F], final_defined [N] or [B,N].
    Output: logits [B,d]. Preserve the dataset label order and evaluate its
    original label zero (public d3 data order is descending y). Intermediate
    targets must come from a simulator,
    never from future measurements. No fixed duration or round embeddings.
    """

    def __init__(self, distance, coordinates, logical_axis='row', config=None):
        super().__init__()
        self.config = config or ScalingConfig()
        self.layout = Layout(distance, coordinates)
        self.embedder = StabilizerEmbedder(distance * distance - 1, self.config)
        self.layers = nn.ModuleList([
            SyndromeTransformer(self.config) for _ in range(self.config.layers)])
        self.readout = LineReadout(self.config, logical_axis)
        self.next_stabilizer = nn.Linear(self.config.width, 1)

    def initial_state(self, features):
        return features.new_zeros(features.shape[0], len(self.layout.indices), self.config.width)

    def step(self, state, features, *, final=False, defined=None):
        embedded = self.embedder(features, final=final, defined=defined)
        state = (state + embedded) / math.sqrt(2)
        for layer in self.layers:
            state = layer(state, self.layout)
        return state

    def finish(self, state, final_features, defined):
        final_state = self.step(state, final_features, final=True, defined=defined)
        return self.readout(final_state, self.layout)

    def forward(self, bulk, final_features, final_defined):
        state = self.initial_state(final_features)
        for features in bulk.unbind(dim=1):
            state = self.step(state, features)
        return self.finish(state, final_features, final_defined)

    def prefixes(self, bulk, final_features, final_defined):
        """Fork final branches without feeding them into the bulk recurrence.

        final_features [B,T,N,F] must represent independent hypothetical
        terminations. Prefix t here follows bulk measurements 0..t inclusive;
        the data adapter is responsible for the paper's round convention.
        Auxiliary outputs predict the next stabilizer measurements from the
        bulk state; caller masks the last step and unavailable targets.
        """
        if bulk.shape != final_features.shape:
            raise ValueError('Each bulk prefix needs matching final features.')
        state = self.initial_state(bulk[:, 0])
        logits, auxiliary = [], []
        for index in range(bulk.shape[1]):
            state = self.step(state, bulk[:, index])
            logits.append(self.finish(state, final_features[:, index], final_defined))
            auxiliary.append(self.next_stabilizer(state).squeeze(-1))
        return torch.stack(logits, dim=1), torch.stack(auxiliary, dim=1)
