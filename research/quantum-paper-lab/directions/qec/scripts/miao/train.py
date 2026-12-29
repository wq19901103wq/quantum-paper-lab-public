"""Sparse PyTorch version of train_toric_L8.py with the journal Table 3 budgets."""

import argparse
import hashlib
import math
from pathlib import Path
import time
import numpy as np
import torch
from torch.nn.functional import softplus
from matrices import CODES, matrices


class Network:
    def __init__(self, root, code, rounds):
        extra = rounds != 25
        h, g = matrices(root, code, extra, training=True)
        m, n = h.shape
        self.n, self.rounds = n, rounds
        self.h = torch.tensor(h.reshape(2, m // 2, n), dtype=torch.float32)
        self.g = torch.tensor(g, dtype=torch.float32)
        self.ep = CODES[code][4] if extra else 0.1
        self.llr = math.log(3 * (1 - self.ep) / self.ep)
        r, c = np.nonzero(h)
        self.index = torch.tensor(c + (r >= m // 2) * n)
        self.row = torch.tensor(r)
        self.vn = torch.ones((rounds + 1, len(r), 1), requires_grad=True)
        self.cn = torch.ones((rounds, len(r), 1))
        if extra:
            self.cn[:, h.sum(1)[r] == 6] = CODES[code][5]
        self.cn.requires_grad_()
        self.channel = torch.ones((rounds + 1, n, 1), requires_grad=True)
        self.weights = [self.vn, self.cn, self.channel]

    def forward(self, errors):
        # errors is [z,x] so the syndrome is [Hx z, Hz x].
        signs = (1 - 2 * (self.h @ errors % 2)).flatten(0, 1).index_select(0, self.row)
        batch = errors.shape[-1]
        vn, cn, channels = [w.unbind() for w in self.weights]
        msg = torch.zeros_like(signs)
        losses = []
        for t in range(self.rounds + 1):
            sums = msg.new_zeros((2 * self.n, batch)).index_add_(0, self.index, msg)
            u, v = sums.chunk(2)
            llr = self.llr * channels[t]
            # Eqs. 5, 7-10 for CSS checks. Marginalize over the other Pauli bit.
            a = u + softplus(llr + v) - softplus(v)
            b = v + softplus(llr + u) - softplus(u)
            marginal = torch.stack((a, b))
            if t:
                residual = errors + (1 - 2 * errors) * torch.sigmoid(-marginal)
                losses.append(
                    torch.sin((math.pi / 2) * (self.g @ residual)).abs().sum((0, 1))
                )
            if t == self.rounds:
                break
            out = marginal.flatten(0, 1).index_select(0, self.index) - msg
            x = (out.clamp(-30, 30) * vn[t]).double()
            # Eq. 6 in the phi domain, sparse edges only.
            phi = -torch.log(torch.tanh(x.abs().clamp_min(1e-20) * 0.5))
            total = phi.new_zeros((len(self.h) * len(self.h[0]), batch)).index_add_(
                0, self.row, phi
            )
            rest = total.index_select(0, self.row) - phi
            parity = torch.zeros_like(total, dtype=torch.float32).index_add_(
                0, self.row, (x < 0).float()
            )
            sign = (1 - 2 * (parity % 2)).index_select(0, self.row) * torch.where(
                x < 0, -1.0, 1.0
            )
            magnitude = -torch.log(torch.tanh(rest.clamp_min(1e-20) * 0.5))
            msg = magnitude.float() * sign * signs * cn[t]
        return torch.stack(losses)


def run(root, folder, code, rounds, offset=0):
    torch.set_num_threads(1)
    net = Network(root, code, rounds)
    seed = 290000 + int(code[1:]) * 100 + rounds + offset
    rng = np.random.default_rng(seed)
    count, start = (2000, 2) if rounds == 25 else (200, 6)
    eps = np.repeat(np.arange(start, start + 6) / 100, 20)
    opt = torch.optim.SGD(net.weights, lr=1.0)
    name = f"{code}-{rounds}"
    begin = time.monotonic()
    with (folder / f"{name}.csv").open("w") as log:
        print("batch,lr,loss,mean_min_iter", file=log)
        for i in range(count):
            rand = rng.random((net.n, 120))
            z = (rand >= eps / 3) & (rand < eps)
            x = rand < 2 * eps / 3
            errors = torch.tensor(np.stack([z, x]), dtype=torch.float32)
            opt.zero_grad(set_to_none=True)
            values, idx = net.forward(errors).min(0)
            loss = values.mean()
            loss.backward()
            torch.nn.utils.clip_grad_value_(net.weights, 0.001)
            # As in LinearLR, step after each update. The next rate after the final batch is .1.
            lr = 1 - 0.9 * i / count
            opt.param_groups[0]["lr"] = lr
            opt.step()
            assert torch.isfinite(loss)
            print(
                i + 1,
                lr,
                loss.item(),
                idx.float().mean().item() + 1,
                sep=",",
                file=log,
                flush=True,
            )
            if i in (0, 4, 19) or (i + 1) % 100 == 0:
                print(
                    name,
                    i + 1,
                    round(loss.item(), 5),
                    round(time.monotonic() - begin, 2),
                    flush=True,
                )
    weights = np.concatenate([w.detach().numpy().ravel() for w in net.weights])
    assert np.isfinite(weights).all()
    tmp = folder / f"{name}.tmp"
    weights.tofile(tmp)
    tmp.replace(folder / f"{name}.bin")
    print(name, seed, hashlib.sha256(weights).hexdigest(), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root")
    p.add_argument("folder", type=Path)
    p.add_argument("code", choices=["d4", "d6", "d8", "d10"])
    p.add_argument("rounds", type=int, choices=[18, 25, 64])
    p.add_argument("--offset", type=int, default=0)
    run(**vars(p.parse_args()))
