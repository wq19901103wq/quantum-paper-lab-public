"""Functional address/rounding tests against an independently calculated image.

Run after run_hls_projection.py with HLS_PROJECTION_HOST=<output>/host.
No cycle or hardware resource claim follows from these tests.
"""
import os
from pathlib import Path
import struct
import subprocess
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from run_hls_projection import write_input


@pytest.fixture
def host():
    value = os.environ.get('HLS_PROJECTION_HOST')
    if not value:
        pytest.skip('set HLS_PROJECTION_HOST to the compiled functional simulator')
    path = Path(value).resolve()
    assert path.is_file()
    return path


def test_stride_axes_burst_alignment_and_rounding(host, tmp_path):
    # Distinct x/y gradients and a non-square image expose transposition and
    # compact-vs-1024 stride errors. Origins span every 16-float burst offset.
    y, x = np.indices((67, 81))
    image = (100 * y + x).astype(float)
    projector = np.zeros((31, 31))
    projector[1, 28], projector[27, 3] = 1., 2.
    positions = np.array([[30.5, 20.5 + offset] for offset in range(16)])
    source, output = tmp_path/'input.bin', tmp_path/'out.bin'
    write_input(source, image, positions, projector, projector.sum())
    subprocess.run([str(host), str(source), str(output)], check=True)
    values = np.fromfile(output, dtype='<f4')
    # All coordinates are positive half integers, so std::round goes upward.
    expected = np.array([image[17, int(p[1]+.5)+13] +
                         2 * image[43, int(p[1]+.5)-12] for p in positions])
    np.testing.assert_array_equal(values, expected)


def test_zero_projector(host, tmp_path):
    source, output = tmp_path/'input.bin', tmp_path/'out.bin'
    write_input(source, np.ones((31, 31)), np.array([[15., 15.]]),
                np.zeros((31, 31)), 0.)
    subprocess.run([str(host), str(source), str(output)], check=True)
    np.testing.assert_array_equal(np.fromfile(output, dtype='<f4'), [0.])


def test_invalid_edge_rejected_by_host(host, tmp_path):
    source, output = tmp_path/'input.bin', tmp_path/'out.bin'
    write_input(source, np.ones((31, 31)), np.array([[15., 15.]]),
                np.ones((31, 31)), 961.)
    # Mutate the host payload directly so this exercises the C++ guard too.
    with source.open('r+b') as stream:
        stream.seek(12)
        stream.write(struct.pack('<f', 14.))
    result = subprocess.run([str(host), str(source), str(output)],
                            capture_output=True, text=True)
    assert result.returncode == 1
    assert 'window extends past image' in result.stderr
    assert not output.exists()
