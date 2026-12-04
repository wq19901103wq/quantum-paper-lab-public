"""Public-format parsing and logical-label orientation, without network access."""
import io
from pathlib import Path
import struct
import sys

import numpy as np
import pytest
from tensorboard.compat.proto import tensor_pb2
from tfrecord import example_pb2

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from alphaqubit_data import (FEATURES, LABEL, coordinates, inspect_arrays,
                            load_inputs, masked_crc, parse_record, read_record)


def arrays():
    rng = np.random.default_rng(42)
    data = {key: rng.uniform(.02, .98, (64, 26, 8)).astype('float32')
            for key in FEATURES}
    coords = coordinates(3)
    mask = coords.sum(1) % 2 == 0
    for key in (FEATURES[0], FEATURES[2]):
        data[key][:, -1, ~mask] = data[key][:, -2, ~mask]
        data[key][:, -1, mask] = rng.integers(0, 2, (64, 4))
    labels = np.empty((64, 3), dtype=np.uint8)
    labels[:, 0] = rng.integers(0, 2, 64)
    for j, y in enumerate((2, 1)):
        selected = mask & (coords[:, 0] == y)
        labels[:, j+1] = labels[:, j] ^ np.bitwise_xor.reduce(
            data[FEATURES[0]][:, -1, selected].astype('uint8'), axis=1)
    data[LABEL] = labels
    return data, mask


def test_tfrecord_roundtrip_and_corrupt_or_truncated_records():
    data, _ = arrays()
    example = example_pb2.Example()
    for key, batch in data.items():
        tensor = tensor_pb2.TensorProto(dtype=4 if key == LABEL else 1)
        value = batch[0]
        for size in value.shape:
            tensor.tensor_shape.dim.add(size=size)
        tensor.tensor_content = value.tobytes()
        example.features.feature[key].bytes_list.value.append(tensor.SerializeToString())
    raw = example.SerializeToString()
    length = struct.pack('<Q', len(raw))
    record = length + struct.pack('<I', masked_crc(length)) + raw + struct.pack('<I', masked_crc(raw))
    decoded = parse_record(read_record(io.BytesIO(record)))
    for key in data:
        np.testing.assert_array_equal(decoded[key], data[key][0])
    damaged = bytearray(record)
    damaged[20] ^= 1
    with pytest.raises(ValueError, match='payload CRC'):
        read_record(io.BytesIO(damaged))
    with pytest.raises(EOFError):
        read_record(io.BytesIO(record[:-1]))


def test_geometric_final_mask_keeps_leakage_one_and_author_label_order(tmp_path):
    data, mask = arrays()
    np.savez(tmp_path / 'sample.npz', **data)
    bulk, final, labels, actual_mask, info = load_inputs(tmp_path / 'sample.npz')
    np.testing.assert_array_equal(actual_mask, mask)
    np.testing.assert_array_equal(labels, data[LABEL])
    np.testing.assert_array_equal(final[:, mask, 2], data[FEATURES[2]][:, -1, mask])
    assert final[:, mask, 2].max() == 1
    assert not final[:, ~mask].any()
    assert bulk.shape == (64, 25, 8, 4)
    assert info['logical_axis'] == 'row' and info['logical_line_order'] == 'descending'


def test_inconsistent_terminal_inputs_and_label_parities_are_rejected():
    data, _ = arrays()
    data[FEATURES[0]][0, -1, 0] += .001
    with pytest.raises(ValueError, match='copies'):
        inspect_arrays(data, 3)
    data, _ = arrays()
    data[LABEL][0, 1] ^= 1
    with pytest.raises(ValueError, match='orientation'):
        inspect_arrays(data, 3)
