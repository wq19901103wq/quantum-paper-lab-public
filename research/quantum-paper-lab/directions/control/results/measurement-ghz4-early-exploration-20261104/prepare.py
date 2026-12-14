"""Freeze the single early-exploration comparison before training."""
from dataclasses import replace, asdict
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import sys

import jax
import numpy as np
from flax import serialization

HERE = Path(__file__).resolve().parent
CONTROL = HERE.parents[1]
sys.path.insert(0, str(CONTROL / 'scripts'))
from measurement_feedback import Config, FeedbackModel
from measurement_ppo import PPO, PPOConfig

source = HERE.parent / 'measurement-ghz4-born-exact-full-20261104'
settings = json.loads((source / 'settings.json').read_text())
model = FeedbackModel(Config(**settings['physical']))
normal = PPO(model, PPOConfig(**settings['ppo']))
raised = PPO(model, replace(normal.config, feedback_std_floor=.3))
key, init_key = jax.random.split(jax.random.PRNGKey(settings['seed']))
initial, intervention = normal.initialize(init_key), raised.initialize(init_key)
for a, b in zip(jax.tree_util.tree_leaves(initial), jax.tree_util.tree_leaves(intervention)):
    np.testing.assert_array_equal(a, b)
parameter_hash = hashlib.sha256(serialization.to_bytes(initial.params)).hexdigest()
assert parameter_hash == json.loads((source / 'study.json').read_text())['initial_parameters_sha256']
for trainer in (normal, raised):
    result = jax.device_get(trainer.evaluate(initial.params, jax.random.PRNGKey(100042), 1000))
    with np.load(source / 'initial.npz') as saved:
        for field, values in result.items():
            np.testing.assert_array_equal(values, saved[field])

hashes = {}
for directory, names in [(source, ('settings.json','checkpoint.msgpack','evaluation.npz','progress.jsonl')),
                         (HERE.parent / 'measurement-ghz4-exploration-20261104', ('run.json','comparison.json'))]:
    for name in names:
        path = directory / name
        hashes[str(path.relative_to(CONTROL))] = hashlib.sha256(path.read_bytes()).hexdigest()
record = dict(created_at=datetime.now(timezone.utc).isoformat(), paper_reproduced=False,
    question='Does preventing beta exploration shrinking below .3 from initialization avoid GHZ4 stagnation?',
    baseline=str(source.relative_to(CONTROL)), intervention='floor03',
    physical=settings['physical'], ppo=asdict(raised.config), train_seed=42,
    changed_parameter='Only feedback_std_floor: 0 -> .3; alpha and original S10 reward unchanged',
    initial_parameters_sha256=parameter_hash, initial_parameters_identical=True,
    both_initial_evaluations_exactly_match_archive=True,
    training_updates=20000, training_episodes=10240000, training_environment_steps=102400000,
    learning_rate='5e-5 linearly annealed over 20000 updates, fresh Adam from initialization',
    selection='Final update20000, all trajectories; no test-based stopping or intermediate selection',
    primary_evaluation_seed=100042, supplemental_evaluation_seeds=[200042,300042], episodes_per_seed=1000,
    primary='Final stochastic fidelity and energy under native sampling rules, plus zero-feedback F=.5',
    secondary='Cross-evaluate both final weights under floor0/floor.3; terminal P0000/P1111/coherence; full training F>.500001 counts',
    early_diagnostics='Record every update, compare shared pre-intervention prefix and beta std trajectory; no intermediate checkpoint selection',
    source_files_sha256=hashes,
    code_sha256={n:hashlib.sha256((CONTROL/'scripts'/n).read_bytes()).hexdigest()
                 for n in ('measurement_feedback.py','measurement_ppo.py','run_measurement_feedback.py')},
    paper_target=dict(source='CPL 43 110602, DOI 10.1088/0256-307X/43/11/110602', ghz4_fidelity=.9979, gamma_time=.6),
    limitations=['One paired training seed42, one preset scale; no claim about all exploration interventions.',
      'Maintaining noise also restricts the policy distribution; failure does not isolate all causes.',
      'Late recovery had only 1000 updates; early-vs-late difference would mix timing and budget.',
      'GHZ budget unknown; 20000 comes from BHM Table S2. Exact Born is a local finite-step correction.',
      'Author GHZ dt/hyperparameters, ensemble32, first input, action boundaries and model selection remain unresolved.'],
    references=['https://spinningup.openai.com/en/latest/algorithms/ppo.html#exploration-vs-exploitation',
                'https://github.com/luchris429/purejaxrl/tree/31756b197773a52db763fdbe6d635e4b46522a73'])
path = HERE / 'study.json'
if path.exists():
    raise FileExistsError('Study already frozen')
path.write_text(json.dumps(record, indent=2)+'\n')
print(json.dumps(dict(initial_parameters_identical=True, archived_initial_evaluations_exact=True,
                      initial_parameters_sha256=parameter_hash)))
