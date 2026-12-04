"""Numerical/transition checks against the released MOT files, without TF1."""
import ast
from copy import deepcopy
import os
from pathlib import Path
import random
import tempfile
import unittest

import h5py
import numpy as np
from scipy.special import expit
import torch

from mot import DDPG, ImageGenerator, MOT, Replay
from mot_replay_storage import CompressedFrames, migrate
from run_mot import episode


SOURCE = Path(os.environ.get("MOT_SOURCE", "tmp/research-all/mot"))
DATA = SOURCE / "exp_MOT_dataset/FluoImgs7_results"


class MOTTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(1)
        cls.generator = ImageGenerator(DATA / "MOT_fluo_img_generator.h5")

    def test_generator_independent_numpy_nhwc(self):
        # Independent float64 NHWC convolution from the original H5 arrays.
        probes = np.array([[.25, .4], [.75, .9]], dtype=np.float64)
        with h5py.File(DATA / "MOT_fluo_img_generator.h5") as f:
            group = f["model_weights/dense/dense"]
            x = np.maximum(probes @ group["kernel:0"][:] + group["bias:0"][:], 0).reshape(-1, 4, 4, 64)
            for i in range(6):
                name = "conv2d" + (f"_{i}" if i else "")
                group = f[f"model_weights/{name}/{name}"]
                if i in (0, 1, 4):
                    x = np.pad(x, ((0, 0), (1, 1), (1, 1), (0, 0)))
                windows = np.lib.stride_tricks.sliding_window_view(x, (3, 3), axis=(1, 2))
                x = np.einsum("nhwcij,ijco->nhwo", windows, group["kernel:0"][:], optimize=True) + group["bias:0"][:]
                x = expit(x) if i == 5 else np.maximum(x, 0)
                if i < 4:
                    x = x.repeat(2, axis=1).repeat(2, axis=2)
        with torch.no_grad():
            actual = self.generator(torch.tensor(probes, dtype=torch.float32)).numpy()
        error = float(np.max(np.abs(x[..., 0] - actual)))
        print("generator numpy/torch max_abs_error", error)
        np.testing.assert_allclose(actual, x[..., 0], atol=3e-6, rtol=3e-5)

    def test_environment_against_author_methods(self):
        # Execute only the author's pure simulator methods. No TensorFlow or
        # library behavior is mocked into those physical transition formulas.
        tree = ast.parse((SOURCE / "rl_coach/environments/ContMOT_environment.py").read_text())
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "ContMOTEnvironment")
        selected = {"_restart_environment_episode", "loading", "temperature", "_take_action"}
        author_rng = random.Random(123)
        namespace = {"np": np, "random": author_rng}
        code = ast.Module(body=[n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name in selected], type_ignores=[])
        exec(compile(ast.fix_missing_locations(code), "author_selected_methods", "exec"), namespace)
        Original = type("Original", (), {name: namespace[name] for name in selected})
        port = MOT(DATA, self.generator, 123)
        author = Original()
        for name in ("L_intrp", "T_exp", "det_T", "logT_intrp"):
            setattr(author, name, getattr(port, name))
        author.img_size, author.Ttot, author.var_det, author.NEv, author.det_hist = 50, 25, 1, 10, []
        for shot in (1, 6):
            port.reset(shot)
            author.evalshot_idx = shot
            author._restart_environment_episode()
            for action in np.tile([-.2, .4, .8, 1.2, .5], 5):
                port.step(float(action))
                author._take_action([float(np.clip(action, 0, 1))])
                np.testing.assert_array_equal([port.Natoms, port.Temp, port.det_off, port.det, port.t],
                                              [author.Natoms, author.Temp, author.det_off, author.det, author.t])
            self.assertAlmostEqual(port.reward, author.Natoms / author.Temp / 25 if author.Natoms >= .1 else 0)

    def test_replay_stack_terminals_and_resume(self):
        with tempfile.TemporaryDirectory() as path:
            replay = Replay(path, 3)
            for ep in range(2):
                frames = np.broadcast_to((ep * 100 + np.arange(26))[:, None, None], (26, 50, 50))
                replay.add(frames, np.column_stack((np.arange(26) / 25, np.full(26, ep))),
                           np.arange(25) - 10, np.eye(1, 25, 24)[0] * (ep + 1))
            batch = replay.sample(np.random.default_rng(42), 2000)
            x, m, a, r, nx, nm, terminal = [v.numpy() for v in batch]
            steps = np.rint(m[:, 0] * 25).astype(int)
            episode_ids = m[:, 1].astype(int)
            expected = np.maximum(steps[:, None] + np.arange(-3, 1), 0) + 100 * episode_ids[:, None]
            np.testing.assert_array_equal(x[:, :, 0, 0], expected)
            np.testing.assert_array_equal(nx[:, -1, 0, 0], steps + 1 + 100 * episode_ids)
            np.testing.assert_array_equal(a[:, 0], steps - 10)
            np.testing.assert_array_equal(terminal[:, 0], steps == 24)
            replay.flush()
            resumed = Replay(path, 3, completed=1)
            self.assertTrue((resumed.sample(np.random.default_rng(42), 500)[0][:, -1] < 100).all())

    def test_actor_gradient_uses_old_mean_q(self):
        torch.manual_seed(7)
        learner = DDPG()
        actor, critic = deepcopy(learner.actor), deepcopy(learner.critic)
        batch = (torch.randint(0, 256, (8, 4, 50, 50), dtype=torch.uint8), torch.rand(8, 2),
                 torch.rand(8, 1), torch.rand(8, 1), torch.randint(0, 256, (8, 4, 50, 50), dtype=torch.uint8),
                 torch.rand(8, 2), torch.zeros(8, 1))
        expected = -critic(batch[0], batch[1], actor(batch[0], batch[1])).mean()
        expected.backward()
        result = learner.update(batch)
        for a, b in zip(actor.parameters(), learner.actor.parameters()):
            torch.testing.assert_close(a.grad, b.grad, atol=2e-7, rtol=2e-5)
        self.assertTrue(np.isfinite(list(result.values())).all())
        # TF1 scalar Adam, including epsilon outside the bias correction.
        p = torch.tensor([1.], dtype=torch.float64, requires_grad=True)
        opt = torch.optim.Adam([p], lr=1e-4)
        ref, m, v = 1., 0., 0.
        for t, g in enumerate([1e-6, -2e-6, 5e-7], 1):
            opt.param_groups[0]["eps"] = 1e-8 / np.sqrt(1 - .999 ** t)
            p.grad = torch.tensor([g], dtype=torch.float64)
            opt.step()
            m, v = .9 * m + .1 * g, .999 * v + .001 * g * g
            ref -= 1e-4 * np.sqrt(1 - .999 ** t) / (1 - .9 ** t) * m / (np.sqrt(v) + 1e-8)
            self.assertAlmostEqual(p.item(), ref, places=14)

    def test_lossless_replay_migration_preserves_sampling_and_updates(self):
        with tempfile.TemporaryDirectory() as path:
            replay = Replay(path, 3)
            rng = np.random.default_rng(730)
            for _ in range(2):
                replay.add(rng.integers(0, 256, (26, 50, 50), dtype=np.uint8),
                           rng.random((26, 2)), rng.random(25), rng.random(25))
            replay.flush()
            original_batch = replay.sample(np.random.default_rng(124), 64)
            migrate(Path(path), 2)
            compressed = Replay(path, 3, completed=2)
            migrated_batch = compressed.sample(np.random.default_rng(124), 64)
            for before, after in zip(original_batch, migrated_batch):
                torch.testing.assert_close(before, after, rtol=0, atol=0)
            torch.manual_seed(723)
            before, after = DDPG(), DDPG()
            after.load_state_dict(deepcopy(before.state_dict()))
            self.assertEqual(before.update(original_batch), after.update(migrated_batch))
            for a, b in zip(before.actor.parameters(), after.actor.parameters()):
                torch.testing.assert_close(a, b, rtol=0, atol=0)
            # A resumed checkpoint can overwrite its uncommitted tail.
            compressed.arrays['frames'][1] = np.zeros((26, 50, 50), np.uint8)
            compressed.flush()
            compressed.arrays['frames'].close()
            reopened = CompressedFrames(Path(path) / 'frames.sqlite', (3, 26, 50, 50))
            self.assertFalse(reopened.episodes([1]).any())
            reopened.close()

    def test_episode_update_before_new_episode_enters_replay(self):
        env = MOT(DATA, self.generator, 42)
        calls = []
        result = episode(env, lambda f, m, s: .5, on_step=lambda s: calls.append((s, env.t)))
        self.assertEqual(calls[0], (0, 1))
        self.assertEqual(calls[-1], (24, 25))
        self.assertEqual(len(result[0]), 26)
        self.assertEqual(sum(np.asarray(result[3]) != 0), 1)


if __name__ == "__main__":
    unittest.main()
