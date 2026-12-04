"""Numerical boundaries for the shared metric, graph and author pass adapter."""
import sys
from pathlib import Path

import numpy as np
import pytest
import torch
from pytket import Circuit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from adaptive_compilation import CompilationEnv, CircuitGINE, circuit_graph, default_compiler, load_author, paper_actions
from circuit_tasks import unitary_error, two_qubit_count
from run_adaptive_compilation import measure


@pytest.fixture(scope="module")
def author():
    """Use the same external source as the reference run, with no vendored code."""
    return load_author(Path(__file__).resolve().parents[1] / ".upstream/rl-for-adaptive-circuit-optimisation")


def test_phase_metric_distinguishes_wrong_circuit():
    """A global phase is harmless; an orthogonal gate is not."""
    identity = np.eye(2, dtype=complex)
    assert unitary_error(identity, 1j * identity) < 1e-12
    assert unitary_error(identity, np.array([[0, 1], [1, 0]])) == 1


def test_default_compiler_can_remove_idle_wires(author):
    """Skip QASM relabelling so an idle middle wire retains the correct IO map."""
    original = author[0].CleanUpQuantinuumDefault(optimisation_level=2, device_name="H2-1")
    circuit = Circuit(3).ZZPhase(.3, 0, 2)
    assert original.apply(circuit).n_qubits == 2
    for level in (2, 3):
        compiler = default_compiler(author[0], level)
        row = measure(dict(id="idle-middle", split="edge", family="test", circuit=circuit.to_dict()),
                      f"default_{level}", lambda c: (compiler.apply(c), [], "fixed_pass"))
        assert row["max_unitary_error"] < 1e-8
        assert Circuit.from_dict(row["output_circuit"]).qubits == circuit.qubits


def test_graph_ports_and_padding(author):
    """A 2q gate has both port labels; padded storage must not affect the GNN."""
    _, reward, _ = author
    circuit = Circuit(2).ZZPhase(.3, 0, 1)
    obs = circuit_graph(circuit)
    assert tuple(obs["sizes"]) == (5, 8)
    assert obs["edge_features"][:8, 2].sum() == 2
    assert obs["edge_features"][:8, 3].sum() == 2
    env = CompilationEnv([circuit], paper_actions(author[0]), reward)
    graph = CircuitGINE(env.observation_space, hidden=16, layers=2).eval()
    original = {k: torch.as_tensor(v[None]) for k, v in obs.items()}
    altered = {k: v.clone() for k, v in original.items()}
    altered["nodes"][:, 5:] = 100
    altered["edge_features"][:, 8:] = 100
    torch.testing.assert_close(graph(original), graph(altered))


def test_reward_zero_stop_and_pass_unitaries(author):
    """Reward telescopes using n0; zero inputs stop; all seven actions preserve U."""
    compilers, reward, search = author
    actions = paper_actions(compilers)
    circuit = compilers.RLRebase().apply(Circuit(3).H(0).CX(0, 1).CX(0, 1).Rz(.3, 2))
    initial = circuit.get_unitary()
    for action in actions:
        assert unitary_error(initial, action.apply(circuit).get_unitary()) < 1e-8
    env = CompilationEnv([circuit], actions, reward)
    env.reset(seed=2)
    _, actual, terminated, _, _ = env.step(0)
    assert actual == pytest.approx(reward(two_qubit_count(circuit), two_qubit_count(env.circuit), two_qubit_count(circuit)) - .013)
    env.reset(options={"circuit": Circuit(2).Rz(.3, 0)})
    _, actual, terminated, truncated, _ = env.step(0)
    assert (actual, terminated, truncated) == (0, True, False)
    env.reset(options={"circuit": Circuit(2).ZZPhase(.3, 0, 1)})
    _, actual, terminated, truncated, _ = env.step(6)
    assert (actual, terminated, truncated) == (0, True, False)
    _, output, sequence = search(circuit, 0, actions, 1, reward)
    assert len(sequence) <= 1
    assert two_qubit_count(output) <= two_qubit_count(circuit)
