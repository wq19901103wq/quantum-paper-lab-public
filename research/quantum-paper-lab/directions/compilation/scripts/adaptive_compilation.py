"""Local graph observation, Gymnasium task and SB3 feature extractor.

Based on arXiv:2601.21629 §§3.1–3.3. Public author code supplies pass wrappers
and rewards; PPO and GINE use SB3/PyG. Padding, angle scaling, reverse edges,
MLP heads and finite episode limits below are explicit local design choices.
"""
import sys
from pathlib import Path

import gymnasium as gym
import numpy as np
import torch
from torch import nn
from torch_geometric.data import Batch, Data
from torch_geometric.nn import GINEConv, global_mean_pool
from stable_baselines3.common.torch_layers import BaseFeaturesExtractor
from pytket import OpType
from pytket.passes import SequencePass

from circuit_tasks import two_qubit_count

MAX_NODES = 1024
MAX_EDGES = 4096


def load_author(upstream):
    """Import the pinned external author checkout without copying its source.

    Version/clean-tree handling belongs to the existing experiment runner.
    Returns the compiler module, reward callable and beam-search callable.
    """
    sys.path.insert(0, str(Path(upstream).resolve() / "src"))
    from rl_for_adaptive_circuit_optimisation import compilers
    from rl_for_adaptive_circuit_optimisation.rewards import global_normalisation_reward
    from rl_for_adaptive_circuit_optimisation.compilers.beam_search_compiler import get_pass_sequence
    return compilers, global_normalisation_reward, get_pass_sequence


def paper_actions(compilers):
    """Build six author optimisation wrappers and the explicit stop action."""
    return [compilers.RebaseKAKDecomposition(), compilers.RebaseCliffordResynthesis(),
            compilers.RebaseCliffordSimp(), compilers.RebaseZXGraphlikeOptimisation(),
            compilers.RebasePauliSimp(), compilers.RebaseThreeQubitSquash(),
            compilers.DoNothing()]


def default_compiler(compilers, level):
    """Keep author optimisation passes but retain the input wire layout.

    Quantinuum 0.58.0 offline lists H2-1 instead of the author's H2-1LE.
    Its final FlattenRelabelRegistersPass removes idle wires and renumbers the
    rest for QASM export without retaining the original IO map. Skip only that
    layout step for exact operator comparisons; all gate optimisations remain.
    """
    compiler = compilers.CleanUpQuantinuumDefault(optimisation_level=level, device_name="H2-1")
    outer = compiler.compiler_pass.get_sequence()
    default = outer[0].get_sequence()
    assert default[-1].to_dict()["StandardPass"]["name"] == "FlattenRelabelRegistersPass"
    compiler.compiler_pass = SequencePass([SequencePass(default[:-1]), *outer[1:]])
    return compiler


def observation_space():
    """Fixed storage shapes for SB3; GNN forward removes all padding."""
    return gym.spaces.Dict({
        "nodes": gym.spaces.Box(-1, 1, (MAX_NODES, 8), np.float32),
        "edges": gym.spaces.Box(0, MAX_NODES - 1, (2, MAX_EDGES), np.int64),
        "edge_features": gym.spaces.Box(0, 1, (MAX_EDGES, 8), np.float32),
        "sizes": gym.spaces.Box(0, max(MAX_EDGES, MAX_NODES), (2,), np.int64),
    })


def circuit_graph(circuit, previous_action=-1):
    """Encode native gates and wire endpoints, with 8 node/8 edge features.

    Nodes: input, output, Rz angle, two PhasedX angles, ZZPhase angle,
    Clifford flag and previous action (0 initially, (action+1)/7 otherwise).
    Angles are half-turns wrapped modulo 4 and divided by 2 into [-1,1).
    Each edge endpoint is one-hot IO/single-qubit/first-2q-port/second-2q-port.
    Reverse edges swap endpoint encodings. Output wiring includes pytket's
    implicit permutation. Capacity overflow raises; it never drops gates.
    """
    nodes, edges, features = [], [], []
    previous = (previous_action + 1) / 7

    def add_node(values):
        """Append one real node, returning its zero-based graph index."""
        nodes.append([*values, previous])
        return len(nodes) - 1

    def connect(source, target):
        """Append both message directions with their port types."""
        src, src_port = source
        dst, dst_port = target
        feature = np.zeros(8, dtype=np.float32)
        feature[src_port] = feature[4 + dst_port] = 1
        edges.extend([(src, dst), (dst, src)])
        features.extend([feature, np.r_[feature[4:], feature[:4]]])

    tails = {q: (add_node([1, 0, 0, 0, 0, 0, 0]), 0) for q in circuit.qubits}
    for command in circuit:
        values = [0.0] * 7
        params = [((float(x) + 2) % 4 - 2) / 2 for x in command.op.params]
        if command.op.type == OpType.Rz:
            values[2] = params[0]
        elif command.op.type == OpType.PhasedX:
            values[3:5] = params
        elif command.op.type == OpType.ZZPhase:
            values[5] = params[0]
        else:
            raise ValueError(f"Graph requires native gates, got {command.op.type}")
        values[6] = float(command.op.is_clifford())
        node = add_node(values)
        for port, qubit in enumerate(command.qubits):
            endpoint = (node, 1 if len(command.qubits) == 1 else 2 + port)
            connect(tails[qubit], endpoint)
            tails[qubit] = endpoint
    outputs = {q: (add_node([0, 1, 0, 0, 0, 0, 0]), 0) for q in circuit.qubits}
    for qubit, destination in circuit.implicit_qubit_permutation().items():
        connect(tails[qubit], outputs[destination])
    if len(nodes) > MAX_NODES or len(edges) > MAX_EDGES:
        raise ValueError(f"Graph exceeds capacity: {len(nodes)} nodes, {len(edges)} edges")
    obs = {"nodes": np.zeros((MAX_NODES, 8), np.float32),
           "edges": np.zeros((2, MAX_EDGES), np.int64),
           "edge_features": np.zeros((MAX_EDGES, 8), np.float32),
           "sizes": np.array([len(nodes), len(edges)], np.int64)}
    obs["nodes"][:len(nodes)] = nodes
    obs["edges"][:, :len(edges)] = np.asarray(edges).T
    obs["edge_features"][:len(edges)] = features
    return obs


class CompilationEnv(gym.Env):
    """Pass-selection episodes with author reward and local finite stopping rules."""

    def __init__(self, circuits, actions, reward_function, training=True, max_steps=8, patience=3):
        """Store reusable inputs; only episode copies are changed by author passes.

        Training applies the paper's .013 penalty to non-stop actions. Evaluation
        omits that penalty. Stop, zero ZZPhase, patience consecutive non-improving
        actions, or max_steps end an episode. Rewards use the initial gate count.
        """
        super().__init__()
        self.circuits, self.actions, self.reward_function = circuits, actions, reward_function
        self.training, self.max_steps, self.patience = training, max_steps, patience
        self.action_space = gym.spaces.Discrete(len(actions))
        self.observation_space = observation_space()

    def reset(self, *, seed=None, options=None):
        """Draw from the training pool, or use an explicit circuit for evaluation."""
        super().reset(seed=seed)
        original = options["circuit"] if options and "circuit" in options else self.circuits[int(self.np_random.integers(len(self.circuits)))]
        self.circuit = original.copy()
        self.initial_count = two_qubit_count(self.circuit)
        self.steps = self.stale = 0
        return circuit_graph(self.circuit), {}

    def step(self, action):
        """Apply one action; return final circuit even when its gate count worsens.

        A zero-count input returns unchanged with zero reward. No best-so-far
        fallback is used, so negative reductions remain visible in results.
        """
        action = int(action)
        before = two_qubit_count(self.circuit)
        if before == 0:
            return circuit_graph(self.circuit), 0.0, True, False, {"stop_reason": "zero_gates"}
        stop = action == len(self.actions) - 1
        self.circuit = self.actions[action].apply(self.circuit)
        after = two_qubit_count(self.circuit)
        reward = self.reward_function(before, after, self.initial_count)
        if self.training and not stop:
            reward -= 0.013
        self.steps += 1
        self.stale = 0 if after < before else self.stale + 1
        reason = ("stop_action" if stop else "zero_gates" if after == 0 else
                  "patience" if self.stale >= self.patience else
                  "step_limit" if self.steps >= self.max_steps else None)
        terminated = reason in ("stop_action", "zero_gates", "patience")
        return circuit_graph(self.circuit, action), float(reward), terminated, reason == "step_limit", {"stop_reason": reason}


class CircuitGINE(BaseFeaturesExtractor):
    """Four residual GINE layers followed by mean pooling over real graph nodes."""

    def __init__(self, observation_space, hidden=128, layers=4):
        """Map 8 node features to hidden dimensions; use PyG's edge-aware GIN."""
        super().__init__(observation_space, features_dim=hidden)
        self.input_projection = nn.Linear(8, hidden)
        self.convolutions = nn.ModuleList([
            GINEConv(nn.Sequential(nn.Linear(hidden, hidden), nn.ReLU(), nn.Linear(hidden, hidden)), edge_dim=8)
            for _ in range(layers)
        ])

    def forward(self, observations):
        """Strip padding before batching, preserving gradients on node features."""
        graphs = []
        for index, sizes in enumerate(observations["sizes"].long()):
            n_nodes, n_edges = sizes.tolist()
            graphs.append(Data(x=observations["nodes"][index, :n_nodes],
                               edge_index=observations["edges"][index, :, :n_edges].long(),
                               edge_attr=observations["edge_features"][index, :n_edges]))
        batch = Batch.from_data_list(graphs)
        hidden = self.input_projection(batch.x)
        for convolution in self.convolutions:
            hidden = hidden + torch.relu(convolution(hidden, batch.edge_index, batch.edge_attr))
        return global_mean_pool(hidden, batch.batch)
