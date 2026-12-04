"""Read bounded prefixes of DeepMind's public Pauli+ TFRecord shards.

Source: https://storage.googleapis.com/gdm-qec/README (CC-BY 4.0 data).
The download stops after the requested records; it does not fetch the full
multi-GB shard. TensorFlow is unnecessary. Prefixes are NOT random samples.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import struct
import time
import urllib.request

import crc32c
import numpy as np
from tensorboard.compat.proto import tensor_pb2
from tfrecord import example_pb2


FEATURES = ('stabilizer_measurements', 'detector_events',
            'stabilizer_measurements_leakage', 'detector_events_leakage')
LABEL = 'equivalent_logical_qubit_measurements'
BASE = 'https://storage.googleapis.com/gdm-qec/'


def coordinates(distance):
    """Author README order, converted from [x,y]/2 to our integer [y,x]."""
    if distance not in (3, 5, 7, 9, 11):
        raise ValueError('The public dataset has distances 3, 5, 7, 9, 11.')
    result = []
    for y in range(distance, -1, -1):
        if y == distance:
            xs = range(2, distance, 2)
        elif y == 0:
            xs = range(1, distance, 2)
        elif y % 2 == 0:
            xs = range(0, distance)
        else:
            xs = range(1, distance + 1)
        result.extend((y, x) for x in xs)
    return np.asarray(result, dtype=np.int64)


def masked_crc(data):
    value = crc32c.crc32c(data)
    return (((value >> 15) | (value << 17)) + 0xa282ead8) & 0xffffffff


def read_record(stream):
    header = stream.read(12)
    if len(header) != 12:
        raise EOFError('Incomplete TFRecord header.')
    size, checksum = struct.unpack('<QI', header)
    if masked_crc(header[:8]) != checksum or size > 16_000_000:
        raise ValueError('Invalid TFRecord length/CRC.')
    raw = stream.read(size)
    checksum = stream.read(4)
    if len(raw) != size or len(checksum) != 4:
        raise EOFError('Incomplete TFRecord payload.')
    if masked_crc(raw) != struct.unpack('<I', checksum)[0]:
        raise ValueError('Invalid TFRecord payload CRC.')
    return raw


def parse_record(raw):
    example = example_pb2.Example.FromString(raw)
    result = {}
    for key in (*FEATURES, LABEL):
        values = example.features.feature[key].bytes_list.value
        if len(values) != 1:
            raise ValueError(f'{key}: expected one serialized TensorProto.')
        tensor = tensor_pb2.TensorProto.FromString(values[0])
        shape = tuple(dim.size for dim in tensor.tensor_shape.dim)
        expected = 4 if key == LABEL else 1  # DT_UINT8 / DT_FLOAT
        if tensor.dtype != expected or tensor.tensor_shape.unknown_rank:
            raise ValueError(f'{key}: unexpected dtype or unknown shape.')
        dtype = np.uint8 if key == LABEL else np.dtype('<f4')
        if tensor.tensor_content:
            value = np.frombuffer(tensor.tensor_content, dtype=dtype).reshape(shape)
        else:
            value = np.asarray(tensor.int_val if key == LABEL else tensor.float_val,
                               dtype=dtype)
            if value.size == 1:
                value = np.full(shape, value[0], dtype=dtype)
            value = value.reshape(shape)
        result[key] = value
    return result


def inspect_arrays(arrays, distance):
    """Identify terminal basis from hard parity vs copied off-basis slots.

    Never infer a mask separately for each shot: that would depend on the
    observed probabilities. Require one geometric mask for the full dataset.
    Adjacent logical-line parity must match the intervening final stabilizers.
    This determines row/column orientation and checks label order.
    """
    measurements = arrays[FEATURES[0]]
    expected = (measurements.shape[0], 26, distance * distance - 1)
    for key in FEATURES:
        value = arrays[key]
        if value.shape != expected or not np.isfinite(value).all():
            raise ValueError(f'{key}: expected finite data of shape {expected}.')
        if np.any((value < 0) | (value > 1)):
            raise ValueError(f'{key}: probability outside [0,1].')
    labels = arrays[LABEL]
    if labels.shape != (expected[0], distance) or not np.isin(labels, (0, 1)).all():
        raise ValueError('Invalid logical-line labels.')
    final = measurements[:, -1]
    final_leakage = arrays[FEATURES[2]][:, -1]
    # Data-qubit readout AND leakage are thresholded by the author. A hard
    # leakage value of one remains a defined input, not an off-basis slot.
    defined = np.all(np.isin(final, (0, 1)) & np.isin(final_leakage, (0, 1)), axis=0)
    coords = coordinates(distance)
    parity = coords.sum(axis=1) % 2
    if not any(np.array_equal(defined, parity == p) for p in (0, 1)):
        raise ValueError('Terminal mask does not follow one stabilizer sublattice.')
    for key in (FEATURES[0], FEATURES[2]):
        if not np.array_equal(arrays[key][:, -1, ~defined], arrays[key][:, -2, ~defined]):
            raise ValueError('Off-basis terminal slots are not copies of prior measurements.')
    # In this layout, checks at y=1..d-1 relate adjacent row observables;
    # checks at x=1..d-1 relate adjacent column observables.
    candidates = []
    for axis, axis_name in ((0, 'row'), (1, 'column')):
        other_axis = 1 - axis
        # For row observables the selected check sublattice has left/right
        # boundaries; for column observables it has top/bottom boundaries.
        if not np.any(defined & np.isin(coords[:, other_axis], (0, distance))):
            continue
        for reverse in (False, True):
            target = labels[:, ::-1] if reverse else labels
            mismatches = 0
            for line in range(1, distance):
                selected = defined & (coords[:, axis] == line)
                parity_value = np.bitwise_xor.reduce(final[:, selected].astype(np.uint8), axis=1)
                mismatches += int(np.count_nonzero(parity_value != (target[:, line-1] ^ target[:, line])))
            if mismatches == 0:
                candidates.append((axis_name, reverse))
    if len(candidates) != 1:
        raise ValueError(f'Logical-line orientation ambiguous or inconsistent: {candidates}.')
    axis_name, reversed_labels = candidates[0]
    # Preserve the author label order: metrics must always use original label
    # zero. The public d3 records are ordered from high y to low y.
    return {'records': expected[0], 'distance': distance, 'rounds': 25,
            'feature_order': list(FEATURES), 'coordinates_yx': coords.tolist(),
            'final_defined': defined.tolist(), 'logical_axis': axis_name,
            'logical_line_order': 'descending' if reversed_labels else 'ascending',
            'final_hard_leakage_fraction': float(final_leakage[:, defined].mean()),
            'label_positive_rate': labels.mean(axis=0).tolist(),
            'mean_soft_detector_density': float(arrays['detector_events'][:, :-1].mean()),
            'mean_soft_leakage': float(arrays['stabilizer_measurements_leakage'][:, :-1].mean()),
            'adjacent_label_parity_mismatches': 0}


def load_inputs(path):
    with np.load(path, allow_pickle=False) as data:
        arrays = {key: data[key] for key in (*FEATURES, LABEL)}
    distance = arrays[LABEL].shape[1]
    metadata = inspect_arrays(arrays, distance)
    features = np.stack([arrays[key] for key in FEATURES], axis=-1)
    mask = np.asarray(metadata['final_defined'], dtype=bool)
    # The final off-basis probabilities have no measurement interpretation.
    # Explicitly remove them, rather than treating copied floats as data.
    features[:, -1, ~mask] = 0
    return features[:, :-1], features[:, -1], arrays[LABEL], mask, metadata


def download_prefix(output, distance, split, count, shard=0):
    output = Path(output)
    path = output / f'd{distance}-{split}-{count}.npz'
    manifest = path.with_suffix('.json')
    if path.exists() or manifest.exists():
        raise FileExistsError(f'Existing sample retained: {path}')
    output.mkdir(parents=True, exist_ok=True)
    url = BASE + f'pauliplus--d={distance}--split={split}.tfrecord-{shard:05d}'
    started = time.perf_counter()
    values = {key: [] for key in (*FEATURES, LABEL)}
    digest = hashlib.sha256()
    with urllib.request.urlopen(url, timeout=60) as response:
        headers = dict(response.headers)
        with gzip.GzipFile(fileobj=response) as stream:
            for i in range(count):
                raw = read_record(stream)
                digest.update(struct.pack('<Q', len(raw)))
                digest.update(raw)
                parsed = parse_record(raw)
                for key in values:
                    values[key].append(parsed[key])
                if (i + 1) % 1024 == 0:
                    print(json.dumps({'split': split, 'records': i+1}), flush=True)
    arrays = {key: np.stack(value) for key, value in values.items()}
    metadata = inspect_arrays(arrays, distance)
    np.savez_compressed(path, **arrays)
    metadata.update({'source_url': url, 'readme_url': BASE+'README',
        'license': 'CC-BY-4.0', 'split': split, 'shard': shard,
        'selection': f'First {count} records of shard {shard}; not a randomized subset.',
        'record_payloads_sha256': digest.hexdigest(),
        'npz_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
        'source_etag': headers.get('ETag'), 'seconds': time.perf_counter()-started})
    manifest.write_text(json.dumps(metadata, indent=2)+'\n')
    print(json.dumps(metadata), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--distance', type=int, default=3)
    parser.add_argument('--split', choices=('train', 'eval', 'test'), required=True)
    parser.add_argument('--count', type=int, required=True)
    parser.add_argument('--shard', type=int, default=0)
    args = parser.parse_args()
    if args.count < 16:
        parser.error('Use at least 16 records to determine orientation robustly.')
    download_prefix(args.output, args.distance, args.split, args.count, args.shard)


if __name__ == '__main__':
    main()
