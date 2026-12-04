"""Check physical conventions, code distance and logical metric, not plot styling."""
import sys
from pathlib import Path

import numpy as np
import pymatching
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from neutral_atom_rounds import memory_circuit, lepr


@pytest.mark.parametrize("distance,rounds", [(3, 1), (3, 4), (5, 4)])
def test_noiseless_detectors_and_observable(distance, rounds):
    circuit = memory_circuit(distance, rounds, 0)
    dets, obs = circuit.compile_detector_sampler(seed=71).sample(128, separate_observables=True)
    assert not dets.any() and not obs.any()


@pytest.mark.parametrize("distance,rounds", [(3, 1), (3, 4), (5, 4)])
def test_noise_locations_and_distance(distance, rounds):
    circuit = memory_circuit(distance, rounds)
    one = sum(len(i.targets_copy()) for i in circuit if i.name == "DEPOLARIZE1")
    two = sum(len(i.targets_copy()) // 2 for i in circuit if i.name == "DEPOLARIZE2")
    # Resets + measurements + n-1 data idles; no H noise or final idle.
    assert one == rounds * (3 * distance**2 - 2) + distance**2
    assert two == rounds * 4 * distance * (distance - 1)
    assert len(circuit.shortest_graphlike_error()) == distance
    dem = circuit.detector_error_model(decompose_errors=True)
    matching = pymatching.Matching.from_detector_error_model(dem)
    # Every single detector-model mechanism at d>=3 must decode correctly,
    # including one physical fault decomposed into correlated components.
    for error in dem.flattened():
        if error.type != "error":
            continue
        syndrome = np.zeros(circuit.num_detectors, dtype=np.uint8)
        observable = np.zeros(circuit.num_observables, dtype=np.uint8)
        for target in error.targets_copy():
            if target.is_relative_detector_id():
                syndrome[target.val] ^= 1
            elif target.is_logical_observable_id():
                observable[target.val] ^= 1
        assert np.array_equal(matching.decode(syndrome), observable)


def test_metric_inverts_parity_accumulation():
    for n in (1, 4, 20):
        epsilon = 0.01
        p = (1 - (1 - 2 * epsilon)**n) / 2
        assert lepr(p, n) == pytest.approx(epsilon)
