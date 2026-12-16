"""Compare our resumable epoch adapter directly with the author's trainer.

Set QEC_AUTHOR_SOURCE to the unmodified public checkout. Without that optional
dependency these integration tests skip; no author's source is vendored here.
"""
import copy
import math
import os
from pathlib import Path
import sys

import numpy as np
import pytest
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

source = os.environ.get('QEC_AUTHOR_SOURCE')
if not source:
    pytest.skip('Set QEC_AUTHOR_SOURCE for author integration tests', allow_module_level=True)
sys.path.insert(0, source)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import qec_decoder as q
from qec_decoder.train import CosineWarmupSchedule, train_decoder, train_gnn_decoder
from run_author_neural import train_epoch, save_checkpoint, make_model

torch.set_num_threads(1)


@pytest.mark.parametrize('microbatch', [0, 2])
def test_logits_matches_author_incomplete_accumulation(tmp_path, microbatch):
    """Three minibatches leave the final update divided by two, like upstream."""
    torch.manual_seed(4)
    initial = nn.Sequential(nn.Linear(3, 8), nn.Tanh(), nn.Linear(8, 1))
    author, adapted = copy.deepcopy(initial), copy.deepcopy(initial)
    dataset = TensorDataset(torch.randn(11, 3), torch.randint(2, (11, 1)).float())
    loader = DataLoader(dataset, batch_size=4, shuffle=False)
    config = q.make_benchmark_config('mlp', epochs=1, max_epochs=1,
                                    save_dir=str(tmp_path), log_dir=None)
    original = train_decoder(author, loader, loader, config)
    optimizer = torch.optim.AdamW(adapted.parameters(), lr=config.lr, weight_decay=config.weight_decay)
    schedule = CosineWarmupSchedule(config.lr, 5, 80, 1e-6, 2)
    loss, step = train_epoch(adapted, loader, optimizer, schedule, 0, 2, microbatch)
    assert step == 2
    assert loss == pytest.approx(original['history']['train_loss'][0], rel=2e-6)
    expected = torch.load(original['model_path'], weights_only=True)
    for key, value in adapted.state_dict().items():
        torch.testing.assert_close(value, expected[key], atol=1e-7, rtol=1e-6)


def test_gnn_matches_author(tmp_path):
    """Check the author's logical-plus-syndrome loss and per-batch updates."""
    torch.manual_seed(7)
    circuit = q.make_surface_code_circuit(3, 3, .005)
    dem = circuit.detector_error_model(decompose_errors=True)
    x, y = circuit.compile_detector_sampler(seed=91).sample(6, separate_observables=True)
    loader = DataLoader(TensorDataset(torch.tensor(x).float(), torch.tensor(y).float()), batch_size=2)
    model = q.GNNDecoder(dem, ratio=.5, num_iterations=3)
    author, adapted = copy.deepcopy(model), copy.deepcopy(model)
    _, logical, _ = q.dem_to_check_matrix(dem)
    logical = torch.from_numpy(logical.toarray().T).float()
    config = q.make_benchmark_config('gnn', epochs=1, max_epochs=1,
                                    save_dir=str(tmp_path), log_dir=None)
    original = train_gnn_decoder(author, loader, loader, logical, config)
    optimizer = torch.optim.AdamW(adapted.parameters(), lr=config.lr, weight_decay=config.weight_decay)
    schedule = CosineWarmupSchedule(config.lr, 5, 80, 1e-6, len(loader))
    loss, step = train_epoch(adapted, loader, optimizer, schedule, 0, 2, 0, logical)
    assert step == len(loader)
    assert loss == pytest.approx(original['history']['train_loss'][0], rel=1e-7)
    expected = torch.load(original['model_path'], weights_only=True)
    for key, value in adapted.state_dict().items():
        torch.testing.assert_close(value, expected[key], atol=0, rtol=0)


def test_checkpoint_replays_shuffle_and_dropout(tmp_path):
    torch.manual_seed(9)
    model = nn.Sequential(nn.Linear(3, 8), nn.Dropout(.2), nn.Linear(8, 1))
    loader = DataLoader(TensorDataset(torch.randn(11, 3), torch.randint(2, (11, 1)).float()),
                        batch_size=4, shuffle=True)
    optimizer = torch.optim.AdamW(model.parameters(), lr=5e-4)
    schedule = CosineWarmupSchedule(5e-4, 5, 80, 1e-6, math.ceil(len(loader) / 2))
    _, step = train_epoch(model, loader, optimizer, schedule, 0, 2, 2)
    path = tmp_path / 'resume.pt'
    save_checkpoint(path, {'model': model.state_dict(), 'optimizer': optimizer.state_dict(),
                           'rng': torch.get_rng_state(), 'step': step})
    expected_loss, expected_step = train_epoch(model, loader, optimizer, schedule, step, 2, 2)
    state = torch.load(path, weights_only=False)
    resumed = copy.deepcopy(model)
    resumed.load_state_dict(state['model'])
    resumed_optimizer = torch.optim.AdamW(resumed.parameters(), lr=5e-4)
    resumed_optimizer.load_state_dict(state['optimizer'])
    torch.set_rng_state(state['rng'])
    loss, step = train_epoch(resumed, loader, resumed_optimizer, schedule, state['step'], 2, 2)
    assert loss == expected_loss
    assert step == expected_step
    for key, value in resumed.state_dict().items():
        torch.testing.assert_close(value, model.state_dict()[key], atol=0, rtol=0)


def test_d5_circuit_dem_and_mlp_forward():
    import pymatching
    circuit = q.make_surface_code_circuit(5, 5, .005)
    dem = circuit.detector_error_model(decompose_errors=True)
    matcher = pymatching.Matching.from_detector_error_model(dem)
    model = make_model(q, 'mlp', circuit, dem, 5, 5, .5)
    x, y = circuit.compile_detector_sampler(seed=7).sample(16, separate_observables=True)
    logits = model(torch.from_numpy(x.astype(np.float32)))
    assert circuit.num_detectors == 120
    assert logits.shape == (16, 1)
    assert matcher.decode_batch(x.astype(np.uint8)).shape == y.shape
