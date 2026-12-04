"""Numerical and causal checks for the portable inference equations."""
import unittest
import torch
from graphqec_cpu import ShortConvolution, FusedRMSNormGated, recurrent


class CPUOperators(unittest.TestCase):
    def test_causal_convolution(self):
        torch.manual_seed(71)
        conv = ShortConvolution(3, 4).to(torch.bfloat16)
        x = torch.randn(2, 9, 3).to(torch.bfloat16)
        expected = torch.zeros_like(x, dtype=torch.float32)
        for t in range(9):
            for j in range(4):
                if t - 3 + j >= 0:
                    expected[:, t] += x[:, t-3+j].float() * conv.weight[:, 0, j].float()
        expected = torch.nn.functional.silu(expected).to(x.dtype)
        actual, _ = conv(x)
        torch.testing.assert_close(actual, expected)
        changed = x.clone()
        changed[:, 5:] += 5
        torch.testing.assert_close(conv(changed)[0][:, :5], actual[:, :5])

    def test_norm_gate(self):
        torch.manual_seed(81)
        norm = FusedRMSNormGated(7).to(torch.bfloat16)
        x, g = (torch.randn(3, 4, 7).to(torch.bfloat16) for _ in range(2))
        expected = x.double() / torch.sqrt(x.double().square().mean(-1, keepdim=True) + norm.eps)
        expected *= norm.weight.double() * g.double() / (1 + torch.exp(-g.double()))
        torch.testing.assert_close(norm(x, g), expected.to(x.dtype))

    def test_recurrence_against_matrix_updates(self):
        torch.manual_seed(91)
        q, k, v = (torch.randn(2, 6, 3, 4) for _ in range(3))
        g = -torch.rand(2, 6, 3)
        beta = torch.rand(2, 6, 3)
        actual, state = recurrent(q, k, v, g, beta, output_final_state=True,
                                  use_qk_l2norm_in_kernel=True)
        qn = q.double() / torch.sqrt(q.double().square().sum(-1, keepdim=True) + 1e-6) / 2
        kn = k.double() / torch.sqrt(k.double().square().sum(-1, keepdim=True) + 1e-6)
        s = torch.zeros(2, 3, 4, 4, dtype=torch.double)
        expected = []
        for t in range(6):
            kt = kn[:, t, :, :, None]
            transition = torch.eye(4) - beta[:, t, :, None, None] * (kt @ kt.transpose(-1, -2))
            s = g[:, t, :, None, None].double().exp() * (transition @ s)
            s += beta[:, t, :, None, None] * kt @ v[:, t, :, None, :].double()
            expected.append((qn[:, t, :, None, :] @ s).squeeze(-2))
        torch.testing.assert_close(actual.double(), torch.stack(expected, 1), atol=2e-6, rtol=2e-5)
        torch.testing.assert_close(state.double(), s, atol=2e-6, rtol=2e-5)


if __name__ == "__main__":
    unittest.main()
