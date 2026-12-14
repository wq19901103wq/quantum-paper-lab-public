"""PyTorch compatibility port of MPI-IS/RL-coach-for-MOT.

Source f2ba16c5e97fbd3dad724815a82908116dfba8bf (Apache-2.0).
The environment, training code and model data match the 1.0 tag at 087b10d.
The original LUT and Keras image weights are loaded, never refitted. See
COLD_ATOM_COMPARISON.md for release/paper differences and numerical scope.
"""
from copy import deepcopy
from pathlib import Path
import math
import random

import h5py
import numpy as np
from scipy.interpolate import interp1d
import torch
from torch import nn
from mot_replay_storage import CompressedFrames


GAMMA_MHZ = 6.063  # natural linewidth divided by 2*pi, in MHz


class ImageGenerator(nn.Module):
    """Keras NHWC generator, with HWIO kernels converted to PyTorch OIHW."""

    def __init__(self, filename):
        super().__init__()
        self.dense = nn.Linear(2, 1024)
        channels = [64, 32, 32, 64, 64, 64, 1]
        self.convs = nn.ModuleList([
            nn.Conv2d(channels[i], channels[i + 1], 3,
                      padding=1 if i in (0, 1, 4) else 0)
            for i in range(6)])
        with h5py.File(filename, "r") as f, torch.no_grad():
            for i, layer in enumerate([self.dense, *self.convs]):
                name = "dense" if i == 0 else "conv2d" + (f"_{i-1}" if i > 1 else "")
                group = f[f"model_weights/{name}/{name}"]
                w = np.asarray(group["kernel:0"])
                w = w.T if i == 0 else w.transpose(3, 2, 0, 1)
                layer.weight.copy_(torch.from_numpy(w.copy()))
                layer.bias.copy_(torch.from_numpy(np.asarray(group["bias:0"])))
        self.requires_grad_(False)
        self.eval()

    def forward(self, x):
        x = self.dense(x).relu().reshape(-1, 4, 4, 64).permute(0, 3, 1, 2)
        for i, conv in enumerate(self.convs):
            x = conv(x)
            x = x.sigmoid() if i == 5 else x.relu()
            if i < 4:
                x = nn.functional.interpolate(x, scale_factor=2, mode="nearest")
        return x[:, 0]


class MOT:
    """Author's LUT model; offsets are hidden from the policy observation."""

    def __init__(self, data_dir, generator, seed=0):
        self.generator = generator
        self.rng = random.Random(seed)
        data = Path(data_dir)
        read = lambda name: np.load(data / (name + ".npy")).squeeze()
        self.L_exp = read("LUT_L") / read("N_max")
        self.det_L = -read("det_L")
        self.L_intrp = interp1d(self.det_L, self.L_exp, "cubic", bounds_error=False, fill_value=0)
        temp = read("LUT_T")
        self.T_exp = .1 * temp / temp[-1]
        self.det_T = -read("det_T")
        self.logT_intrp = interp1d(self.det_T, np.log10(self.T_exp))

    def reset(self, evalshot_idx=1):
        self.Natoms, self.Temp, self.t, self.det = 0., 1., 0, -20.
        # Preserve the author's two otherwise unused RNG draws.
        self.N0, self.T0 = self.rng.uniform(1, 20), self.rng.uniform(.1, 1.1)
        self.det_off = self.rng.uniform(-5, 10)
        self.evalshot_idx = evalshot_idx
        self.reward, self.done = 0., False
        self.history = []
        return self.observe()

    def temperature(self, det):
        if det >= max(self.det_T):
            return float(self.T_exp[0])
        if det <= min(self.det_T):
            return float(self.T_exp[-1])
        return float(10 ** self.logT_intrp(det))

    def observe(self):
        with torch.inference_mode():
            image = self.generator(torch.tensor([[self.Natoms / 25, -(self.det + self.det_off) / 50]],
                                                dtype=torch.float32))[0].numpy() * 255
        if self.Natoms < .02:
            image = image * 0
        image = image.clip(min=0)
        # Original ObservationToUInt8Filter, including its operation order.
        image = ((image / 255) * 255).astype(np.uint8)
        return image, np.array([self.t / 25, -self.det / 50], dtype=np.float32)

    def step(self, raw_action):
        if self.done:
            raise RuntimeError("reset is required after a terminal state")
        self.t += 1
        if self.evalshot_idx > 5 and self.t == 15:
            self.det_off += self.rng.choice((-1, 1)) * 5
        self.det = -float(np.clip(raw_action, 0, 1)) * 50
        actual = self.det + self.det_off
        if actual < -2.5:
            self.Natoms += max(0., float(self.L_intrp(actual)) * self.rng.gauss(1, .2))
            self.Temp = self.temperature(actual)
        else:
            self.Natoms, self.Temp = 0., 5.
        self.done = self.t == 25
        self.reward = self.Natoms / self.Temp / 25 if self.done and self.Natoms >= .1 else 0.
        self.history.append([self.t, raw_action, self.det, self.det_off, actual, self.Natoms, self.Temp, self.reward])
        return self.observe(), self.reward, self.done


class Network(nn.Module):
    """Independent image/measurement embedders, in Coach alphabetical order."""

    def __init__(self, critic=False):
        super().__init__()
        self.critic = critic
        self.image = nn.Sequential(nn.Conv2d(4, 32, 8, 4), nn.ReLU(),
                                   nn.Conv2d(32, 64, 4, 2), nn.ReLU(),
                                   nn.Conv2d(64, 64, 3), nn.ReLU())
        self.measurements = nn.Sequential(nn.Linear(2, 256), nn.ReLU())
        if critic:
            self.action = nn.Sequential(nn.Linear(1, 128), nn.ReLU())
        self.middleware = nn.Sequential(nn.Linear(512 + (128 if critic else 0), 200), nn.ReLU(),
                                        nn.Linear(200, 200), nn.ReLU())
        self.head = nn.Linear(200, 1)
        for module in self.modules():
            if isinstance(module, (nn.Conv2d, nn.Linear)):
                nn.init.xavier_uniform_(module.weight)
                nn.init.zeros_(module.bias)
        if critic:
            # Coach normalized_columns_initializer(1), TF kernel shape [200,1].
            with torch.no_grad():
                self.head.weight.normal_()
                self.head.weight.div_(self.head.weight.norm(dim=1, keepdim=True))

    def forward(self, images, measurements, action=None):
        z = self.image(images.float() / 255)
        z = z.permute(0, 2, 3, 1).reshape(z.shape[0], -1)  # TF NHWC flatten
        embeddings = [self.measurements(measurements), z]
        if self.critic:
            embeddings.insert(0, self.action(action))
        output = self.head(self.middleware(torch.cat(embeddings, dim=1)))
        return output if self.critic else output.tanh()


class DDPG:
    """Coach update ordering, mean-Q actor gradient, and TF1 Adam epsilon."""

    def __init__(self):
        self.actor, self.critic = Network(), Network(critic=True)
        self.target_actor, self.target_critic = deepcopy(self.actor), deepcopy(self.critic)
        self.target_actor.requires_grad_(False)
        self.target_critic.requires_grad_(False)
        self.actor_opt = torch.optim.Adam(self.actor.parameters(), lr=1e-4, eps=1e-8)
        self.critic_opt = torch.optim.Adam(self.critic.parameters(), lr=1e-3, eps=1e-8)
        self.updates = 0

    def update(self, batch):
        images, measurements, actions, rewards, next_images, next_measurements, dones = batch
        with torch.no_grad():
            next_actions = self.target_actor(next_images, next_measurements)
            targets = rewards + .99 * (1 - dones) * self.target_critic(next_images, next_measurements, next_actions)
        actor_actions = self.actor(images, measurements)
        old_q = self.critic(images, measurements, actor_actions)
        action_gradient = torch.autograd.grad(old_q.mean(), actor_actions)[0].detach()
        predicted = self.critic(images, measurements, actions)
        loss = nn.functional.mse_loss(predicted, targets)
        self.updates += 1
        # Equivalent to TF1 epsilon added before second-moment bias correction.
        for optimizer in (self.actor_opt, self.critic_opt):
            optimizer.param_groups[0]["eps"] = 1e-8 / math.sqrt(1 - .999 ** self.updates)
        self.critic_opt.zero_grad(set_to_none=True)
        loss.backward()
        self.critic_opt.step()
        self.actor_opt.zero_grad(set_to_none=True)
        actor_actions.backward(-action_gradient)
        self.actor_opt.step()
        with torch.no_grad():
            for target, online in ((self.target_actor, self.actor), (self.target_critic, self.critic)):
                for dst, src in zip(target.parameters(), online.parameters()):
                    dst.lerp_(src, .001)
        return {"critic_mse": float(loss.detach()), "target_mean": float(targets.mean()),
                "old_q_mean": float(old_q.detach().mean()), "actor_action_mean": float(actor_actions.detach().mean()),
                "action_gradient_abs_mean": float(action_gradient.abs().mean())}

    def state_dict(self):
        return {name: getattr(self, name).state_dict() for name in
                ("actor", "critic", "target_actor", "target_critic", "actor_opt", "critic_opt")} | {"updates": self.updates}

    def load_state_dict(self, state):
        for name in ("actor", "critic", "target_actor", "target_critic", "actor_opt", "critic_opt"):
            getattr(self, name).load_state_dict(state[name])
        self.updates = state["updates"]


class Replay:
    """Append-only episodes, sampling the last 1M completed transitions.

    Single uint8 frames cost 65 kB/episode. Four-frame observations are rebuilt
    without crossing reset boundaries. Files preserve old frames so a checkpoint
    can safely overwrite a partially written tail after interruption.
    """

    def __init__(self, path, max_episodes, completed=0):
        path = Path(path)
        path.mkdir(parents=True, exist_ok=True)
        self.completed = completed
        self.arrays = {}
        for name, shape, dtype in (
            ("frames", (max_episodes, 26, 50, 50), np.uint8),
            ("measurements", (max_episodes, 26, 2), np.float32),
            ("actions", (max_episodes, 25, 1), np.float32),
            ("rewards", (max_episodes, 25, 1), np.float32)):
            if name == "frames" and (path / "frames.sqlite").exists():
                self.arrays[name] = CompressedFrames(path / "frames.sqlite", shape)
                continue
            file = path / (name + ".npy")
            mode = "r+" if file.exists() else "w+"
            self.arrays[name] = np.lib.format.open_memmap(file, mode=mode, dtype=dtype, shape=shape)
            if self.arrays[name].shape != shape:
                raise ValueError(f"replay shape changed for {name}")

    def add(self, frames, measurements, actions, rewards):
        for name, data in zip(self.arrays, (frames, measurements, actions, rewards)):
            self.arrays[name][self.completed] = np.asarray(data).reshape(self.arrays[name].shape[1:])
        self.completed += 1

    def sample(self, rng, size=64):
        first = max(0, self.completed - 40000)
        indices = rng.integers(first * 25, self.completed * 25, size=size)
        episodes, steps = np.divmod(indices, 25)
        frames = self.arrays["frames"]
        if isinstance(frames, CompressedFrames):
            selected = frames.episodes(episodes)
            stack = lambda t: selected[np.arange(size)[:, None], np.maximum(t[:, None] + np.arange(-3, 1), 0)]
        else:
            stack = lambda t: frames[episodes[:, None], np.maximum(t[:, None] + np.arange(-3, 1), 0)]
        result = (stack(steps), self.arrays["measurements"][episodes, steps],
                  self.arrays["actions"][episodes, steps], self.arrays["rewards"][episodes, steps],
                  stack(steps + 1), self.arrays["measurements"][episodes, steps + 1],
                  (steps == 24).astype(np.float32)[:, None])
        return tuple(torch.from_numpy(np.array(x)) for x in result)

    def flush(self):
        for array in self.arrays.values():
            array.flush()
