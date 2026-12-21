"""Checks for the QKeras 1--8 bit SNAP quantization script."""
import importlib.util
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import qudit_snap_quantize as quantize  # noqa: E402


class SnapQuantizeTests(unittest.TestCase):
    @unittest.skipIf(quantize.tf is None, "requires QKeras")
    def test_rectification_and_sign_budget(self):
        x = quantize.tf.constant([[-.5, .5]])
        for legacy, expected in [(False, 0.), (True, -.5)]:
            model, _ = quantize.build_qat_model((2,), 4, legacy_signed=legacy)
            np.testing.assert_equal(model.layers[1](x).numpy(), [[expected, .5]])
        model, _ = quantize.build_qat_model((2,), 4, extra_sign=True)
        self.assertEqual(model.layers[0].kernel_quantizer.bits, 5)
        self.assertEqual(model.layers[1].quantizer.bits, 4)

    def test_zero_pulse_and_leakage_preservation(self):
        operators = quantize.snap_operators(segments=64)
        angles = np.array([-1.0, 0.0, 1.2])
        infidelity, leakage = quantize.evaluate_coefficients(
            np.zeros((3, 32)), angles, operators)
        # No drive: U=I_5, so |Tr(SNAP(alpha)^dag)/5|^2 = (17 + 8*cos(alpha))/25.
        np.testing.assert_allclose(infidelity, 8 / 25 * (1 - np.cos(angles)), atol=1e-12)
        np.testing.assert_allclose(leakage, 0.0, atol=1e-12)

    def test_matches_jax_propagator(self):
        try:
            import jax  # noqa: F401
            import jax.numpy as jnp
            from qudit_snap import Config, make_propagator
        except ImportError:
            self.skipTest("JAX propagator available only in the JAX environment")
        rng = np.random.default_rng(7)
        coefficients = rng.normal(size=(4, 32)) * 0.05
        angles = np.linspace(-2.0, 2.0, 4)
        infidelity, _ = quantize.evaluate_coefficients(coefficients, angles, quantize.snap_operators())
        propagator = make_propagator(Config())
        target = jnp.exp(1j * jnp.asarray(angles)[:, None] * (jnp.arange(5) == 1))
        blocks = jax.vmap(propagator)(jnp.asarray(coefficients))
        overlap = jnp.abs(jnp.einsum('ni,ni->n', target.conj(), blocks[:, :, 0, 0])) / 5
        np.testing.assert_allclose(infidelity, np.asarray(1 - overlap ** 2), rtol=1e-10, atol=1e-12)

    @unittest.skipUnless(importlib.util.find_spec("qkeras"), "QKeras isolated environment required")
    def test_qkeras_model_and_fixed_point_forward(self):
        import tensorflow as tf
        tf.keras.utils.set_random_seed(3)
        model, dense_layers = quantize.build_qat_model([8, 4], 4)
        weights = [d.kernel.numpy() for d in dense_layers]
        biases = [d.bias.numpy() for d in dense_layers]
        center, scale = np.zeros(32), np.ones(())
        x = np.linspace(-1, 1, 6, dtype=np.float32)[:, None]
        angles = x[:, 0] * np.pi
        summary, coeff = quantize.evaluate_model(model, angles, center, scale,
                                                 quantize.snap_operators(segments=32))
        np.testing.assert_allclose(coeff, model.predict(x, verbose=0), atol=1e-6)
        self.assertEqual(summary["paper_mean_below_1e-2"], summary["mean_infidelity"] < 1e-2)
        self.assertEqual(weights[0].shape, (1, 8))


if __name__ == "__main__":
    unittest.main()
