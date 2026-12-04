"""按arXiv:2505.02054v1重建两能级神经脉冲；原损失与矩形基线单列。

不依赖作者未公开的权重。采用可微分段指数传播，保存全部设置、最后权重、
逐点结果和网格收敛结果。训练配置的本地选择见ROBUST_GATE_COMPARISON.md。
"""
import argparse
import hashlib
import json
import math
import platform
import resource
import sys
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn


class Pulse(nn.Module):
    """连续幅相网络，三个隐藏层，θ固定为π/2而非去掉该输入。"""
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(2, 20), nn.Tanh(), nn.Linear(20, 20),
                                 nn.Tanh(), nn.Linear(20, 20), nn.Tanh(), nn.Linear(20, 2))

    def forward(self, t):
        output = self.net(torch.stack((torch.full_like(t, math.pi / 2), t), -1))
        return 3 * output[:, 0].tanh(), output[:, 1]


def product(later, earlier):
    """实四元数表示U_later @ U_earlier，保留物理时间顺序。"""
    b0, bv = later[..., :1], later[..., 1:]
    a0, av = earlier[..., :1], earlier[..., 1:]
    return torch.cat((b0*a0 - (bv*av).sum(-1, keepdim=True),
                      b0*av + a0*bv + torch.linalg.cross(bv, av, dim=-1)), -1)


def propagate(model, delta, steps=128):
    """中点分段驱动，精确指数后用平衡树按序相乘；None表示矩形π/2。"""
    dt = 2 * math.pi / steps
    t = (torch.arange(steps, dtype=delta.dtype, device=delta.device)+.5)*dt - math.pi
    amp, phase = model(t) if model is not None else (torch.full_like(t, .25), torch.zeros_like(t))
    angle = phase[None, :] + delta[:, None]*t[None, :]
    sin = torch.sin(amp*dt/2)[None, :].expand_as(angle)
    q = torch.stack((torch.cos(amp*dt/2)[None, :].expand_as(angle),
                     sin*angle.cos(), sin*angle.sin(), torch.zeros_like(angle)), -1)
    while q.shape[1] > 1:
        paired = product(q[:, 1:q.shape[1]//2*2:2], q[:, 0:q.shape[1]//2*2:2])
        q = torch.cat((paired, q[:, -1:]), 1) if q.shape[1] % 2 else paired
    return q[:, 0]


def quantities(c):
    """原训练损失与Appendix D理想过程/双脉冲指标；不作泄漏后归一化。"""
    transverse = (c[..., 1:3]**2).sum(-1)
    return {'loss': c[..., 3]**2 + (c[..., 0]-2**-.5)**2,
            'process_fidelity_xy': (.5*(abs(c[..., 0])+transverse.sqrt())**2),
            'max_transfer': 4*transverse*(c[..., 0]**2+c[..., 3]**2)}


def save_json(path, data):
    """以临时文件替换结果，便于中断后读取已完成进度。"""
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')
    tmp.replace(path)


def main():
    """训练最后一步权重并在固定失谐网格评估；不按测试集选择脉冲。"""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--iterations', type=int, default=10000)
    ap.add_argument('--batch', type=int, default=128)
    ap.add_argument('--segments', type=int, default=128)
    ap.add_argument('--lr', type=float, default=.001)
    ap.add_argument('--seed', type=int, default=42)
    ap.add_argument('--threads', type=int, default=1)
    a = ap.parse_args()
    a.output.mkdir(parents=True, exist_ok=False)
    config = {**vars(a), 'output': str(a.output), 'torch': torch.__version__,
              'python': platform.python_version(), 'paper': 'arxiv:2505.02054v1',
              'selection': 'last iteration, no test-based selection',
              'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    save_json(a.output/'config.json', config)
    torch.set_num_threads(a.threads)
    torch.set_default_dtype(torch.float64)
    torch.manual_seed(a.seed)
    model = Pulse()
    optimizer = torch.optim.Adam(model.parameters(), lr=a.lr)
    start = time.perf_counter()
    with (a.output/'training.jsonl').open('w') as log:
        for step in range(1, a.iterations+1):
            delta = torch.rand(a.batch)*1.9-.8
            c = propagate(model, delta, a.segments)
            loss = quantities(c)['loss'].mean()
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            optimizer.step()
            if step == 1 or step % 100 == 0 or step == a.iterations:
                row = {'step': step, 'loss': loss.item(), 'seconds': time.perf_counter()-start}
                log.write(json.dumps(row)+'\n'); log.flush()
                print(json.dumps(row), flush=True)
            if step % 1000 == 0 or step == a.iterations:
                torch.save({'model': model.state_dict(), 'optimizer': optimizer.state_dict(),
                            'step': step, 'rng': torch.get_rng_state()}, a.output/'checkpoint.pt')
    train_seconds = time.perf_counter()-start
    delta = torch.linspace(-3, 3, 1201)
    trained = (delta >= -.8) & (delta <= 1.1)
    records = {}
    arrays = {'delta_dimensionless': delta.numpy(), 'delta_mhz_60ns': delta.numpy()/60e-3}
    with torch.no_grad():
        for name, pulse in [('neural', model), ('rectangular', None)]:
            c = propagate(pulse, delta, 1024)
            arrays[name+'_coefficients'] = c.numpy()
            values = quantities(c)
            records[name] = {'train_range': {}, 'all_grid': {}}
            for metric, v in values.items():
                arrays[name+'_'+metric] = v.numpy()
                for label, selected in [('train_range', v[trained]), ('all_grid', v)]:
                    records[name][label][metric] = {'mean': selected.mean().item(),
                        'min': selected.min().item(), 'max': selected.max().item()}
            records[name]['coefficient_max_difference_512_to_1024'] = (propagate(pulse, delta, 512)-c).abs().max().item()
            records[name]['coefficient_max_difference_1024_to_2048'] = (propagate(pulse, delta, 2048)-c).abs().max().item()
        t = torch.linspace(-math.pi, math.pi, 1025)
        amp, phase = model(t)
        arrays.update(time_dimensionless=t.numpy(), amplitude=amp.numpy(), phase=phase.numpy())
    np.savez_compressed(a.output/'curves.npz', **arrays)
    metrics = {'paper_reproduced': False, 'scope': 'qubit simulation; no qutrit refinement or DRAG',
               'records': records, 'train_seconds': train_seconds,
               'wall_seconds': time.perf_counter()-start,
               'peak_rss_bytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if platform.system()=='Darwin' else 1024)}
    save_json(a.output/'metrics.json', metrics)
    save_json(a.output/'run.json', {'status': 'passed', 'paper_reproduced': False,
                                  'command': [sys.executable, *sys.argv],
                                  'scope': metrics['scope'],
                                  'config': config, 'metrics': 'metrics.json'})
    print(json.dumps(metrics), flush=True)


if __name__ == '__main__':
    main()
