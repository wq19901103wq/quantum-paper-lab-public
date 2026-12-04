"""Packed int8 weights must be counted in memory comparisons."""
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).parents[1]/'scripts'))
from ensemble_quantization import HistogramChunks, model_size, tensor_storage


def test_packed_weight_storage_is_not_empty():
    torch.backends.quantized.engine = 'qnnpack'
    model = torch.nn.Sequential(torch.nn.Linear(100, 20)).eval()
    quantized = torch.ao.quantization.quantize_dynamic(model, {torch.nn.Linear}, dtype=torch.qint8)
    size = model_size(quantized)
    # Weight 2000 int8 bytes, bias 20 float32, scale float32 and zero-point int64.
    assert size['parameters_and_buffers_bytes'] == 0
    assert size['state_tensor_payload_bytes'] == 2000+80+4+8
    assert size['quantization_metadata_bytes'] == 16
    assert size['serialized_state_dict_bytes'] > size['state_tensor_payload_bytes']


def test_histogram_chunk_preserves_all_dense_inputs():
    layer = torch.nn.Sequential(torch.nn.Linear(48, 70), torch.nn.Sigmoid())
    x = torch.randn(257, 48)
    torch.testing.assert_close(HistogramChunks(layer, 128)(x), layer(x))
    payload, metadata = tensor_storage({'nested': (torch.ones(2), [torch.ones(3, dtype=torch.int8)])})
    assert (payload, metadata) == (11, 0)
