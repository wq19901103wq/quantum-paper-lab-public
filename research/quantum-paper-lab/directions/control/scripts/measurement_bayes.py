"""Wu et al., arXiv:2212.02336v2: Bayesian fixed measurement/feedback.

Reuses the existing finite-step BHM propagation and BayesianOptimization 2.0.4.
MATLAB settings and initial-state distribution are unpublished: EI with a noisy
Matern GP and uniform Fock starts are explicit local choices, not author code.
Every candidate uses fresh trajectories; only training energy selects theta.
"""
import argparse
import fcntl
import hashlib
import importlib.metadata
import json
import os
import pickle
import platform
import resource
import sys
import time
from pathlib import Path

for variable in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS',
                 'VECLIB_MAXIMUM_THREADS'):
    os.environ.setdefault(variable, '1')

import numpy as np
from bayes_opt import BayesianOptimization, acquisition
from scipy.linalg import eigh
from sklearn.gaussian_process.kernels import Matern, WhiteKernel

from measurement_fixed_feedback import analytic_reference, bhm_operators, propagate


def atomic_json(path, value):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')
    temporary.replace(path)


def new_search(seed):
    """Use the installed optimizer, with all non-published settings made explicit."""
    search = BayesianOptimization(f=None,
        pbounds={f'x{i}': (-5., 5.) for i in range(6)},
        acquisition_function=acquisition.ExpectedImprovement(xi=0., random_state=seed),
        random_state=seed, verbose=0, allow_duplicate_points=True)
    search.set_gp_params(kernel=Matern(length_scale=np.ones(6), nu=2.5)
                         + WhiteKernel(noise_level=.01, noise_level_bounds=(1e-8, 1.)),
                         alpha=1e-8, normalize_y=True, n_restarts_optimizer=2)
    return search


def next_candidate(search, index, initial_points):
    if index < initial_points:
        return search.space.random_sample()
    suggested = search.suggest()
    return np.array([suggested[f'x{i}'] for i in range(6)])


def summarize(arrays):
    final = arrays['energy'][-1]
    chosen = np.argsort(final)[:len(final) // 2]
    return dict(trajectories=len(final), all_energy_mean=float(final.mean()),
                all_energy_sd=float(final.std(ddof=1)),
                all_fidelity_mean=float(arrays['fidelity'][-1].mean()),
                selected_count=len(chosen), selected_indices=chosen.tolist(),
                lowest_half_energy_mean=float(final[chosen].mean()),
                lowest_half_fidelity_mean=float(arrays['fidelity'][-1, chosen].mean()))


def run(args):
    args.output.mkdir(parents=True, exist_ok=args.resume)
    # The lock is process-held, so a restart cannot duplicate a live experiment.
    lock = (args.output / '.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    settings = {k: v for k, v in vars(args).items()
                if k not in ('output', 'resume', 'max_new_evaluations')}
    source_dir = Path(__file__).parent
    hashes = {name: hashlib.sha256((source_dir / name).read_bytes()).hexdigest()
              for name in ('measurement_bayes.py', 'measurement_fixed_feedback.py',
                           'measurement_feedback.py')}
    signature = dict(settings=settings, hashes=hashes,
        versions={name: importlib.metadata.version(name) for name in
                  ('numpy', 'scipy', 'bayesian-optimization', 'scikit-learn')})
    run_path = args.output / 'run.json'
    previous = json.loads(run_path.read_text()) if args.resume else {}
    if previous and previous['signature'] != signature:
        raise ValueError('Resume configuration, source or dependency versions changed')
    if previous.get('status') == 'passed':
        return
    metadata = dict(status='running', paper_reproduced=False, pid=os.getpid(),
        command=sys.argv, signature=signature, platform=platform.platform(),
        source='https://arxiv.org/abs/2212.02336v2',
        scope='Wu BO reconstruction, separate from Nie PPO; unpublished MATLAB settings differ',
        physics=dict(sites=4, hopping=1., dt=.1, strength=.1,
                     steps=args.steps, boundary='open'),
        selection='minimum observed training mean of lowest 25/50 energies; no test selection',
        local_choices=['uniform Fock initial-state sampling, including repeated basis states',
            'BayesianOptimization 2.0.4 / sklearn instead of MATLAB',
            'EI xi=0; ARD Matern5/2 plus fitted WhiteKernel; normalized targets',
            'GP alpha=1e-8, two hyperparameter restarts, library acquisition defaults',
            '10 initial candidates plus 60/100 BO iterations; figure count interpretation',
            'analytic vector unit Euclidean norm; shared test random streams within each pair'],
        elapsed_seconds=previous.get('elapsed_seconds', 0.))
    atomic_json(run_path, metadata)
    started = time.perf_counter()
    old_elapsed = metadata['elapsed_seconds']
    added = 0
    completed = []
    for particles in args.particles:
        for interaction in args.interactions:
            basis, _, kinetic, potential, feedback = bhm_operators(particles, interaction=interaction)
            hamiltonian = kinetic + potential
            energies, vectors = eigh(hamiltonian)
            target = vectors[:, 0]
            analytic = analytic_reference(basis, feedback, target, .1, interaction)
            iterations = args.iterations if args.iterations is not None else (60 if interaction == 0 else 100)
            budget = args.initial_points + iterations
            for repetition in range(args.repetitions):
                name = f'N{particles}-U{interaction:g}-rep{repetition:02d}'
                directory = args.output / name
                directory.mkdir(exist_ok=True)
                metric_path = directory / 'metrics.json'
                if metric_path.exists():
                    completed.append(json.loads(metric_path.read_text()))
                    continue
                case_seed = args.seed + particles * 100000 + int(interaction) * 10000 + repetition * 1000
                checkpoint = directory / 'checkpoint.pkl'
                if checkpoint.exists():
                    # Only load our own checkpoint, never a downloaded pickle.
                    state = pickle.loads(checkpoint.read_bytes())
                    search, rows = state['search'], state['rows']
                else:
                    search, rows = new_search(case_seed), []
                # Rewrite from the atomic checkpoint: an interrupted JSON append
                # must not introduce a duplicated candidate or consume RNG twice.
                trace = directory / 'training.jsonl'
                trace.write_text(''.join(json.dumps(row) + '\n' for row in rows))
                for index in range(len(rows), budget):
                    theta = next_candidate(search, index, args.initial_points)
                    before = time.perf_counter()
                    sample_seed = case_seed + index + 1
                    arrays, norm_error = propagate(basis, hamiltonian, feedback, target, theta,
                        count=50, seed=sample_seed, dt=.1, strength=.1, steps=args.steps)
                    stats = summarize(arrays)
                    score = stats['lowest_half_energy_mean']
                    search.register(params=theta, target=-score)
                    row = dict(candidate=index, phase='initial' if index < args.initial_points else 'BO',
                        theta=theta.tolist(), sample_seed=sample_seed, training_energy=score,
                        best_training_energy=min(score, rows[-1]['best_training_energy']) if rows else score,
                        seconds=time.perf_counter() - before, max_norm_error=norm_error,
                        final_energies=arrays['energy'][-1].tolist(),
                        final_fidelities=arrays['fidelity'][-1].tolist(),
                        initial_fock_indices=arrays['initial_fock_indices'].tolist())
                    rows.append(row)
                    temporary = checkpoint.with_suffix('.tmp')
                    temporary.write_bytes(pickle.dumps(dict(search=search, rows=rows)))
                    temporary.replace(checkpoint)
                    with trace.open('a') as stream:
                        stream.write(json.dumps(row) + '\n')
                    added += 1
                    progress = dict(case=name, completed_candidates=len(rows), budget=budget,
                        training_energy=score, best_training_energy=row['best_training_energy'],
                        seconds=row['seconds'])
                    print(json.dumps(progress), flush=True)
                    atomic_json(args.output / 'progress.json', progress)
                    metadata['elapsed_seconds'] = old_elapsed + time.perf_counter() - started
                    atomic_json(run_path, metadata)
                    if args.max_new_evaluations and added >= args.max_new_evaluations:
                        metadata['status'] = 'incomplete'
                        atomic_json(run_path, metadata)
                        return
                best_index = int(np.argmin([row['training_energy'] for row in rows]))
                theta = np.array(rows[best_index]['theta'])
                evaluations = {}
                test_seed = case_seed + 900
                count = 20 if interaction == 0 else 200
                for label, parameters in [('BO', theta), ('analytic', analytic['theta'])]:
                    arrays, norm_error = propagate(basis, hamiltonian, feedback, target, parameters,
                        count=count, seed=test_seed, dt=.1, strength=.1, steps=args.steps)
                    np.savez_compressed(directory / f'{label}-evaluation.npz', **arrays)
                    evaluations[label] = dict(**summarize(arrays), max_norm_error=norm_error)
                result = dict(case=name, particles=particles, interaction=interaction,
                    repetition=repetition, candidates=budget, ground_energy=float(energies[0]),
                    training_seed=case_seed, test_seed=test_seed, best_candidate=best_index,
                    selected_theta=theta.tolist(), analytic=analytic, evaluations=evaluations,
                    primary_test_statistic='all_energy_mean' if interaction == 0 else 'lowest_half_energy_mean',
                    paper_reproduced=False)
                atomic_json(metric_path, result)
                completed.append(result)
                atomic_json(args.output / 'metrics.json', dict(cases=completed, paper_reproduced=False))
    metadata.update(status='passed', elapsed_seconds=old_elapsed + time.perf_counter() - started,
                    peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    completed_repetitions=len(completed))
    atomic_json(run_path, metadata)
    lock.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--particles', type=int, nargs='+', default=[3, 4], choices=[3, 4])
    parser.add_argument('--interactions', type=float, nargs='+', default=[0., 5.], choices=[0., 5.])
    parser.add_argument('--repetitions', type=int, default=10)
    parser.add_argument('--initial-points', type=int, default=10)
    parser.add_argument('--iterations', type=int)
    parser.add_argument('--steps', type=int, default=500)
    parser.add_argument('--seed', type=int, default=61301)
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--max-new-evaluations', type=int, default=0,
                        help='Stop after this many new candidates, retaining exact optimizer state')
    args = parser.parse_args()
    if min(args.steps, args.repetitions, args.initial_points) < 1 or args.iterations is not None and args.iterations < 0:
        parser.error('Counts must be positive; iterations may be zero')
    run(args)


if __name__ == '__main__':
    main()
