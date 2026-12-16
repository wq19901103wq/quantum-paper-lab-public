"""Test Large against the published CNN and an uninterrupted AdamW update."""
import copy
import os
from pathlib import Path
import sys

import pytest
import torch
from torch.utils.data import DataLoader, TensorDataset

source = os.environ.get('QEC_AUTHOR_SOURCE')
if not source:
    pytest.skip('set QEC_AUTHOR_SOURCE to the author checkout', allow_module_level=True)
sys.path[:0] = [source, str(Path(__file__).resolve().parents[1]/'scripts')]
import qec_decoder as q
from qec_decoder.train import CosineWarmupSchedule
from train_yan_large import large, save_state, restore, runner


@pytest.mark.parametrize('device', ['cpu'] + (['mps'] if torch.backends.mps.is_available() else []))
def test_large_forward_and_resume(tmp_path, device):
    torch.set_num_threads(2)
    torch.manual_seed(17)
    c = q.make_surface_code_circuit(3, 3, .005)
    net = large(q, c)
    x, y = [torch.tensor(a, dtype=torch.float) for a in
            c.compile_detector_sampler(seed=8287).sample(24, separate_observables=True)]
    assert net.mapper(x).shape == (24, 2, 4, 4, 4)
    model = copy.deepcopy(net).to(device)
    net.eval()
    model.eval()
    a, b = net(x), model(x.to(device))
    torch.testing.assert_close(a, b.cpu(), atol=1e-5, rtol=1e-4)
    a.mean().backward()
    b.mean().backward()
    for u, v in zip(net.parameters(), model.parameters()):
        torch.testing.assert_close(u.grad, v.grad.cpu(), atol=1e-5, rtol=1e-4)
    loader = DataLoader(TensorDataset(x.to(device), y.to(device)), batch_size=8, shuffle=True)
    opt = torch.optim.AdamW(model.parameters(), lr=.0005, weight_decay=.001)
    schedule = CosineWarmupSchedule(.0005, 5, 80, .000001, 2)
    _, step = runner.train_epoch(model, loader, opt, schedule, 0)
    path = tmp_path/'checkpoint.pt'
    save_state(path, model, opt, step, dict(weights=model.state_dict()), [dict(epoch=1)], device)
    expected, _ = runner.train_epoch(model, loader, opt, schedule, step)
    resumed = large(q, c).to(device)
    other = torch.optim.AdamW(resumed.parameters())
    offset, best, history = restore(path, resumed, other, device)
    assert step == offset == 2 and history == [dict(epoch=1)]
    assert torch.equal(best['weights']['fc1.weight'], resumed.fc1.weight.cpu())
    actual, _ = runner.train_epoch(resumed, loader, other, schedule, offset)
    assert actual == pytest.approx(expected, abs=1e-6)
    for u, v in zip(model.parameters(), resumed.parameters()):
        torch.testing.assert_close(u, v, atol=1e-6, rtol=1e-5)


def test_large_update_against_author(tmp_path):
    from qec_decoder.train import train_decoder

    # Use fresh data and the same initial weights. Three batches ensure the
    # unpaired last batch is also checked. The public loop steps twice here.
    torch.manual_seed(43)
    circuit = q.make_surface_code_circuit(3, 3, .005)
    source_model = large(q, circuit)
    local_model = copy.deepcopy(source_model)
    x, y = circuit.compile_detector_sampler(seed=8288).sample(21, separate_observables=True)
    loader = DataLoader(TensorDataset(torch.tensor(x).float(), torch.tensor(y).float()), batch_size=8)
    config = q.make_benchmark_config('cnn', d=3, r=3, ratio=1., epochs=1, max_epochs=1,
                                     batch_size=8, num_workers=0, save_dir=str(tmp_path), log_dir=None)
    rng = torch.get_rng_state()
    result = train_decoder(source_model, loader, loader, config)
    torch.set_rng_state(rng)
    opt = torch.optim.AdamW(local_model.parameters(), lr=config.lr, weight_decay=config.weight_decay)
    schedule = CosineWarmupSchedule(.0005, 5, 80, .000001, 2)
    loss, step = runner.train_epoch(local_model, loader, opt, schedule, 0)
    assert step == 2
    assert loss == pytest.approx(result['history']['train_loss'][0], abs=1e-6)
    reference = torch.load(result['model_path'], map_location='cpu', weights_only=True)
    for k, v in local_model.state_dict().items():
        torch.testing.assert_close(v, reference[k], atol=1e-7, rtol=1e-6)


def test_grid_inputs_and_mwpm():
    import hashlib
    import pymatching
    from yan_large_compare import HERE, read
    sig = read(HERE/'signature.json')
    circuit = q.make_surface_code_circuit(3, 3, .005)
    decoder = pymatching.Matching.from_detector_error_model(circuit.detector_error_model(decompose_errors=True))
    for i, split in enumerate(('train', 'selection', 'final')):
        row = sig['data'][split]
        assert row['shots'] == (50000 if i else 100000)
        assert row['seed'] == 20261102 + i
        x, y = circuit.compile_detector_sampler(seed=row['seed']).sample(row['shots'], separate_observables=True)
        assert hashlib.sha256(x.tobytes()+y.tobytes()).hexdigest() == row['xy_sha256']
        if i:
            assert (decoder.decode_batch(x) != y).sum() == row['mwpm_errors'] == (835 if i == 1 else 795)
