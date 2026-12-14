"""Sivak et al., Fig. 5a and S8. A Stim reconstruction with one update per batch."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import hashlib
import json
from pathlib import Path
import re
import sys
import time

import numpy as np
import stim

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / '.upstream/sivak-0610fa0'
MODULES = {
    'circuit': '569f156a9f711cf60385ca8a300c19e032028c0b87c4eb8a6b081b9b8882f85f',
    'add_noise': 'e5a346903ae1a3501b85568ca10571250ba74878f3147062d2e3bd929d892d32',
    'error_model': 'e13e899e1f3df0e16ac90658f6042282c8e0a1dfad949ba5be365568326e7556',
}
PERIODS, ERS = (1000, 300, 150, 75), (.1, .01, .001)
REPEATS = [(1000, er) for er in ERS] + [(150, .01)]
EPOCHS, BATCH, SHOTS, ROUNDS = 1000, 50, 3600, 10
CYCLES = SHOTS * ROUNDS
N = 41


def dependencies():
    for m, sha in MODULES.items():
        src = SOURCE / 'qec_sparse_exploration' / (m + '.py')
        if hashlib.sha256(src.read_bytes()).hexdigest() != sha:
            raise ValueError(f'Version mismatch in {src}')
    if str(SOURCE) not in sys.path:
        sys.path.insert(0, str(SOURCE))
    from qec_sparse_exploration import circuit, add_noise, error_model
    return circuit, add_noise, error_model


def odd_probabilities(circuit):
    """Each DEM mechanism toggles its detectors. Combine independent flips by parity."""
    prod = np.ones(circuit.num_detectors)
    for inst in circuit.detector_error_model().flattened():
        if inst.type == 'error':
            for target in inst.targets_copy():
                if target.is_relative_detector_id():
                    prod[target.val] *= 1 - 2 * inst.args_copy()[0]
    return (1 - prod) / 2


class Memory:
    def __init__(self, period):
        circuit, noise, model = dependencies()
        ideal = circuit.surface_code_XZZX(3, ROUNDS, 'X')
        self.model = model.DriftingError(distance=3, frequency=1 / period, seed=10)
        self.build = lambda rates: noise.add_learnable_noise(3, ideal, rates)
        # Unique rate tags turn the upstream Stim circuit into a template for 50k candidates.
        tags = np.arange(100, 100+N) / 1000
        text = str(self.build(tags)).replace('{', '{{').replace('}', '}}')
        self.template = re.sub(r'(?<=DEPOLARIZE[12]\()0\.\d+(?=\))',
                               lambda m: '{%d}' % (round(float(m[0])*1000)-100), text)
        xy = [p[:2] for p in circuit.surface_coordinates(3).measure]
        self.groups = np.eye(8, dtype=int)[[xy.index(tuple(p[:2])) for p in
                                            ideal.get_detector_coordinates().values()]]
        # One channel at a time. Every depolarizing occurrence flips a particular
        # detector with probability 2p/3 or 8p/15, or is invisible to it.
        self.scale = np.r_[np.full(17, 4/3), np.full(24, 16/15)]
        p = .02
        response = np.array([odd_probabilities(self.build(row)) for row in np.eye(N)*p])
        powers = np.log1p(-2 * response) / np.log1p(-self.scale[:, None]*p)
        if not np.allclose(powers, powers.round(), atol=1e-9):
            raise ValueError("Depolarizing model does not factorize")
        self.powers = powers.round()
        self.mask = (self.powers @ self.groups > 0).T
        if not self.mask.any(axis=0).all():
            raise ValueError("Unobserved control")
        if not np.allclose(self.expected(tags), odd_probabilities(self.build(tags)), atol=1e-12):
            raise ValueError("DEM mismatch")

    def expected(self, rates):
        return -.5 * np.expm1(np.log1p(-rates * self.scale) @ self.powers)

    def noisy(self, rates):
        return stim.Circuit(self.template.format(*rates.tolist()))

    def counts(self, rates, seed):
        sampler = self.noisy(rates).compile_detector_sampler(seed=seed)
        return sampler.sample(SHOTS).sum(axis=0, dtype=np.int64) @ self.groups


class Policy:
    """Analytic gradients at the sampling policy, SI VIII Eqs. 17–22."""
    def __init__(self, sigma_lr=.01, mu_lr=.03, *, gates=N, controls=1, groups=8):
        n = gates*controls
        self.controls = controls
        self.params = np.r_[np.zeros(n), np.full(n, .45), np.full(groups, -.1)]
        self.mu, self.std, self.base = np.split(self.params, [n, 2*n])
        self.lr = np.repeat([mu_lr, sigma_lr, .003], [n, n, groups])
        self.m = np.zeros_like(self.params)
        self.v = np.zeros_like(self.params)
        self.step = 0

    def gradient(self, z, rewards, mask, beta):
        adv = rewards - self.base
        local = adv @ mask
        if self.controls > 1:
            local = np.repeat(local, self.controls, axis=1)
        return np.r_[(local*z).mean(0) / self.std,
                     ((local*(z*z-1)).mean(0) + beta) / self.std,
                     2*adv.mean(0)]

    def update(self, *args):
        g = np.clip(self.gradient(*args), -.1, .1)
        self.step += 1
        self.m = .9*self.m + .1*g
        self.v = .999*self.v + .001*g*g
        self.params += self.lr * (self.m/(1-.9**self.step)) / (np.sqrt(self.v/(1-.999**self.step))+1e-8)
        np.maximum(self.std, .001, out=self.std)


def train(period, er, output, seed=17, *, sigma_lr=.01, beta_scale=1, mu_lr=.03):
    start = time.perf_counter()
    env, agent = Memory(period), Policy(sigma_lr, mu_lr)
    model = env.model
    rng = np.random.default_rng(seed)
    t = np.arange(EPOCHS)
    optimal = model.irreducible_error
    sens = model.omega[:, 0]
    optimum = np.sin(2*np.pi*t/period)
    controls = optimal + sens*optimum[:, None]**2
    fixed = env.expected(controls).sum(1) * SHOTS*BATCH
    oracle = env.expected(optimal).sum() * SHOTS*BATCH
    path = output / f'T{period}_ER{er}.csv'
    with path.open('w', newline='') as fp:
        w = csv.writer(fp, lineterminator='\n')
        w.writerow(['epoch','fixed','optimal','stochastic','mean','entropy','mean_rmse'])
        for i, opt in enumerate(optimum):
            z = rng.normal(size=(BATCH, N))
            act = agent.mu + agent.std*z
            rates = optimal + sens*(act - opt)**2
            raw = np.array([env.counts(row, 100000*seed+i*BATCH+j) for j,row in enumerate(rates)])
            mean = env.expected(optimal + sens*(agent.mu-opt)**2).sum() * SHOTS*BATCH
            entropy = np.log(agent.std).mean() + .5*np.log(2*np.pi*np.e)
            w.writerow([i, fixed[i], oracle, raw.sum(), mean, entropy,
                        np.sqrt(np.mean((agent.mu-opt)**2))])
            agent.update(z, -raw/(SHOTS*env.groups.sum(0)), env.mask, er/10*beta_scale)
            if i % 100 == 99:
                fp.flush()
    print(path.name, round(time.perf_counter()-start, 2), 's', flush=True)
    return path


DIAGNOSTICS = {'primary': {}, 'faster': dict(sigma_lr=.03), 'half': dict(beta_scale=.5),
               'both': dict(sigma_lr=.03, beta_scale=.5), 'slower_mean': dict(mu_lr=.01)}


def diagnose(output, workers=4, settings=DIAGNOSTICS):
    """Run additional settings, reusing the primary results at analysis time."""
    jobs = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for name in settings:
            if name == 'primary':
                continue
            folder = output / name
            folder.mkdir(parents=True, exist_ok=False)
            jobs.extend(pool.submit(train, 1000, er, folder, **DIAGNOSTICS[name])
                        for er in ERS)
        return [job.result() for job in jobs]


def repeat_sampling(output, workers=4):
    """Repeat only the S8a comparison and the near-zero T=150 middle setting."""
    with ProcessPoolExecutor(max_workers=workers) as pool:
        jobs = []
        for seed in (18, 19):
            directory = output / f'seed{seed}'
            directory.mkdir(parents=True, exist_ok=False)
            jobs.extend(pool.submit(train, t, er, directory, seed) for t, er in REPEATS)
        return [job.result() for job in jobs]


def run_grid(output, workers=4):
    output.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        jobs = [pool.submit(train, period, er, output) for period in PERIODS for er in ERS]
        return [job.result() for job in jobs]


POLICIES = ('fixed', 'optimal', 'stochastic', 'mean')
REFERENCE = ROOT / 'results/rl-qec-stim-20261213/s8_reference.csv'


def improvement(events, key='stochastic'):
    sums = {k: float(np.sum(events[k])) for k in ('fixed', 'optimal', key)}
    gap = sums['fixed'] - sums['optimal']
    if gap <= 0:
        raise ValueError('No improvement possible over the fixed policy')
    return (sums['fixed'] - sums[key]) / gap


def paper_curves():
    with REFERENCE.open() as f:
        rows = list(csv.DictReader(f))
    return {er: {key: np.array([float(row['million']) for row in rows
                                if float(row['er']) == er and row['policy'] == key])
                 for key in POLICIES} for er in ERS}


def trajectory(file):
    a = np.genfromtxt(file, delimiter=',', names=True)
    if not np.array_equal(a['epoch'], np.arange(EPOCHS)) or not np.isfinite(a.tolist()).all():
        raise ValueError(f'Incomplete trajectory {file}')
    return a


def summarize_repeats(directory, primary=REFERENCE.parent):
    """Compare seeds using the original reference and unchanged full-run estimators."""
    refs = paper_curves()
    rows = []
    for period, er in REPEATS:
        for seed in (17, 18, 19):
            folder = primary if seed == 17 else directory / f'seed{seed}'
            a = trajectory(folder / f'T{period}_ER{er}.csv')
            r, mean = improvement(a), improvement(a, 'mean')
            row = dict(period=period, er=er, seed=seed, r=r, r_mean=mean, cost=mean-r,
                       r_mean_first=improvement(a[:500], 'mean'), r_mean_last=improvement(a[500:], 'mean'),
                       reduction_vs_fixed=1-a['stochastic'].sum()/a['fixed'].sum())
            if period == 1000:
                curve = a['stochastic'].reshape(20,50).mean(1)/1e6
                row.update(delta_r=r-improvement(refs[er]),
                           mae_million=np.abs(curve-refs[er]['stochastic']).mean())
            rows.append(row)
    with (directory / 'summary.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def within_tolerance(r, target, mae):
    return r*target > 0 and abs(r-target) <= .10 and mae <= .05


def collect(directory):
    refs = paper_curves()
    with REFERENCE.with_name('s8b_entropy.csv').open() as f:
        entropy = {float(x['er']):float(x['mean_entropy']) for x in csv.DictReader(f)}
    cells, curves = [], {}
    for period in PERIODS:
        for er in ERS:
            file = directory/f'T{period}_ER{er}.csv'
            a = trajectory(file)
            r = improvement(a)
            row = dict(period=period, er=er, beta=er/10, file=file.name,
                       total_events={key: float(a[key].sum()) for key in POLICIES},
                       r=r, r_mean=improvement(a, 'mean'), entropy_final_100=float(a['entropy'][-100:].mean()))
            if period == 1000:
                ref = refs[er]
                curves[er] = {k:a[k].reshape(20,50).mean(1)/1e6 for k in POLICIES}
                err = {k:float(np.abs(curves[er][k]-ref[k]).mean()) for k in POLICIES}
                target = improvement(ref)
                row.update(paper_entropy_final_100=entropy[er], paper_r=target, paper_mean_r=improvement(ref, 'mean'),
                           delta_r=r-target, mae_million=err,
                           within_tolerance=within_tolerance(r, target, err['stochastic']))
            cells.append(row)
    middle_best = cells[1]['r'] > max(cells[0]['r'], cells[2]['r'])
    best = {t:max(x['r'] for x in cells if x['period'] == t) for t in PERIODS}
    brackets = [[lo,hi] for hi,lo in zip(PERIODS,PERIODS[1:]) if best[lo] <= 0 < best[hi]]
    env = Memory(1000)
    geometric = dependencies()[1].gen_sparsity_matrix(3).astype(bool)
    return dict(paper='10.1038/s41586-026-10759-2', scope='Stim reconstruction, S8a and Fig. 5a slices',
                epochs=EPOCHS, candidates=BATCH, shots=SHOTS, rounds=ROUNDS,
                cycles_per_cell=EPOCHS*BATCH*CYCLES, model_seed=10, policy_seed=17,
                stim_version=stim.__version__, numpy_version=np.__version__,
                mask=dict(dem=int(env.mask.sum()), geometric=int(geometric.sum()),
                          omitted=int((env.mask & ~geometric).sum()), extra=int((geometric & ~env.mask).sum())),
                cells=cells, s8_middle_best=middle_best,
                s8_pass=middle_best and all(x['within_tolerance'] for x in cells[:3]),
                max_r=best, crossing_periods=brackets,
                fig5a_grid_consistent=best[75] <= 0 < best[300] and any(l<=150<=h for l,h in brackets),
                direct_beta_001_control=cells[0]['file']), refs, curves


def plot(data, refs, curves, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    fig, axes = plt.subplots(3, 3, figsize=(12,8.7), height_ratios=[1,1,.85])
    x = np.arange(25,1000,50)
    for j, er in enumerate(ERS):
        for i, key in enumerate(('stochastic', 'mean')):
            ax = axes[i,j]
            for k,color in [('fixed','#ba8778'),('optimal','#979da2'),(key,'#075985' if i==0 else '#77469a')]:
                ax.plot(x,refs[er][k],color=color,lw=1.4,ls='--',alpha=.85)
                ax.plot(x,curves[er][k],color=color,lw=2 if k==key else 1)
            if i==0:
                ax.set_title(f'E.R. = {er}',fontweight='bold',pad=8)
            if j==0:
                ax.set_ylabel(('Sampled' if i==0 else 'Policy mean')+'\nMillion events / epoch')
            if i==1:
                ax.set_xlabel('Epoch')
        ax = axes[2,j]
        pts = [c for c in data['cells'] if c['er']==er][::-1]
        for field,color in [('r_mean','#77469a'),('r','#075985')]:
            ax.plot([p['period'] for p in pts],[p[field] for p in pts],color=color,lw=1.8,marker='o',ms=5)
        ax.axhline(0, color='black', lw=.85)
        ax.set_xscale('log')
        ax.set_xticks(PERIODS,PERIODS)
        ax.minorticks_off()
        ax.set_xlabel('Drift period (epochs)')
        if j==0:
            ax.set_ylabel('Cumulative gain r')
    for row in axes:
        low,high = zip(*(a.get_ylim() for a in row))
        for a in row:
            a.set_ylim(min(low), max(high))
            a.grid(axis='y', alpha=.18)
            a.spines[['top','right']].set_visible(False)
    fig.suptitle('Does tracking pay for exploration?    |    Distance-3 surface code',fontsize=16,y=.985)
    fig.legend(handles=[Line2D([],[],color=c,ls=s,lw=2,label=l) for c,s,l in
                        [('#075985','-','Sampled'),('#77469a','-','Policy mean'),
                         ('#ba8778','-','Fixed'),('#979da2','-','Optimal'),
                         ('#333333','--','S8a digitized'),('#333333','-','Reconstruction')]],
               ncol=6,loc='upper center',bbox_to_anchor=(.5,.95),frameon=False)
    fig.text(.5,.018,'Top rows: 50-epoch bins at period 1000.   Bottom: full 1000-epoch runs, one seed.   r > 0 beats fixed calibration.',
             ha='center',fontsize=10)
    fig.tight_layout(rect=(0,.04,1,.918),h_pad=1.3,w_pad=2)
    fig.savefig(path,dpi=135)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path, help='Destination metrics.json')
    parser.add_argument('--collect', action='store_true', help='Summarize existing trajectories only')
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    if not args.collect:
        if any(args.output.parent.glob('T*_ER*.csv')):
            parser.error('Use a new directory for training or --collect for existing runs')
        run_grid(args.output.parent, args.workers)
    results, paper, local = collect(args.output.parent)
    plot(results, paper, local, args.output.with_name('steering.png'))
    args.output.write_text(json.dumps(results,indent=2,allow_nan=False)+'\n')
