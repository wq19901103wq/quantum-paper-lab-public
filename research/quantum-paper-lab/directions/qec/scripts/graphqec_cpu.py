"""Whole-shot CPU inference for GraphQEC's FLA v0.3.0 operations.

Equations follow flash-linear-attention v0.3.0 (17dd566), specifically
fused_recurrent.py, convolution.py and fused_norm_gate.py. This is a slow
PyTorch reference backend, not a replacement architecture or CUDA benchmark.
Copyright (c) 2023-2025 Songlin Yang. MIT; see FLA_LICENSE.txt.
"""
import sys
import types

import torch
from torch import nn
from torch.nn import functional as F


def unsupported(*args, **kwargs):
    raise NotImplementedError("CPU adapter supports unmasked whole-shot inference only")


class RMSNorm(nn.Module):
    def __init__(self, hidden_size, eps=1e-5, **kwargs):
        super().__init__()
        if kwargs:
            raise NotImplementedError(kwargs)
        self.weight = nn.Parameter(torch.ones(hidden_size))
        self.register_parameter("bias", None)
        self.eps = eps

    def forward(self, x):
        xf = x.float()
        return (xf * torch.rsqrt(xf.square().mean(-1, keepdim=True) + self.eps)
                * self.weight.float()).to(x.dtype)


class FusedRMSNormGated(RMSNorm):
    def forward(self, x, g):
        xf = x.float()
        return (xf * torch.rsqrt(xf.square().mean(-1, keepdim=True) + self.eps)
                * self.weight.float() * F.silu(g.float())).to(x.dtype)


class ShortConvolution(nn.Conv1d):
    def __init__(self, hidden_size, kernel_size, bias=False, activation="silu"):
        super().__init__(hidden_size, hidden_size, kernel_size,
                         groups=hidden_size, bias=bias, padding=kernel_size - 1)
        if activation not in (None, "silu", "swish"):
            raise NotImplementedError(activation)
        self.activation = activation

    def forward(self, x, cache=None, output_final_state=False, cu_seqlens=None):
        if cache is not None or output_final_state or cu_seqlens is not None:
            unsupported()
        y = F.conv1d(x.float().transpose(1, 2), self.weight.float(),
                     None if self.bias is None else self.bias.float(),
                     padding=self.padding, groups=self.groups)[..., :x.shape[1]]
        if self.activation is not None:
            y = F.silu(y)
        return y.transpose(1, 2).to(x.dtype), None


def recurrent(q, k, v, g, beta, initial_state=None, output_final_state=False,
              cu_seqlens=None, use_qk_l2norm_in_kernel=False, scale=None):
    if cu_seqlens is not None:
        unsupported()
    qf, kf, vf = q.float(), k.float(), v.float()
    if use_qk_l2norm_in_kernel:
        qf = qf * torch.rsqrt(qf.square().sum(-1, keepdim=True) + 1e-6)
        kf = kf * torch.rsqrt(kf.square().sum(-1, keepdim=True) + 1e-6)
    qf = qf * (q.shape[-1] ** -0.5 if scale is None else scale)
    b, t, h, dk = q.shape
    state = (torch.zeros(b, h, dk, v.shape[-1], device=q.device)
             if initial_state is None else initial_state.float().clone())
    outputs = []
    for i in range(t):
        state = state * g[:, i].float().exp()[..., None, None]
        ki = kf[:, i]
        delta = beta[:, i].float()[..., None] * (vf[:, i] - (state * ki[..., None]).sum(-2))
        state = state + ki[..., None] * delta[..., None, :]
        outputs.append((state * qf[:, i, :, :, None]).sum(-2))
    return torch.stack(outputs, dim=1).to(v.dtype), state if output_final_state else None


def install():
    """Explicit opt-in before importing GraphQEC; never override a loaded FLA."""
    if "fla" in sys.modules:
        raise RuntimeError("FLA already loaded")
    for name in ("fla", "fla.layers", "fla.layers.utils", "fla.modules", "fla.ops", "fla.ops.gated_delta_rule"):
        module = types.ModuleType(name)
        module.__path__ = []
        sys.modules[name] = module
    for name in ("get_unpad_data", "index_first_axis", "pad_input"):
        setattr(sys.modules["fla.layers.utils"], name, unsupported)
    for cls in (RMSNorm, FusedRMSNormGated, ShortConvolution):
        setattr(sys.modules["fla.modules"], cls.__name__, cls)
    sys.modules["fla.ops.gated_delta_rule"].fused_recurrent_gated_delta_rule = recurrent
    sys.modules["fla.ops.gated_delta_rule"].chunk_gated_delta_rule = unsupported
