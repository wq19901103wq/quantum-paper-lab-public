"""Check MLP tail gradients and recovery without touching the production seeds."""
import copy
import os
from pathlib import Path
import sys

import pytest
import torch

source = os.environ.get('QEC_AUTHOR_SOURCE')
if not source:
    pytest.skip('set QEC_AUTHOR_SOURCE to the author checkout', allow_module_level=True)
sys.path[:0] = [source, str(Path(__file__).resolve().parents[1]/'scripts')]
import qec_decoder as q
from qec_decoder.train import CosineWarmupSchedule, train_decoder
from train_yan_scale import batches, large, runner


def trial(device, d=3):
    torch.set_num_threads(2)
    torch.manual_seed(781)
    x, y = q.make_surface_code_circuit(d, d, .005).compile_detector_sampler(seed=56129).sample(
        21, separate_observables=True)
    data = torch.tensor(x).float(), torch.tensor(y).float()
    loader = list(batches(data, 8, device, True))
    assert [len(x) for x, _ in loader] == [8, 8, 5]
    return loader, CosineWarmupSchedule(.0005, 5, 80, .000001, 2)


@pytest.mark.parametrize('d, parameters', [(3, 12648449), (5, 12746753)])
def test_full_batch_vs_author(tmp_path, d, parameters):
    loader, schedule = trial('cpu', d)
    src = q.MLPDecoder(loader[0][0].shape[1], ratio=1.)
    model = copy.deepcopy(src)
    config = q.make_benchmark_config('mlp', d=d, r=d, ratio=1., epochs=1, max_epochs=1,
                                    batch_size=8, num_workers=0, save_dir=str(tmp_path), log_dir=None)
    assert q.count_parameters(src) == parameters and config.weight_decay == .0001
    rng = torch.get_rng_state()
    result = train_decoder(src, loader, loader, config)
    torch.set_rng_state(rng)
    opt = torch.optim.AdamW(model.parameters(), lr=config.lr, weight_decay=config.weight_decay)
    loss, step = runner.train_epoch(model, loader, opt, schedule, 0)
    assert step == 2
    assert loss == pytest.approx(result['history']['train_loss'][0], abs=1e-6)
    reference = torch.load(result['model_path'], map_location='cpu', weights_only=True)
    for k, v in model.state_dict().items():
        torch.testing.assert_close(v, reference[k], atol=1e-7, rtol=1e-6)


@pytest.mark.parametrize('device', ['cpu'] + (['mps'] if torch.backends.mps.is_available() else []))
def test_checkpoint_replays_next_epoch(tmp_path, device):
    loader, schedule = trial(device)
    model = q.MLPDecoder(24, ratio=.125).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=.0005, weight_decay=.0001)
    _, step = runner.train_epoch(model, loader, opt, schedule, 0)
    path = tmp_path/'state.pt'
    large.save_state(path, model, opt, step, dict(weights=model.state_dict()), [dict(epoch=1)], device)
    expected, _ = runner.train_epoch(model, loader, opt, schedule, step)
    other = q.MLPDecoder(24, ratio=.125).to(device)
    second = torch.optim.AdamW(other.parameters())
    offset, best, rows = large.restore(path, other, second, device)
    assert offset == 2 and rows == [dict(epoch=1)]
    assert torch.equal(best['weights']['output_layer.weight'], other.output_layer.weight.cpu())
    loss, final_step = runner.train_epoch(other, loader, second, schedule, offset)
    assert final_step == 4 and loss == pytest.approx(expected, abs=1e-6)
    for u, v in zip(model.parameters(), other.parameters()):
        torch.testing.assert_close(u, v, atol=1e-6, rtol=1e-5)
