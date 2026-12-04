"""Architectural regression tests, not a paper-accuracy evaluation."""
from dataclasses import replace
from pathlib import Path
import sys

import pytest
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from alphaqubit_model import AlphaQubit, Attention, Layout, ScalingConfig

torch.set_num_threads(1)
COORDS = [(0, 1), (1, 1), (1, 2), (1, 3), (2, 0), (2, 1), (2, 2), (3, 2)]
MASK = torch.tensor([True, False, True, False, True, False, True, False])
SMALL = ScalingConfig(width=16, layers=1, heads=2, key_size=4, value_size=4,
                      conv_channels=8, readout_width=8, readout_layers=1)


def model():
    torch.manual_seed(23)
    return AlphaQubit(3, COORDS, config=SMALL)


def test_layout_roundtrip_and_padding_gradients():
    layout = Layout(3, COORDS)
    x = torch.randn(2, 8, 5, requires_grad=True)
    padding = torch.ones(5, requires_grad=True)
    grid = layout.scatter(x, padding)
    torch.testing.assert_close(layout.gather(grid), x)
    grid.sum().backward()
    torch.testing.assert_close(x.grad, torch.ones_like(x))
    torch.testing.assert_close(padding.grad, torch.full_like(padding, 16))
    with pytest.raises(ValueError):
        Layout(3, [(0, 0)] * 8)


def test_undefined_final_is_not_measured_zero_and_cannot_leak():
    net = model()
    inputs = torch.zeros(2, 8, 2)
    known = net.embedder(inputs, final=True, defined=MASK)
    inputs[:, ~MASK] = float('nan')
    missing = net.embedder(inputs, final=True, defined=MASK)
    torch.testing.assert_close(known, missing)
    assert not torch.allclose(known[:, 0], known[:, 1])
    missing.sum().backward()
    assert all(torch.isfinite(p.grad).all() for p in net.embedder.parameters()
               if p.grad is not None)
    with pytest.raises(ValueError):
        net.embedder(inputs, final=True)


def test_prefix_matches_independent_terminations_and_has_no_future_leak():
    net = model()
    bulk, final = torch.randn(2, 3, 8, 2), torch.randn(2, 3, 8, 2)
    out, aux = net.prefixes(bulk, final, MASK)
    assert out.shape == (2, 3, 3) and aux.shape == (2, 3, 8)
    for t in range(3):
        torch.testing.assert_close(out[:, t], net(bulk[:, :t+1], final[:, t], MASK))
    changed_bulk, changed_final = bulk.clone(), final.clone()
    changed_bulk[:, 2] += 8
    changed_final[:, 0] += 8
    changed, _ = net.prefixes(changed_bulk, changed_final, MASK)
    # A prior final branch is never fed back into the next bulk state.
    torch.testing.assert_close(changed[:, 1], out[:, 1])


def test_attention_bias_precedes_scaling():
    cfg = replace(SMALL, width=4, heads=1, key_size=4, value_size=4)
    attn = Attention(cfg)
    with torch.no_grad():
        for p in attn.parameters():
            p.zero_()
        attn.value.weight.copy_(torch.eye(4))
        attn.output.weight.copy_(torch.eye(4))
    inputs = torch.eye(4)[:2].unsqueeze(0)
    bias = torch.tensor([[[[0., 2.], [0., 2.]]]])
    result = attn(inputs, bias)
    expected = (bias[0] / 2).softmax(-1) @ inputs
    torch.testing.assert_close(result, expected)


def test_full_model_backpropagates_through_each_spatial_block():
    net = model()
    bulk, final = torch.randn(2, 2, 8, 2), torch.randn(2, 8, 2)
    loss = net(bulk, final, MASK).square().mean()
    loss.backward()
    for layer in net.layers:
        for conv in layer.conv.convs:
            assert conv.weight.grad is not None
            assert conv.weight.grad.abs().sum() > 0
    assert net(torch.randn(2, 5, 8, 2), final, MASK).shape == (2, 3)
