# 纠错与神经解码：代码目录

![纠错与神经解码的计算模块如何从输入得到指标](figures/code-index.svg)

由总仓库 `scripts/render_code_index.py` 生成；不包含第三方源码和测试。

[方向说明](README.md) · [论文清单](PAPERS.md) · [运行记录](RESULTS.md)

## [alphaqubit_data.py](scripts/alphaqubit_data.py)

Read bounded prefixes of DeepMind's public Pauli+ TFRecord shards.

Source: https://storage.googleapis.com/gdm-qec/README (CC-BY 4.0 data).
The download stops after the requested records; it does not fetch the full
multi-GB shard. TensorFlow is unnecessary. Prefixes are NOT random samples.

### `coordinates(distance)`

Author README order, converted from [x,y]/2 to our integer [y,x].

### `masked_crc(data)`



### `read_record(stream)`



### `parse_record(raw)`



### `inspect_arrays(arrays, distance)`

Identify terminal basis from hard parity vs copied off-basis slots.

Never infer a mask separately for each shot: that would depend on the
observed probabilities. Require one geometric mask for the full dataset.
Adjacent logical-line parity must match the intervening final stabilizers.
This determines row/column orientation and checks label order.

### `load_inputs(path)`



### `download_prefix(output, distance, split, count, shard=0)`



### `main()`



## [alphaqubit_model.py](scripts/alphaqubit_model.py)

AlphaQubit 2024 scaling architecture, reconstructed from public Methods.

Source: doi:10.1038/s41586-024-08148-8, supplement algorithms 1--5 and
Extended Data Fig. 8. This is an independent PyTorch implementation, not
author weights/code. Noise generation and full training are separate tasks.
The scaling experiments omit attention bias. See ALPHAQUBIT_COMPARISON.md
for unspecified implementation choices; no claim of numerical equivalence.

### `class ScalingConfig()`



### `class ResidualMLP(nn.Module)`

Two affine maps per residual block; GELU is a local completion choice.

### `ResidualMLP.__init__(self, width, layers, widening=1)`



### `ResidualMLP.forward(self, x)`



### `class StabilizerEmbedder(nn.Module)`



### `StabilizerEmbedder.__init__(self, count, config)`



### `StabilizerEmbedder.forward(self, features, *, final=False, defined=None)`



### `class Layout(nn.Module)`

Explicit [y,x] stabilizer positions on a (distance+1)^2 grid.

### `Layout.__init__(self, distance, coordinates)`



### `Layout.scatter(self, x, padding)`



### `Layout.gather(self, grid)`



### `class Attention(nn.Module)`



### `Attention.__init__(self, config)`



### `Attention.forward(self, x, bias=None)`



### `Attention.forward.split(projection)`



### `class GatedDense(nn.Module)`



### `GatedDense.__init__(self, config)`



### `GatedDense.forward(self, x)`



### `class ScatteringConv(nn.Module)`



### `ScatteringConv.__init__(self, config)`



### `ScatteringConv.forward(self, x, layout)`



### `class SyndromeTransformer(nn.Module)`



### `SyndromeTransformer.__init__(self, config)`



### `SyndromeTransformer.forward(self, x, layout)`



### `class LineReadout(nn.Module)`



### `LineReadout.__init__(self, config, logical_axis)`



### `LineReadout.forward(self, state, layout)`



### `class AlphaQubit(nn.Module)`

Per-stabilizer recurrence with explicit bulk/final input distinction.

Inputs: bulk [B,T,N,F], final [B,N,F], final_defined [N] or [B,N].
Output: logits [B,d]. Preserve the dataset label order and evaluate its
original label zero (public d3 data order is descending y). Intermediate
targets must come from a simulator,
never from future measurements. No fixed duration or round embeddings.

### `AlphaQubit.__init__(self, distance, coordinates, logical_axis='row', config=None)`



### `AlphaQubit.initial_state(self, features)`



### `AlphaQubit.step(self, state, features, *, final=False, defined=None)`



### `AlphaQubit.finish(self, state, final_features, defined)`



### `AlphaQubit.forward(self, bulk, final_features, final_defined)`



### `AlphaQubit.prefixes(self, bulk, final_features, final_defined)`

Fork final branches without feeding them into the bulk recurrence.

final_features [B,T,N,F] must represent independent hypothetical
terminations. Prefix t here follows bulk measurements 0..t inclusive;
the data adapter is responsible for the paper's round convention.
Auxiliary outputs predict the next stabilizer measurements from the
bulk state; caller masks the last step and unavailable targets.

## [alphaqubit_ref.py](scripts/alphaqubit_ref.py)

Historical local attention/GRU draft; NOT the AlphaQubit architecture.

Unrun draft retained for compatibility. The 2024 paper uses per-stabilizer
recurrent state, additive recurrence, spatial convolutions and line readout.
See alphaqubit_model.py for the reconstruction from its public pseudocode.
Random input zeroing below is a local augmentation, not a paper method.

### `class AlphaQubitRefDecoder(nn.Module)`

轮内 Transformer + 跨轮 GRU 的 syndrome 解码器。

输入体积 (batch, 1, rounds, gh, gw) 的二值探测激活；每个 (轮, 探测器
槽位) 是一个 token：token = 空间嵌入[y*gw+x] + 取值嵌入[激活位] +
轮次嵌入[r]。轮内注意力后按槽位求平均得到轮表示，GRU 沿轮轴递推，
末态经 MLP 输出逻辑 observable 翻转的 logit。

### `AlphaQubitRefDecoder.__init__(self, rounds, gh, gw, d_model=64, heads=4, seed=0)`



### `AlphaQubitRefDecoder.forward(self, x)`

把体积映射为 (batch,) 的逻辑翻转 logit。

### `apply_input_masking(volume, generator, mask_probability=0.5, sample_probability=0.8)`

本地随机清零扩增；没有对应原论文方法依据。

对每个训练样本，以 sample_probability 的概率随机把 mask_probability
比例的激活位清零（视为未观察到事件）；其余样本保持原样。返回新张量，
不修改输入。

### `train_ref_decoder(model, volumes, labels, epochs=12, batch=512, lr=0.001, seed=0, masking=True)`

BCE + Adam，支持 input masking；返回每轮末在训练子集上的损失。

数据已在 CPU 上；遮蔽只发生在训练前向，评估与 MWPM 对照用原始数据。

### `ref_logical_error_rate(model, volumes, labels, batch=2048)`

每 shot 逻辑错误率：预测概率过 0.5 与标签比较。

## [analyze_neutral_atom_matching.py](scripts/analyze_neutral_atom_matching.py)

Compare matching graphs on saved ED8a diagnostic shots; no new sampling.

### `sha256(path)`



### `analyze(results, diagnostics)`



### `main()`



## [compare_neutral_atom_rounds.py](scripts/compare_neutral_atom_rounds.py)

Compare existing ED8a counts with explicitly approximate paper figure readings.

No sampling, fitting or changes to the original run. Paper reading ranges are
not statistical intervals; local intervals describe Monte Carlo variation only.

### `compare(metrics, readings)`

Keep endpoint levels and relative decreases; do not equate all curves to 17%.

### `plot(output, metrics, comparisons)`

Plot absolute ratios, with distinct meanings for paper and local whiskers.

### `main()`

Read an existing run and paper readings, write a separate analysis directory.

## [decoder_metrics.py](scripts/decoder_metrics.py)

解码器共用的逻辑错误统计；只合并指标定义，不合并码族或噪声模型。

Stim/PyMatching 与 GraphQEC/BP+OSD 均输出每个 shot 的逻辑 observable。
一个 shot 的任意逻辑位预测错误记为一次块错误，不能与逐位错误率混用。

### `logical_error_counts(predicted, observables)`

比较 (shots, logical_observables) 二值数组，返回错误数及分母。

errors 为应用解码器后任一逻辑位错误的 shot 数；uncorrected 为未做
纠正时任一 observable 翻转的 shot 数。拒绝空数组和隐式广播。

### `wilson(errors, shots)`

返回二项错误率的双侧 Wilson 95% 区间 [lower, upper]。

errors、shots 是整数计数且 0 <= errors <= shots、shots > 0。
适用于独立 shot；零错误也有非零上界，不能据此宣称真实错误率为零。

## [delayed_loss.py](scripts/delayed_loss.py)

Small delayed-herald experiment; see DELAYED_LOSS_PROTOCOL.md for scope.

Stim supplies circuits and exact Pauli error mechanisms; Clifft independently
samples loss. The local decoder sums all three histories, retaining the complete
finite detector record. It is neither Snowflake nor the paper's loss decoder.

### `circuits(loss_round: int) -> tuple[str, stim.Circuit]`

Produce Clifft loss input and its conditional Stim equivalent.

Equivalence is limited to this computational-basis repetition memory. After
loss, remove interactions and replace the final missing readout by a fair
bit. Do not use this rewrite for a general entangled or X/Z circuit.

### `joint_distribution(circuit: stim.Circuit) -> np.ndarray`

Exact P(detector bit string, final logical flip), no training samples.

An independent DEM mechanism toggles a detector/observable XOR mask. Sum
both branches for every mechanism; correlated targets stay in one mask.

### `make_tables(joints: np.ndarray) -> dict`

Marginalize hidden history and all not-yet-received detectors.

### `decision(probability)`

A numerical tie selects zero, including independently built tables.

### `class Stream()`

Detector-only finite stream. No label/history arguments or file access.

### `Stream.__init__(self, tables)`



### `Stream.receive_detectors(self, bits)`



### `Stream.receive_herald(self, value)`



### `Stream.probability(self)`



### `replay(detectors, herald, delay, tables, trace=False)`

Receive events before same-time deadlines; never overwrite a commit.

Times are dimensionless scheduled intervals. All final data are available
at t=4. Delayed messages convey positive AND negative heralds equally.

### `sample(shots, seed, inputs)`

Hidden histories are used only by the physical simulator/evaluator.

### `rate(prediction, truth, mask=None)`



### `paired(before, after, truth)`



### `main()`



## [diagnose_neutral_atom_matching_grid.py](scripts/diagnose_neutral_atom_matching_grid.py)

ED8a matching-graph diagnostic for d5/d7 and d7/d9 at four and twenty rounds.

Reuses the formal circuits and the fixed 50,000-shot diagnostic seed scheme.
Only d=7/9 are sampled here; d=3/5 come from the saved diagnostic arrays, so
the three adjacent-distance ratios can be compared under the same decoder
setting. This is a diagnostic, not a replacement for the formal run.

### `ratio_stats(a, b)`

Adjacent-distance ratio and first-order 95% interval from shot counts.

### `decrease(r4, r20)`



### `main()`



## [graphqec_author_inference.py](scripts/graphqec_author_inference.py)

Run the released BB72 network or author BP+OSD settings on author DEMs.

CPU inference only; reduced shot budgets must not be labelled full reproduction.
The two methods use their respective released syndrome bases, not paired shots.

### `main()`



## [graphqec_compare.py](scripts/graphqec_compare.py)

Recompute released BB72 results without rerunning or overwriting raw counts.

The author's per-round rate uses parity fidelity, not probability of no errors.
Only block-rate intervals are estimated: the 12 bits within a shot correlate.

### `lfr(rate, cycles)`



### `wilson(errors, shots)`



### `main()`



## [graphqec_cpu.py](scripts/graphqec_cpu.py)

Whole-shot CPU inference for GraphQEC's FLA v0.3.0 operations.

Equations follow flash-linear-attention v0.3.0 (17dd566), specifically
fused_recurrent.py, convolution.py and fused_norm_gate.py. This is a slow
PyTorch reference backend, not a replacement architecture or CUDA benchmark.
Copyright (c) 2023-2025 Songlin Yang. MIT; see FLA_LICENSE.txt.

### `unsupported(*args, **kwargs)`



### `class RMSNorm(nn.Module)`



### `RMSNorm.__init__(self, hidden_size, eps=1e-05, **kwargs)`



### `RMSNorm.forward(self, x)`



### `class FusedRMSNormGated(RMSNorm)`



### `FusedRMSNormGated.forward(self, x, g)`



### `class ShortConvolution(nn.Conv1d)`



### `ShortConvolution.__init__(self, hidden_size, kernel_size, bias=False, activation='silu')`



### `ShortConvolution.forward(self, x, cache=None, output_final_state=False, cu_seqlens=None)`



### `recurrent(q, k, v, g, beta, initial_state=None, output_final_state=False, cu_seqlens=None, use_qk_l2norm_in_kernel=False, scale=None)`



### `install()`

Explicit opt-in before importing GraphQEC; never override a loaded FLA.

## [inspect_neutral_atom_rounds.py](scripts/inspect_neutral_atom_rounds.py)

Inspect ED8a intermediates; keep diagnostic shots separate from the old run.

Use stored circuits, independent measurement-record XORs, single DEM faults,
and Stim's native noise generator as cross-checks. No parameter fitting.

### `record_map(circuit)`

Resolve rec[-k] to absolute measurement columns, without a simulator.

### `native_noise_equivalent(d, n)`

Independent noise insertion via Stim's generator.

A Z reset/readout depolarizing channel has effective X error 2p/3.
Remove native H noise and the first data idle to match the stored model.
The final native ancilla reset cannot affect any later observable.

### `fault_arrays(dem)`



### `inspect(circuit, d, n, shots, seed, output)`



### `main()`



## [neural_decoders.py](scripts/neural_decoders.py)

历史小规模神经解码探索，保留旧网络与单处去极化模型供追溯。

这些网络与 arXiv:2605.12046 的作者网络并不同构，不能代替论文结果。
CNN 使用全局平均聚合；量化仅涉及权重，不涉及激活或 QAT。
2026-11-02 修正后续采样的 seed 和逐输出通道量化轴；旧结果不重写。
作者实现的新入口为 run_author_neural.py。

### `make_circuit(distance, rounds, error_rate)`

rotated surface code Z-memory 电路（Stim 生成，SD 去极化噪声）。

### `detector_grid(circuit)`

由探测器坐标构建 (轮次, gh, gw) 网格映射；返回 (coords_map, rounds, gh, gw)。

coords_map: 探测器序号 → (r, y_idx, x_idx)。坐标取自电路的
get_detector_coordinates()，x/y 去重排序后作为网格轴。

### `sample_dataset(circuit, mapping, rounds, gh, gw, shots, seed=None)`

采样并组装 (体积, 标签)。体积形状 (shots, 1, rounds, gh, gw)。

seed 传给 Stim；相同版本、硬件、调用次数和 batch 划分下可重放。
历史运行曾忽略此参数，旧结果仍记录为 OS 熵采样。

### `volume_to_detections(volume, mapping, num_detectors)`

把 (shots,1,rounds,gh,gw) 体积按探测器序号还原为 (shots, num_dets)。

### `mwpm_logical_error_rate(circuit, det_test, obs_test)`

在同一批探测事件上运行 PyMatching MWPM，返回每 shot 预测与 LER。

### `class MLPDecoder(nn.Module)`

结构无关基线：展平 syndrome volume 过全连接（论文式 3）。

### `MLPDecoder.__init__(self, rounds, gh, gw, hidden=(128, 64))`



### `MLPDecoder.forward(self, x)`



### `class DilatedCNN3DDecoder(nn.Module)`

本地两层膨胀 3D 卷积，卷积后进行全局平均聚合。

### `DilatedCNN3DDecoder.__init__(self, channels=16)`



### `DilatedCNN3DDecoder.forward(self, x)`



### `class TDecoder(nn.Module)`

TCN：每轮共享 2D 卷积嵌入 + 轮维 1D 卷积（论文式 5）。

### `TDecoder.__init__(self, channels=16, embedding=8)`



### `TDecoder.forward(self, x)`



### `class TransformerDecoder(nn.Module)`

卷积 tokenizer + 位置编码 + 注意力（论文式 6 的固定窗口版本）。

### `TransformerDecoder.__init__(self, rounds, gh, gw, d_model=32, heads=2)`



### `TransformerDecoder.forward(self, x)`



### `build_decoder(name, rounds, gh, gw, seed=0)`

按名构建四类解码器；输出维度统一为 1（BCE logits）。

### `train_decoder(model, volumes, labels, epochs=12, batch=512, lr=0.001, seed=0)`

BCE + Adam；返回每轮末损失。数据已在 CPU 上。

### `logical_error_rate(model, volumes, labels, batch=2048)`

每 shot 逻辑错误率：预测概率过 0.5 与标签比较。

### `fake_quantize(tensor, bits, channel_axis=0)`

逐输出通道对称权重量化（round-to-nearest），返回 fake-quant 张量。

### `quantize_model_weights(model, bits)`

对全部 Conv/Linear 权重做逐输出通道（axis 0）INT 对称 fake-quant。

## [neutral_atom_decode.py](scripts/neutral_atom_decode.py)

复用 Zenodo 15685795 作者模型，重算四轮存储的解码表格。

不训练、不改模型；MLE 从作者保存的预测读取。模型、预处理、混合权重、
阈值和统计均沿用 SurfaceCodeAnalysis.ipynb cells 13–21。
先按 NEUTRAL_ATOM_DECODING_PROTOCOL.md 准备官方归档，再运行本入口。

### `sha256(path)`

分块记录输入文件身份，避免把大权重同时放入内存。

### `lepr(p, se)`

作者四轮奇偶翻转换算及一阶标准误传播；返回概率/轮。

### `aggregate(groups)`

表格先等权平均错误概率；抑制比另按原 Notebook 先换算象限。

### `main()`

运行十配置全部十模型；保存逐 shot 概率、分组计数与原指标。

## [neutral_atom_decode_cost.py](scripts/neutral_atom_decode_cost.py)

固定作者 checkpoint 前缀，比较 LEPR、热推理耗时与模型存储。

复用 neutral_atom_decode 的作者统计；计时使用 PyTorch 官方 Timer。
每个配置/K/重复单独进程，防止已加载的大集成污染小集成的峰值内存。
MLE 只有缓存分数，因此不提供完整 Hybrid 或 MLE 在线延迟。

### `save(path, value)`

只在本次新目录写结果；拒绝静默输出 NaN/Infinity。

### `ensemble(predictions)`

沿用作者 float64 数组、模型轴几何平均，包括零概率行为。

### `fusion(ml, mle)`

作者 NN:MLE=1:0.4 的加权几何平均，分数已按标签对齐。

### `accuracy(source)`

全部配置重算效果；保留 bare 补充结果及与十模型配对的错例计数。

### `measurement(fn, batch)`

中位数和 IQR 为一次 batch 调用；raw_times 为 number_per_run 次调用的块耗时。

### `benchmark(args)`

工作进程只加载所需 K 个模型；磁盘、加载和输入准备不在热计时区域。

### `benchmark.preprocess(raw)`



### `benchmark.forward_ensemble(x)`



### `main()`



## [neutral_atom_rounds.py](scripts/neutral_atom_rounds.py)

ED Fig. 8a: paper-specified Pauli noise on a reusable rotated CSS circuit.

This generates new simulated shots. It does not reuse experimental predictions
and does not claim to retrain the paper's neural decoder. Boundary conventions,
fixed sampling budget and unavailable author settings are in the protocol.

### `memory_circuit(distance, rounds, probability=0.006)`

Keep Stim's hooks/detectors; add only the noise channels in ED8a.

Initial resets are simultaneous; final measurement replaces ancilla reset.
Thus data idles during the n-1 intermediate resets, not after readout.
DEPOLARIZE1 before Z measurement has flip probability 2p/3, not p.

### `lepr(probability, rounds)`

One logical qubit: invert parity accumulation across n rounds.

### `summarize(errors, shots, rounds)`



### `ratios(records)`

Independent distances; relative changes share the four-round reference.

### `plot(output, records, ratio_rows)`



### `main()`



## [plot_neutral_atom_decoding.py](scripts/plot_neutral_atom_decoding.py)

从已有逐记录输出重画作者归档 Fig. 2d；不重新推理或训练。

直接执行 SurfaceCodeAnalysis.ipynb cells 16/19/21/23，保留原分组、
聚合、标准误及图例。图中 Bare ML/ML w loss 对应 Hybridbare/Hybrid。

### `main()`



## [plot_neutral_atom_loss.py](scripts/plot_neutral_atom_loss.py)

Reuse saved author-model predictions for the archive Fig. 2e loss curves.

### `main()`



## [prepare_neutral_atom_archive.py](scripts/prepare_neutral_atom_archive.py)

展开固定 Zenodo 作者归档并记录源码、数据和权重的 SHA-256。

先下载 DOI 10.5281/zenodo.15685795 的 Zenodo.zip，再传入本脚本。
只取 Python 源码、NPZ、checkpoint 和主 Notebook，不运行归档中的程序。

### `main()`

确认官方 ZIP 身份后展开需要的文件；默认存入忽略跟踪的上游目录。

## [run_adaptive_rl_baseline.py](scripts/run_adaptive_rl_baseline.py)

Stationary MWPM diagnostic for IJCET_17_05_007 Table 1, not CMDA.

Uses published d=3 / three rounds / p=.004 and 10 x 30,000 scored windows.
The exact gate/idle circuit is unpublished: Stim generated noise sites are a
declared reconstruction, not a known match. Do not tune p to match Table 1.

### `main()`



## [run_author_neural.py](scripts/run_author_neural.py)

Run the authors' neural-decoder models with resumable CPU training.

Source: GrahamYan/QEC-neural-decoder-benchmark, commit recorded in run.json.
The epoch loop follows qec_decoder.train, including its incomplete-accumulation
and GNN update conventions. MLP-only microbatches preserve the batch objective;
dropout draws need not match an unsplit execution. Other models are never split.

### `save_json(path, value)`



### `save_checkpoint(path, value)`



### `make_model(q, name, circuit, dem, d, r, ratio)`



### `train_epoch(model, loader, optimizer, schedule, optimizer_step, accumulation=2, microbatch=0, logical_matrix=None)`



### `predict(model, loader, logical_matrix=None)`



### `comparison(pred, baseline, labels)`



### `main()`



## [run_graphqec.py](scripts/run_graphqec.py)

Run GraphQEC's BB code builder and BP+OSD decoder without rewriting either.

### `main()`

调用作者 BB72 电路与 BP+OSD，三个噪声点各 128 shots，统计块错误。

解码器按 p=0.001 固定校准；多逻辑位任一错误算一次块错误，未运行神经解码。

## [run_mwpm.py](scripts/run_mwpm.py)

Stim surface-memory circuits and PyMatching; compare actual logical observables.

### `main()`

用 Stim 生成 d=3/5 的电路级表面码样本，调用 PyMatching 并核对真实逻辑量。

每点 2048 shots、轮数=码距；报告每实验逻辑错误率及 Wilson 95% 区间。

## [run_neural_decoders.py](scripts/run_neural_decoders.py)

历史小网络探索入口；不使用 arXiv:2605.12046 的作者网络或完整噪声。

对 d=3（SD 噪声、轮数=d）在三个训练集规模上训练 MLP/3D-CNN/TCN/
Transformer 四类解码器， held-out 测试集上报告每 shot LER，并以
PyMatching MWPM 在同一测试集对照；对最优的两个架构做 W8/W4 权重量化
（PTQ 侧）记录变化，不能据此判断 W4A4；最后在 d=5 上用
中等规模数据训练 TCN 与 CNN 各一次，检查距离扩展趋势。GNN 与 FPGA
部分不在本轮软件范围。

### `main()`



## [run_qec_rl_steering.py](scripts/run_qec_rl_steering.py)

RL 控制量子纠错的正式对照实验（arXiv:2511.08493 Fig 5a 口径）。

用归入的 qec-rl-lab（third_party，钉版本）组件跑漂移频率对照网格：
周期 {1000, 150, 75}（覆盖论文 ~1/150 epoch 临界频率两侧）、熵 0.01、
seed {17, 29}，共 6 个 1000-epoch 全文预算运行；每个运行按
cumulative.summarize_run 计算归一化改进（采样观测事件相对固定基线与
oracle 的比值）与 LER。输出 runs/ 下为实验室原生记录，metrics.json
为汇总与论文临界频率结论的对照。

须用实验室 venv 解释器运行（依赖 qiskit/torch/numpy2，与本方向 .venv
不兼容）：

third_party/qec-rl-lab/.venv/bin/python scripts/run_qec_rl_steering.py   --output results/qec-rl-steering-20261028/metrics.json

### `run_cell(period, seed)`

单个 (周期, seed) 的全文预算运行 + 汇总；返回 (名称, 汇总)。

### `run_single_cell(period, seed)`

单 cell 模式：独立进程运行（规避 spawn 子进程中 Aer/OMP 崩溃）。

### `collect(output)`

收集 6 个 cell（含随仓冻结运行）的汇总并写出 metrics.json。

### `main()`



## [snowflake_stream.py](scripts/snowflake_stream.py)

复用 localuf 的逐轮 Snowflake 与 FM(UF)，保存主指标、成本和短流输出。

直接调用作者方案的 run；此处只处理参数、随机种子、日志与结果汇总。
运行约定见 SNOWFLAKE_PROTOCOL.md。pilot 用 --groups 100 --seeds 999。

### `write_json(path, value)`

UTF-8 保存结果；同一运行内部仅最终汇总写一次。

### `peak_rss_bytes()`

macOS 的 ru_maxrss 已是 byte；Linux 为 KiB，且均为进程累计峰值。

### `make_decoder(method, d)`

固定论文电路级 balanced 模型和两种方案的窗口。

### `run_one(method, d, p, groups, seed)`

计数包含作者边界处理；不把稳态 groups 误用作完整分母。

### `short_trace(output_dir)`

包住作者 decode，仅记录输入/底层输出；仍由 Frugal.run 推进边界。

短流从首次输入到 2h 清空全部保留。再用同一输入只重放 decoder，
确认导出的修正不依赖模拟器的真实错误或 pairs 统计状态。

### `short_trace.capture(syndrome, **kwargs)`



### `main()`

正式默认预算只在 pilot 后固定；所有种子均汇总，支持保存 pilot。

## [test_graphqec_cpu.py](scripts/test_graphqec_cpu.py)

Numerical and causal checks for the portable inference equations.

### `class CPUOperators(unittest.TestCase)`



### `CPUOperators.test_causal_convolution(self)`



### `CPUOperators.test_norm_gate(self)`



### `CPUOperators.test_recurrence_against_matrix_updates(self)`



## [train_alphaqubit.py](scripts/train_alphaqubit.py)

Bounded AlphaQubit architecture diagnostic on public Pauli+ records.

This is from-scratch training, not the paper's SI1000 pretraining followed by
Pauli+ finetuning. Use full scaling dimensions; select EMA by development BCE.
Test data are opened only after training and selection. Checkpoints include
optimizer, EMA, minibatch permutation and RNG state, allowing exact resumption.

### `save_json(path, value)`



### `save_checkpoint(path, value)`



### `tensors(path)`



### `training_loss(model, data, indices)`



### `error_metrics(errors, count, rounds)`



### `error_metrics.lepr(p)`



### `evaluate(model, data, batch_size)`



### `main()`



### `main.checkpoint(step)`



## [waiting_cost.py](scripts/waiting_cost.py)

复用延迟丢失样本，解析扫描假设下游存储代价；不是新增量子电路。

### `channel(p, loss, hold)`

独立逐间隔通道合成：翻转按奇偶，丢失为吸收事件。

### `risk(error, q, loss)`

返回幸存条件错误与不后选择失败；支持逐 shot 的 0/1 错误。

### `paired_reduction(before, after)`

新通道已边缘化；区间仅描述旧独立 shots 的抽样波动。

### `break_even(a, b)`

累计额外翻转/丢失分别单独存在时的平衡点；不裁掉负点估计。

### `source_data(folder)`

读取已保存的配对预测及精确联合分布，核对与旧统计一致。

### `main()`



### `main.emit(row)`



## [waiting_stability.py](scripts/waiting_stability.py)

Paired finite-sample analysis; fixed design in WAITING_STABILITY_PROTOCOL.md.

### `load_batches(folder, seeds)`



### `summary(a, b)`



### `exact_error_pairs(joints, priors)`

P(error_without, error_with), index = 2*error_without + error_with.

### `repeat_probabilities(n, repair, harm, tail=1e-12)`

Model probability of a positive/zero/negative paired sample difference.

Conditional on D disagreements, repairs are binomial. This sums the
trinomial experiment without claiming it is another set of sampled shots.

### `waiting_grid(a, b, exact_a, exact_b, batches)`



### `main()`
