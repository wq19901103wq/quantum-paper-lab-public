# 编译与调度：代码目录

![编译与调度的计算模块如何从输入得到指标](figures/code-index.svg)

由总仓库 `scripts/render_code_index.py` 生成；不包含第三方源码和测试。

[方向说明](README.md) · [论文清单](PAPERS.md) · [运行记录](RESULTS.md)

## [adaptive_compilation.py](scripts/adaptive_compilation.py)

Local graph observation, Gymnasium task and SB3 feature extractor.

Based on arXiv:2601.21629 §§3.1–3.3. Public author code supplies pass wrappers
and rewards; PPO and GINE use SB3/PyG. Padding, angle scaling, reverse edges,
MLP heads and finite episode limits below are explicit local design choices.

### `load_author(upstream)`

Import the pinned external author checkout without copying its source.

Version/clean-tree handling belongs to the existing experiment runner.
Returns the compiler module, reward callable and beam-search callable.

### `paper_actions(compilers)`

Build six author optimisation wrappers and the explicit stop action.

### `default_compiler(compilers, level)`

Keep author optimisation passes but retain the input wire layout.

Quantinuum 0.58.0 offline lists H2-1 instead of the author's H2-1LE.
Its final FlattenRelabelRegistersPass removes idle wires and renumbers the
rest for QASM export without retaining the original IO map. Skip only that
layout step for exact operator comparisons; all gate optimisations remain.

### `observation_space()`

Fixed storage shapes for SB3; GNN forward removes all padding.

### `circuit_graph(circuit, previous_action=-1)`

Encode native gates and wire endpoints, with 8 node/8 edge features.

Nodes: input, output, Rz angle, two PhasedX angles, ZZPhase angle,
Clifford flag and previous action (0 initially, (action+1)/7 otherwise).
Angles are half-turns wrapped modulo 4 and divided by 2 into [-1,1).
Each edge endpoint is one-hot IO/single-qubit/first-2q-port/second-2q-port.
Reverse edges swap endpoint encodings. Output wiring includes pytket's
implicit permutation. Capacity overflow raises; it never drops gates.

### `circuit_graph.add_node(values)`

Append one real node, returning its zero-based graph index.

### `circuit_graph.connect(source, target)`

Append both message directions with their port types.

### `class CompilationEnv(gym.Env)`

Pass-selection episodes with author reward and local finite stopping rules.

### `CompilationEnv.__init__(self, circuits, actions, reward_function, training=True, max_steps=8, patience=3)`

Store reusable inputs; only episode copies are changed by author passes.

Training applies the paper's .013 penalty to non-stop actions. Evaluation
omits that penalty. Stop, zero ZZPhase, patience consecutive non-improving
actions, or max_steps end an episode. Rewards use the initial gate count.

### `CompilationEnv.reset(self, *, seed=None, options=None)`

Draw from the training pool, or use an explicit circuit for evaluation.

### `CompilationEnv.step(self, action)`

Apply one action; return final circuit even when its gate count worsens.

A zero-count input returns unchanged with zero reward. No best-so-far
fallback is used, so negative reductions remain visible in results.

### `class CircuitGINE(BaseFeaturesExtractor)`

Four residual GINE layers followed by mean pooling over real graph nodes.

### `CircuitGINE.__init__(self, observation_space, hidden=128, layers=4)`

Map 8 node features to hidden dimensions; use PyG's edge-aware GIN.

### `CircuitGINE.forward(self, observations)`

Strip padding before batching, preserving gradients on node features.

## [circuit_tasks.py](scripts/circuit_tasks.py)

Small circuit tasks and shared numerical metrics for compiler comparisons.

The four generators are local examples inspired by arXiv:2601.21629 §3.4;
they are not the authors' unpublished circuit generator or dataset.

### `unitary_error(initial, output)`

Return max entrywise error after aligning global phase of square matrices.

An orthogonal overlap uses phase 1, so a genuinely different circuit returns
a finite error instead of a division by zero. Matrices are never modified.

### `two_qubit_count(circuit)`

Count ZZPhase gates in a circuit already rebased to the native gateset.

### `make_circuit(family, n_qubits, seed, blocks=4)`

Generate an unmeasured unitary circuit using one independent RNG seed.

SU4 blocks use Haar U(4), whose global phase is immaterial. Clifford blocks
contain random H/S/CX gates. Ordered blocks insert C followed by C† between
random two-qubit blocks, deliberately providing removable structure.
IQP uses H layers around commuting diagonal rotations, with inverse pairs.
Angles use pytket's half-turn units. The returned circuit contains no boxes.

### `make_dataset(rebase, counts)`

Return deterministic split records, preserving rebased circuit dictionaries.

counts maps train/validation/test/ood to counts divisible by four. Seeds
occupy disjoint ranges; OOD changes both width (5–6) and blocks (6 vs 4).
Each input is compared with its rebased version before it enters the set.

## [rlions_author_table.py](scripts/rlions_author_table.py)

Recompute the author's QV6 optimality-gap table from released data.

Runs the original entry point unchanged. The local seed makes its randomized
ordering repeatable; these are archived compiler outcomes, not new policy runs.

### `main()`



### `main.capture(frame, *a, **kw)`



## [run_adaptive_compilation.py](scripts/run_adaptive_compilation.py)

Train a small PPO/GINE pass selector and compare it with author compilers.

This is a bounded reference for arXiv:2601.21629, not its full reproduction.
Run through the research repository's run_experiment.py for source versions
and environment records. --smoke is a short direct profiling run.

### `class TrainingProgress(BaseCallback)`

Keep sparse progress snapshots without logging circuits on every step.

### `TrainingProgress.__init__(self)`

Initialise elapsed-time and episode-return accumulation.

### `TrainingProgress._on_step(self)`

Record training rewards for the single CPU environment every 128 steps.

### `compile_policy(model, env, circuit)`

Greedy policy rollout returning final circuit, actions and stopping reason.

### `measure(record, method, compile_function)`

Time compilation, then compute exact semantics and native two-qubit counts.

get_unitary and JSON serialisation are outside compilation time. Zero-count
inputs have a null removal fraction, so they do not change aggregate means.
Every output circuit and negative reduction is retained.

### `summarise(rows)`

Aggregate each split/method equally over circuits; exclude zero denominators.

### `main()`

Create disjoint data, run fixed baselines, train each seed and archive results.

All seeds are reported; validation is diagnostic only and never selects a
seed or checkpoint. OOD changes width and depth together. CPU threading is
fixed at one to avoid small-graph thread overhead and improve repeatability.

## [run_rlions.py](scripts/run_rlions.py)

Run the pinned RLIonS author's environment and compiler component tests.

### `main()`

执行锁定 RLIonS 的五个作者测试文件，从 JUnit XML 统计结果并写指标。

非零测试返回码原样退出；平台为离子阱，不是中性原子编译或训练复现。

## [run_tket.py](scripts/run_tket.py)

Reuse tket passes and check exact circuit semantics up to a global phase.

### `main()`

在 8 个小电路上复用三种 tket pass，去掉全局相位后核对幺正矩阵。

保存输入输出电路、门数、深度与最大误差；不包含训练后的 PPO/GNN 选择器。
