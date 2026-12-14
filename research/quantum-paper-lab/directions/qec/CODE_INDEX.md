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



## [bbpssw.py](scripts/bbpssw.py)

Bennett et al., quant-ph/9511027v2. Basis |source A,B; target A,B>.

### `projector(ket)`



### `werner(f)`



### `apply(u, rho)`



### `twirl(rho)`

Discrete twirl from the 1997 erratum, including off-diagonal inputs.

### `step(rho, modified=False)`



### `entropy(rho)`



### `formation(f)`

Eq. (10): mix eight purifications and trace out Bob for each entropy.

### `optimal(f, modified)`

Maximize the asymptotic yield over integer stopping rounds.

### `simulate(f, method)`



## [bbpssw_compare.py](scripts/bbpssw_compare.py)

Reproduce Bennett et al., quant-ph/9511027v2, Fig. 1 and Eqs. (7)–(10).

### `vertices(path=None)`



### `f_at(x)`



### `yield_at(y)`



### `compare(method, x, y)`



### `compare.intersects(dx, dy)`



### `formula_checks(f)`



### `root(func, target)`



### `frame(rows)`

Post-hoc diagnostics. Never replace the direct comparisons at the frame.

### `summarize(rows, checks)`



### `plot(rows, out)`



### `write_csv(path, rows)`



### `main()`



## [bravyi_haah.py](scripts/bravyi_haah.py)

Single-output error channels and concatenation, arXiv:1209.2426v1 §§V–VIII.

### `class Channel()`

Counts of accepted patterns and the subset with one specified output wrong.

### `Channel.n(self)`



### `Channel.distance(self)`



### `Channel.step(self, p)`



### `Channel.threshold(self)`



### `g_matrix(k)`

Return even checks, odd logical rows of Eqs. (24)–(25) as bit masks.

### `dual_counts(n, spectrum)`

MacWilliams transform via the binary Krawtchouk recurrence, all exact.

### `code_channel(n, checks, logical)`



### `from_projection(k, probabilities)`



### `mek_projection()`

MEK Figs. 3(b), 4(a). Each column is one of 1024 input Y-error strings.

### `mek_projection.gate(matrix, target, control=None, fault=None)`



### `mek_projection.noisy_ch(target, first)`



### `baselines()`



### `protocols(matrix49)`

Build Sec. VIII's 23 channels using only the published code definition.

### `optimize(channels, rounds=5)`

Evaluate every ordered sequence. Keep only previous levels in memory.

## [bravyi_haah_classification.py](scripts/bravyi_haah_classification.py)

Verify arXiv:1209.2426v1 Appendix B (B1) using arXiv:1012.4134v3 Thm 29.

### `matrices(author_file=None)`



### `columns(rows, keep)`



### `shortened_distance(rows, keep)`

Restrict all omitted positions to zero, then drop them. Find B1 up to 3.

### `reduce_word(word, pivots)`



### `small_checks(rows)`

GF(2) echelon basis for the span of dual words of weights 2 and 4.

### `residual_masks(pivots)`



### `classify(author_file=None)`



## [bravyi_haah_compare.py](scripts/bravyi_haah_compare.py)

Compare arXiv:1209.2426v1 Table I, Fig. 3 and Appendix B to simulation.

### `extract(source)`

Keep trailing zeros to recover each individual printing tolerance.

### `channel_checks(channels, spectra)`



### `compare(ref)`



### `plot(points, path)`



### `main()`



## [bravyi_kitaev.py](scripts/bravyi_kitaev.py)

Bravyi–Kitaev §§V–VI. Project every component of the dephased input.

### `tensor(ops)`



### `five_to_one()`

Rows are P(success and decoded T_j | input string), j = 0, 1.

### `fifteen_to_one()`

Project in the computational basis, including every corrected Z syndrome.

### `weight_sums(probabilities)`

Sum over strings of equal input weight, without a second binomial factor.

### `distill(sums, epsilon)`

Return success and conditional output error for a scalar or vector input.

### `threshold(sums)`

Find the interior crossing of the no-distillation line.

## [bravyi_kitaev_compare.py](scripts/bravyi_kitaev_compare.py)

Compare two projected channels with Bravyi & Kitaev v2, Figs. 2–3 and §§V–VI.

### `paper(e)`

Equations (22), (23), (35), (36), independent of the projection code.

### `vertices(eps, style)`

Read the gnuplot moveto followed by relative vectors, without executing EPS.

### `compare(source, curves, output)`

Keep the original EPS coordinates, including both no-distillation lines.

### `analyze(sums)`

Locate the fixed point and measure the first nonzero conditional error term.

### `plot(curves, markers, results, output)`

Use the source figure axes and mark the intersections with the identity line.

### `main()`



## [colmenarez_compare.py](scripts/colmenarez_compare.py)

Read Colmenarez Fig. 5 from two PDFs and compare with fresh Z-state samples.

### `numbers(s)`



### `color(s)`



### `paths(path)`



### `axes(items, final)`



### `locate(scales, x)`



### `journal(path)`



### `preprint(path)`



### `reference(zero, page7)`



### `table1(layout, scheme, d)`



### `compare(points, refs)`



### `write(path, rows)`



### `error_bars(refs)`

Post hoc inference from legible bars only. Never used to set local shots or tolerances.

### `panels(rows)`

Summarize paired directions and ME/UE improvements without treating zero counts as estimates.

### `plot(rows, path)`

Use the same limits for all schemes. Zero counts stay in the table only.

### `main()`



## [colmenarez_diagnose.py](scripts/colmenarez_diagnose.py)

Post hoc checks of the two Fig. 5 discrepancies. Never replace the original samples.

### `audit_bridge(key, c)`



### `operations(c)`



### `audit(data, archive)`



### `extra_x(key, text)`



### `main()`



## [colmenarez_fig5.py](scripts/colmenarez_fig5.py)

Resample Colmenarez et al. Fig. 5 using the published Stim circuits (Zenodo 18014961).

### `inputs(path)`



### `inspect(c, index)`

Count only entangling layers. Check whether moving late reset errors changes the DEM.

### `sample(job)`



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

## [dejmps.py](scripts/dejmps.py)

Ideal two-copy density-matrix purification. Qubit order A0, B0, A1, B1.

### `rotate(rho, unitary)`



### `populations(rho)`



### `purify(control, target)`



### `trajectory(initial, rounds, *, bennett=False)`

Yield Bell populations, conditional acceptance and cumulative pairs per input.

## [dejmps_basin.py](scripts/dejmps_basin.py)

Deutsch et al. (10), conditional Bell populations on the full percentage grid.

### `grid()`



### `step(a, b, c, d)`



### `auxiliary(a, b, *_)`



### `analyze(weights)`



### `boundary(weights)`



### `decimal_hit(q)`



### `first_step_error(weights)`



### `run()`



## [dejmps_compare.py](scripts/dejmps_compare.py)

Compare four-qubit simulations to Deutsch et al., quant-ph/9604039v1.

### `load_objects(source)`

Read the two vector files without executing PostScript.

### `read_surface(objects)`



### `read_surface.height(x, y, u, v)`



### `read_efficiency(objects)`



### `coordinates(source)`

Keep numerical paths, without the source archive or PostScript program.

### `paper(paths)`



### `equations(initial, rounds)`

Independent recursion, Deutsch (7), (10) and Bennett (7).

### `summary(rows, tolerance)`



### `compare(surface, efficiency)`



### `sensitivity()`

Fixed rounds and first crossings are different stopping rules.

### `save_csv(path, rows)`



### `plot(path, fig1, fig2)`



### `main()`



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



## [graphqec_bposd_budget.py](scripts/graphqec_bposd_budget.py)

Re-evaluate archived BB72 BP+OSD points using their published shot counts and rank seeds.

### `main()`



### `main.save(name, obj)`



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



## [lahiri_code_switch.py](scripts/lahiri_code_switch.py)

Exact branch and single-fault simulation of the two code switches in Table III.

### `forward()`



### `reverse()`



### `choi_checks(n, offset, ref)`

CSS checks and logical XX/ZZ to the untouched reference qubit.

### `choi_checks.observable(axis, sites)`



### `prepare(n_input, ref)`



### `class Fault()`



### `single_faults(ops, n_qubits)`



### `inject(sim, paulis)`



### `branches(initial, ops, checks, fault=None)`

Visit every nonzero-probability projective outcome, then apply feedforward.

### `branches.visit(sim, start, record, count)`



### `detector_basis(ideal_records, n_measurements)`

Find independent constant parities; record the expected sign of each.

### `resources(ops, n_data, n_qubits, *, conditional_layers=1, wait_for_measurement=True)`

Pack operations in wire order. Timing controls leave the circuit intact.

### `score(ops, n_input, n_output, output_start, n_data, n_qubits, *, css_hadamard=False)`



### `main()`



## [lahiri_cube_hadamard.py](scripts/lahiri_cube_hadamard.py)

Replay the three cited cube-code gates with the Table II distance-two fault model.

### `choi_checks(encoding, hadamards)`



### `gate_sequence(source, *, use_z_readout=True)`



### `score(ops, encoding, logicals, cube)`



### `score.record(p, flag_flip, kind, weight15)`



### `score.inject(kind, qs)`



### `main()`



## [lahiri_goto_preparation.py](scripts/lahiri_goto_preparation.py)

Score Goto's seven-qubit preparation (Fig. 1c) under Lahiri Table I's model.

### `main()`



## [lahiri_gross.py](scripts/lahiri_gross.py)

Lahiri & Marquardt v2 Table I: [[144,12,12]] gross-code state preparation.

### `bits(row)`



### `block(i, j)`



### `checks()`



### `eliminate(rows)`



### `encoder(xs, zs)`



### `encoder.frame(left)`



### `encoder.couple(rows, ps, leg)`



### `logical_basis(xs, zs)`



### `logical_basis.translate(a, b, shifts, sign)`



### `ideal(ops, xs, zs, lz, target)`



### `ideal.expectation(axis, mask)`



### `fault_groups(ops)`

Reverse propagation. Low 144 bits store data X, high 72 detector flips.

### `fault_groups.axes(q)`



### `higher_orders(events, xs)`

Prove zero only. Never count a relaxed candidate as a physical fault.

### `higher_orders.shorten(s)`



### `higher_orders.visit(flag, s, order)`



### `score()`



## [lahiri_rm_hadamard.py](scripts/lahiri_rm_hadamard.py)

Replay Lahiri and Marquardt v2 Fig. 6, the two-ancilla Reed–Muller Hadamard.

### `circuit()`



## [lahiri_search_figures.py](scripts/lahiri_search_figures.py)

从 arXiv:2611.18504 两版源包重读图 3a 和图 4，不调用模型。

### `figure(archive, name, digest)`

只处理指定的 Matplotlib 单页图，坐标和路径顺序依赖这些文件。

### `paths(stream, style)`

按面板裁剪和线宽选中曲线或矩形，保留路径顶点的原始次序。

### `trajectories(v2, v1)`

按图例和面板顺序解读阶梯，数值仅在原图覆盖的范围内有效。

### `trajectories.value(panel, y)`

按静默数、深度、两项丢弃代价各自的刻度还原读数。

### `trajectories.cost(y)`

将 v1 右图的线性刻度换成一阶代价。

### `tiers(stream)`

从图 4 的分数重算破纪录率，对照柱长。笔记词数的标准差取自误差棒。

### `note_lengths(archive)`

按空白分词，重数图 8 三则笔记的正文，保留项目符号。

## [lahiri_state_preparation.py](scripts/lahiri_state_preparation.py)

Recompute the three named Zen et al. baselines in Lahiri and Marquardt, Table I.

### `target_checks(n, x_sites, z_sites)`



### `elementary_gates(circuit)`



### `score(circuit, n, checks, source, *, full_pauli=False)`



### `score.syndrome(p)`



### `main()`



## [lahiri_surface.py](scripts/lahiri_surface.py)

Lahiri & Marquardt, Table I: native rotated surface-code encoders.

### `layout(d)`

Ancilla -> four corner slots. Keep the unpruned supports for the target.

### `support(corners)`



### `corrections(x)`



### `encoder(d, x, z, method, *, x_order=(1, 0, 3, 2))`



### `ideal(ops, checks, z)`



### `fault_groups(ops, total, units, flags, shift)`

Backpropagate final signatures. Each yield is one physical location.

### `fault_groups.axes(q)`



### `higher_orders(events, shift, light2, units, t)`



### `target(n, x, z)`



### `score(d, method, *, x_order=(1, 0, 3, 2))`



### `depths(ops, n, total)`



### `depths.packed(**timing)`



### `depth_comparison()`



### `local_order_bounds(d, data_h, ancilla_h)`

Lower bounds for one X-check round, even with incompatible local orders.

### `local_order_bounds.pattern(corners, order)`



### `local_order_bounds.cost(left, right)`



### `local_order_bounds.minima(orders)`



## [lahiri_surface_sources.py](scripts/lahiri_surface_sources.py)

Compare the seven Zenodo 18014961 encoders with Lahiri Table I and the archived simulation.

### `preparation(circuit, d, method)`

Read only the clean Z encoders. Check the destructive verification tail before separating it.

### `preparation.qubits(gate)`



### `preparation.parity(gate)`



### `wires(ops)`

Ignore interleavings on disjoint wires, preserving CX direction and local ordering.

### `compare(method, d, archive)`



### `compare.signatures(gates)`



## [lahiri_zen_v2.py](scripts/lahiri_zen_v2.py)

Rescore Zen's PRX Appendix M and S circuits under Lahiri v2 Table I.

### `perfect(upstream)`



### `color()`



## [mek_compare.py](scripts/mek_compare.py)

Meier–Eastin–Knill, arXiv:1204.4221v1, Table I and Figs. 5–7.

### `extract(source)`

Read only numerical path vertices from the standalone v1 plots.

### `powers(counts)`



### `channels()`



### `schedules(ch, p, rounds=5)`



### `frontier(paths, pure=False)`



### `table_rows(paths)`



### `vertices(ch, reference, fig)`



### `steps(paths, reference)`



### `optimal_steps(paths)`

Compare the global lower envelope with the menu used for the mixed curve.

### `plot(output, curves, levels, optimal)`



### `compare(reference, output)`



### `compare.stats(values, limit)`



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

## [read_sivak_fig5.py](scripts/read_sivak_fig5.py)

Extract the vector markers, not simplified polyline paths, in arXiv:2511.08493v4.

### `center(obj)`



### `ler(y)`



### `panel_b(objects)`



### `panel_c(objects)`



### `extract(pdf, out)`



## [read_sivak_s8.py](scripts/read_sivak_s8.py)

Read S8a and S8b from the PNG in https://arxiv.org/src/2511.08493v4.

### `trace(img, panel, name)`



### `entropy_trace(img, output, *, tail=False)`



### `extract(src, output)`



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

RL 控制量子纠错的 Qiskit 漂移对照（固定熵系数）。

按图 S8 预算复用一组历史轨迹，其他五组采用同一损失实现。
用 qec-rl-lab 独立环境运行 --cell PERIOD SEED，最后用 --collect。
--output 指定新目录内的汇总文件，新轨迹放在同级 runs/。
仅汇总探测事件及归一化收益。一个熵系数不能确定图 5a 的临界频率。

### `trajectory(output, period, seed, train=False)`

只读随仓轨迹。新组沿用历史损失，汇总时禁止隐式重训。

### `run_single_cell(output, period, seed)`

在独立进程中运行或复用一组，打印累计收益。

### `collect(output)`

收集 6 个 cell（含随仓冻结运行）的汇总并写出 metrics.json。

### `main()`



## [sivak_archive.py](scripts/sivak_archive.py)

Recompute the bundled S8 trajectory and check the pinned user's project, read-only.

### `load(path)`



### `replay(tmp, directory)`



### `check_grid(tmp)`



### `memory_checks()`



### `rescale(directory, run, metrics, paper_blocks)`

Change only the realized deviations, retaining all pre-update means.

### `compare(directory, output)`



## [sivak_bound.py](scripts/sivak_bound.py)

Bound Fig. 5b d=3 ideal failure for every allowed pair of gate-class rates.

### `signatures(c)`

One row per site, little-endian detector bits followed by one observable.

### `parity(a, b, i, j)`



### `multiplicities(groups, dem, a, b)`

Compare every merged signature with Stim, including the observable flip.

### `sample(group, count, rng, shots=SHOTS)`

Uniform ordered distinct positions, independent uniform nonidentity Paulis.

### `strata(groups, decoder)`



### `weights(sites, lo, hi)`



### `envelope(sizes, rows, a, b)`

Probability bounds for Cartesian products of closed a and b intervals.

### `continuous(sizes, rows, counts, denominator, x500, ref, cells=512)`



### `direct(sizes, rows)`



### `stratum_intervals(rows)`

Simultaneous two-sided 95% limits for the conditional failure rates.

### `compare_intervals(out)`

Include both sampling errors when comparing direct and conditional estimates.

### `axis_checks(out)`

Reuse the strata. Only the horizontal statistic and boundary locations change.

### `run(out)`



## [sivak_channel.py](scripts/sivak_channel.py)

Fig. 5b: cover continuous channel-tagged noise parameters using a d=7 start bound.

### `axis(env, extra)`

Sum each channel's independent contributions to x. Keep fixed support at zero.

### `cover()`



### `load_memory()`



### `sample(block)`



### `interpolation(env, effects, low, high)`



### `run(out, workers)`



## [sivak_cross_panel.py](scripts/sivak_cross_panel.py)

Can one set of integer failures explain both Fig. 5b and the differences in 5c?

### `coordinates(c)`

Recover the 4-decimal translations of the circular markers in the PDF.

### `windows(b, c)`



### `axes(d, rates)`



### `fit_axis(x, y)`

Minimise the largest PDF error with a common scale and offset.

### `resolved(b, c)`



### `candidates(rate, n, method)`



### `three_points(b, c)`

Three uniquely determined differences suffice to test N=500 million.

### `sequence(b, c, n, method, tol)`

Choose one count per epoch, reusing it in both axes and adjacent differences.

### `extended(b, c)`



## [sivak_dispersion.py](scripts/sivak_dispersion.py)

Fig. 5c. Are differences between paired training seeds resolved by the counts?

### `paired(a)`

Average A and B for each of the four independent seeds.

### `speeds(k, n, h, total, d)`

Fit 100γ using all 12 centres. The last axis includes both outside epochs.

### `components(k, n, h, total, d)`

Delta method at fixed centres. Only the ideal count is shared.

### `components.slopes(count, ideal)`

Vary failure counts with the original shot budgets held fixed.

### `redistribute(rng, k, n, draws)`

For each sensitivity and time, condition on total failures across four seeds.

### `conditional(k, n, h, total, d, paper, draws=50000)`

Whole-curve equality within A/B. Condition also on passing the original screen.

### `conditional.stats(a)`

Pearson statistic across both environments and spread of the four paired rates.

### `change(values)`

Percent change from d=13 to d=15 along the final distance axis.

### `omissions(rows)`

Drop both sensitivity runs of one seed at just one of the two distances.

### `contrast_errors(rows)`

Propagate independent distance means into the percent change, by error source.

### `paired_windows(obs, paper, draws=10000)`

Same binomial draws as the endpoint study. Subtract within each draw.

### `plot(rows, omitted, main, path)`

Show measurement and observed spread alongside all eight leave-one-out results.

### `analyze(output, path=ENDPOINTS / 'counts.csv')`

Recompute the paper comparison and its diagnostics from pooled counts.

## [sivak_embedded.py](scripts/sivak_embedded.py)

Project a full d=15 policy's random draws onto translated d=13 channels.

### `source(run)`



### `target(run, root=OUT)`



### `measurement(run, t)`



### `class Embedded(Repeat)`



### `Embedded.__init__(self, d, p, *, run, key, root=OUT)`



### `Embedded.initial_controls(self, key)`



### `Embedded.perturbations(self, seed, width)`



### `train_one(run, *, root)`



### `decode_one(item, *, root)`



## [sivak_embedded_analysis.py](scripts/sivak_embedded_analysis.py)

Compare translated local neighbourhoods separately from whole-memory Fig. 5c.

### `load_counts(root=OUT)`

The two old shared references and all d15 policy counts are reused once.

### `rates(d, root=OUT)`

Require the same training streams, all 500 updates and every late snapshot.

### `expected(d, values, rewards)`

Exact marginal detector probabilities, averaged in each training reward.

### `decay(gap)`

Percent of remaining local excess removed per epoch (not logical gamma).

### `summaries(label, pairs)`



### `summaries.summary(name, v)`



### `local(output, root=OUT)`



### `logical(output, obs)`



### `analyze(output, root=OUT)`



## [sivak_embedded_plot.py](scripts/sivak_embedded_plot.py)

Maps and paired changes for the translated XZZX memories.

### `save(fig, path)`



### `region(channels, path)`

Draw each gate once in native d15 geometry, rotated to put the edges upright.

### `compare(speeds, measurement, path)`



### `compare.changes(metric)`



### `plot(output)`



## [sivak_endpoint.py](scripts/sivak_endpoint.py)

Bound the fraction of optimal suppression at epoch 500 in Sivak Fig. 5b.

### `limits(k, m, n, alpha)`

Upper limits on ideal/final failure odds ratio, final risk and L*/L.

### `compare(source=RUN)`

Keep all seven distances, with separate optimal references for each side.

### `paired_limits(floors, finals)`



## [sivak_endpoints.py](scripts/sivak_endpoints.py)

Remeasure shared ideal controls and high-leverage epochs on frozen policies.

### `plan()`



### `simulate(workers, output=OUTPUT)`



### `main(argv=None)`



## [sivak_endpoints_analysis.py](scripts/sivak_endpoints_analysis.py)

Fig. 5c with shared ideal and frozen-policy endpoint remeasurements.

### `endpoint_panels(original, jobs, folder)`

Count each shared ideal block once, each policy block in its own cell.

### `leverage(original)`

Delta method for the original 12-centre fit, conditional on the ideal.

### `leverage.slopes(counts)`



### `analyze(folder, blocks=OUTPUT / 'blocks')`



## [sivak_exploration.py](scripts/sivak_exploration.py)

Compare all S8a/b settings, reusing the seed-17 primary trajectories.

### `summarize(directory, primary=REFERENCE.parent)`



### `plot(curves, path)`



## [sivak_floor.py](scripts/sivak_floor.py)

Transfer qec-rl-lab's two irreducible rates to the existing Fig. 5b or S8 circuits.

### `optimal_events()`

Expected events per epoch for a perfectly tracked optimum, with no sampling.

### `mechanisms(env, rates, signatures=False)`



### `match(env, base, direction, target)`



### `match.residual(scale)`



### `check_order(env, floor, start)`



### `compare(d, replay=None)`



### `compare.point(label, floor, epoch, factor=1.0, extra=None)`



## [sivak_ideal.py](scripts/sivak_ideal.py)

Sivak Fig. 5b: compare the ideal-control lines at d=3 and d=7 across shared floors.

### `simulate(jobs)`



### `generate(out, workers)`



### `endpoints(sites, t)`



### `ceiling(edges, factor)`

For channel tags every record contributes to exactly one gate class.

### `lower_limits(sites, t, edges, i, j)`

Use per-stratum minimum weights, then a simultaneous one-sided error allowance.

### `lower_limits.minimum(n)`



### `compare(out)`



### `probe(d)`

One post-selection diagnostic. No fitting to the held-out d=5 ordinate.

### `repeat(job)`



### `confirm(out, workers)`



## [sivak_instances.py](scripts/sivak_instances.py)

Fig. 5b: test shared gate noise floors across paired controls and sensitivities.

### `draw(env, r)`



### `baseline(env, row)`



### `axis(env)`

Compress identical powers per channel. A channel never mixes gate arities.

### `axis.mean(rates)`



### `spans(job)`



### `estimates(k, n, ref)`



### `ideal(floors)`



### `select(spans, floors)`



### `sample(jobs)`



### `run(out, workers, probe=False)`



## [sivak_joint.py](scripts/sivak_joint.py)

Test common single-qubit and CZ floors against both Fig. 5b endpoints.

### `class Background(Memory)`

SI1000 at strength p, replacing only active gate rates by the controlled rates.

### `Background.__init__(self, d, controls)`



### `Background.noisy(self, rates)`



### `Background.noisy.replace(c)`



### `setup(d, background=False)`



### `pattern(env, ratio)`



### `ceilings(job)`



### `ranges(job)`



### `measure(job)`



### `run(out, workers, background=False)`



## [sivak_joint_plot.py](scripts/sivak_joint_plot.py)

Plot the observed start rates and the conditional d=3 upper bounds in Fig. 5b.

### `plot(folder)`



## [sivak_locality_speed.py](scripts/sivak_locality_speed.py)

Gate-level diagnostic for Fig. 5c, separate from the logical convergence rate.

### `strata(env)`

Group physical control channels by arity and incident reward multiset.

### `residuals(roots, d)`

Return run × epoch × gate errors above the common p=0 floor.

### `common_weights(groups)`



### `speed(e)`

Percentage of residual physical error removed per epoch, fitted after averaging.

### `analyze(roots, output)`



## [sivak_matched.py](scripts/sivak_matched.py)

Complete the four-key triplet and independently extend each ideal reference.

### `class Matched(Paired)`



### `ideal_plan()`



### `simulate(workers)`



## [sivak_matched_analysis.py](scripts/sivak_matched_analysis.py)

Three matched distances in Fig. 5c, with four independent keys and two Ω draws.

### `matched_panels()`

Original includes *all* previous ideal counts, including the d13,d15 repeat.

### `changes(values)`



### `fit_rows(q, mask, scatter)`



### `ranges(method, noise, samples)`



### `training_bands(pairs, method)`

All 256 means per d. Each ratio uses their full Cartesian product.

### `decoder_bands(method, noise, source, values)`



### `count_rows(data)`



### `analyze(folder)`



### `analyze_panels(folder, data, added, costs, counts)`

Apply identical selection, slopes and resampling to all measurement panels.

## [sivak_matched_plot.py](scripts/sivak_matched_plot.py)

Side-by-side Fig. 5c scatter, Eq. (8) speeds and separate uncertainty sources.

### `plot(folder)`



### `plot.read(name)`



### `plot.value(key, source='all', batch='pooled', method='caption')`



### `plot.span(ax, y, key, batch, noise, color, label)`



## [sivak_onset.py](scripts/sivak_onset.py)

Paired ten-update diagnostic of the initial reward baseline in Fig. 5b.

### `seeds(d, stream, t)`



### `diagnose(job)`



### `diagnose.batch(agent, z_seed, stim_seed)`



### `diagnose.initial()`



## [sivak_paired.py](scripts/sivak_paired.py)

Paired Fig. 5b diagnostics. Keep the data, decoder and DEM accounting distinct.

### `previous(d)`



### `replay_rates(env, extra, ref)`



### `extend_prior(prior, p)`

Add ResonatorIdle to active neighbours of concurrent M or R (SI1000 Table 1).

### `paired(d)`



### `tagged(env, mode)`

Reuse the upstream rate placeholders, including the original REPEAT blocks.

### `records(c)`



### `combined(items)`

Discard source only for the equivalence test, never for the plotted average.

### `verify(c, source, plain)`



### `limits(d)`



### `spans(job)`



### `simulate(job)`



### `run(out, workers, prior=True)`



## [sivak_paired_plot.py](scripts/sivak_paired_plot.py)

比较图 5b 起点和理想控制。两幅图共用同组的噪声参数。

### `style()`



### `plot(folder)`



### `plot_readout(folder)`

同一批样本换算成每周期错误率后，与原图对应点的相对差。

### `plot_instances(folder)`



## [sivak_precision.py](scripts/sivak_precision.py)

Extra, independent whole-memory decoding for the closest local structures in Fig. 5c.

### `plan()`



### `snapshot(d, r, t)`



### `cached(job, folder, source=None)`



### `measure(job, folder, source=None)`



### `simulate(workers)`



## [sivak_precision_analysis.py](scripts/sivak_precision_analysis.py)

Matched-structure Fig. 5c fits from the frozen-policy decoder counts.

### `structural_match(folder)`

Count a reward incident on m gates once, even with repeated reward signatures.

### `previous(early=False)`



### `additional(blocks)`



### `combine(old, new)`



### `counts_table(source, obs)`



### `aligned(obs, paper, scope)`



### `values(q, mask, stride, method)`



### `intervals(obs, paper, scope, draws=10000, seed=20261214)`



### `compare(obs, scope, times, tables)`



### `analyze(folder)`



## [sivak_precision_plot.py](scripts/sivak_precision_plot.py)

Plot Eq. (8) with decoder-only intervals on both sampling grids.

### `plot(folder)`



### `plot.point(scope, metric)`



## [sivak_readout.py](scripts/sivak_readout.py)

Sivak Fig. 5b: test count resolution and reuse the same ten-cycle failures.

### `transform(rate, method, inverse=False)`

L -> f, or f -> L if inverse. Raw is a whole-memory negative control.

### `bounds(rate, method, n)`



### `counts(b, out)`



### `endpoints(joint)`



### `geometry(pdf, b)`

Sensitivity to common offsets: fit tick and marker positions with one slope.

## [sivak_reference.py](scripts/sivak_reference.py)

Repeat only the ideal reference in the four-key Fig. 5c experiment.

### `plan()`



### `simulate(workers)`



## [sivak_reference_analysis.py](scripts/sivak_reference_analysis.py)

Fig. 5c sensitivity to one shared ideal reference per distance, policies held fixed.

### `panels(obs, blocks, distances=DISTANCES, jobs=None, budget=None)`



### `fit_rows(batch, q, mask, scatter, window)`



### `analyze(folder)`



## [sivak_reference_plot.py](scripts/sivak_reference_plot.py)

从相同策略的三组拟合与重采样结果，绘制图 5c 的参照敏感性和合并散点图。

### `plot(folder)`



## [sivak_regions.py](scripts/sivak_regions.py)

Exact translated detector neighbourhoods for static XZZX memory at d=13 and 15.

### `mapping()`

Map physical noise channels by translating (x, y) to (x+2, y).

### `_layers(ideal, pairs, channels)`

Scheduled noisy gates, keyed by qubit. Channel ID specifies both CZ endpoints.

### `_neighbourhoods(ideal, pairs, channels, dx)`

Index rewards in Memory.group order, with all signatures in d=15 coordinates.

### `matched_region()`

Count successive matched update neighbourhoods, starting at every d13 gate.

### `matched_region.neighbourhoods(d, ids, dx)`



### `strict_pairs()`

Return (channel pairs, unique reward pairs) in each circuit's native numbering.

## [sivak_scaling.py](scripts/sivak_scaling.py)

Sivak Fig. 5b,c: Stim circuit checks and separate reanalysis of published points.

### `write_csv(path, rows)`



### `detector_gates(d, ideal, noise)`

Return the gate channels in each detector, counting repeated occurrences.

### `locality(d, basis, ideal, noise)`

Trace the support after each physical gate, checking against a forward DEM.

### `structures()`



### `read(directory, stem)`



### `crossing(b)`



### `fit(x, y, reference)`



### `slopes(c)`



### `speed(b, ref)`



### `compare_axes(b, c)`



### `axis_errors(points)`



### `analyze(folder, source=DATA)`



### `plot(folder, source, results)`



## [sivak_seeds.py](scripts/sivak_seeds.py)

Two additional training keys per distance, crossed with the same two Ω draws.

### `class Paired(Resampled)`



### `train_pair(job, output=OUTPUT, paired=Paired)`



### `plan(distances=DISTANCES, output=OUTPUT)`



### `simulate(workers)`



## [sivak_seeds_analysis.py](scripts/sivak_seeds_analysis.py)

Fig. 5c at d=13 and 15: separate training-key variation from decoder error.

### `observations(distances=D, output=OUTPUT, base=None)`



### `paper_data(distances=D)`



### `aligned(obs, paper, distances=D)`



### `change(a)`



### `estimates(q, mask, method, scatter)`



### `band(method, noise, source, values)`



### `seed_checks(pairs, method)`



### `decoder_checks(obs, paper, scatter, draws=10000, seed=20261214, *, noise='decoder', distances=D, summarizer=band)`

Use identical draws for joint and component checks on the same observations.

### `centre_rows(q, ok, mask, scatter, distances=D)`

Keep the paper's plotted coordinates separate from derivatives of Fig. 5b.

### `fit_rows(q, mask, scatter)`

Compare group means only. Equal seed indices across distances are independent.

### `analyze(folder)`



## [sivak_seeds_local.py](scripts/sivak_seeds_local.py)

Physical-gate diagnostic for four training keys per distance, without logical decoding.

### `sensitivities(d)`



### `residuals(d, runs)`



### `analyze(*, matched=False, output=None)`



## [sivak_seeds_plot.py](scripts/sivak_seeds_plot.py)

Plot training repeats under Eq. (8) separately from the actual Fig. 5c coordinates.

### `plot(folder, batch=None)`



### `plot.value(method, source, key)`



## [sivak_shared.py](scripts/sivak_shared.py)

Sivak Fig. 5b: restrict d=3 ideal errors by the x limits at all distances.

### `multiplicities(env, mode)`

A tag cannot mix one- and two-qubit Paulis. Keep repeats in the denominator.

### `multiplicities.is_single(tag)`



### `coefficients(env, mode)`



### `mean_x(counts, a, b)`



### `worst(mode, axes, upper, tail, edges, paper)`



### `compare(env, mode, axes, sizes, strata, saved, seed)`



### `run(out, paired)`



## [sivak_size.py](scripts/sivak_size.py)

Paired Fig. 5c runs, retaining training streams but resampling gate sensitivities.

### `class Resampled(Repeat)`



### `Resampled.__init__(self, d, p, folder, key, **kwargs)`



### `simulate(workers)`



### `decode_early(workers)`

Use frozen B policies, stopping before the first late measurement.

## [sivak_size_analysis.py](scripts/sivak_size_analysis.py)

Do near-optimum Fig. 5c trends persist across gate sensitivity draws?

### `verify_rates(source, seed, distances=DISTANCES, repeats=(1, 2))`

Check Ω, paired initialization and last policy against the saved rate vectors.

### `paired_observations(*, early=False)`



### `fit(q, mask, method)`

Fit each run separately. Last column is pooled across distances.

### `groups(b)`

Average slopes within each Ω before computing endpoint ratios.

### `effects(values)`



### `summary(b)`



### `select(q, ok, scope)`



### `resample(obs, paper, draws=10000, seed=20261214, *, scope='late')`

Condition on training. One ideal draw per d, including when taking B minus A.

### `compare(q, ok, folder, *, scope='late', times=TIMES)`



### `supplemental(folder)`



### `has_snapshots(root)`



### `analyze(folder)`



## [sivak_size_plot.py](scripts/sivak_size_plot.py)

Compare the Fig. 5c coefficient, endpoint uncertainty and local gate diagnostic.

### `plot(folder=SIZE)`



## [sivak_speed.py](scripts/sivak_speed.py)

Two seeded repeats of the P=30 pilot protocol for Fig. 5c.

### `base_seed(rep, d)`



### `class Repeat(ArityMemory)`

Keep the original noise instance. Never replay another policy's observations.

### `Repeat.__init__(self, d, p, folder, key, **kwargs)`



### `Repeat.initial_baseline(self, agent)`



### `Repeat.measure(self, rates, epoch, seed)`



### `run(job, root=None, *, memory=Repeat)`



### `late_shots(d, t)`



### `reuse_late(rep, d, t)`



### `evaluate(job, root=None, late=False, *, late_offset=40000, window_offset=25000)`



## [sivak_speed_analysis.py](scripts/sivak_speed_analysis.py)

Fig. 5c at fixed P=30. Compare matched epochs across distances and seeds.

### `observations(source, repeats=3, *, late=False, extend=False, paired_offset=None, early_only=False)`

One floor per distance, one count per (replicate, distance, time).

### `reference(epochs=WINDOW)`



### `trajectories(counts, trials, k, n, paper, *, near=False, distances=DS)`

Shape (..., paper and repeats, d, t). Share floor draws across repeats.

### `coordinates(q, axis, stride=10)`



### `slopes(x, y, mask)`

Keep negative velocities. Pool using sums, never average slopes over d.

### `slopes.pooled(a)`



### `contrasts(b)`

Last column is pooled, remaining seven are distances in ascending order.

### `support(x, ok)`

Intersect the trajectory ranges within each draw, preserving the sample mask.

### `comparisons(q, ok, folder, centres=CENTRES, *, by_progress=False)`



### `sampling(obs, paper, folder, draws=10000, seed=20261214, *, near=False, by_progress=False)`

Conditional evaluation noise. Re-select the matched epochs in each draw.

### `progress_bands(q, ok, folder)`

Post hoc balance of two broad intervals. Use all time points in the paper.

### `digitized(common_epochs, folder)`

Direct fit to panel c, without using the inferred conversion from panel b.

### `plot(result, folder)`

Compare at shared epochs only. Plot training variation separately from shot noise.

### `plot_stages(output, *, extend=False)`

Compare caption fits on a common scale, by stage or by matching rule.

### `combine(main, late)`

Use the late counts at both shared epochs. Never duplicate a measurement.

### `compare_progress(source, output, *, extend=False)`



### `analyze(source, folder, *, late=False, near=False, extend=False)`



## [sivak_static.py](scripts/sivak_static.py)

Sivak Fig. 5b,c. Static sparse policy training with finite Stim observations.

### `per_cycle(f)`



### `interval(k, n)`

Wilson limits on memory failure probability, then invert the parity model.

### `class Memory()`



### `Memory.__init__(self, d, p)`



### `Memory.initial_controls(self, key)`



### `Memory.perturbations(self, seed, width)`



### `Memory.noisy(self, rates)`



### `Memory.observe(self, rates, seed)`



### `Memory.batch_rewards(self, candidates, offset)`



### `Memory.initial_baseline(self, agent)`



### `Memory.measure(self, rates, epoch, seed, *, shots=None)`



### `train(job, memory_cls=Memory, *, checkpoint=False, key=None)`



## [sivak_static_analysis.py](scripts/sivak_static_analysis.py)

Compare saved finite-shot training with Sivak Fig. 5b and 5c. No retraining.

### `load(folder, parameters=PARAMETERS)`

Require complete jobs and keep the shared optimal sample only once.

### `first_branch(a)`

Do not extrapolate beyond a turn, a time gap or a low-count sample.

### `intersection(series)`



### `at_target(a, target=TARGET)`



### `cycle_range(row, target)`

Invert the parity model, including the saved per-cycle Wilson bounds.

### `cycle_range.log_parity(p)`



### `scale_range(scan, x, target)`

Invert a monotone fixed-direction scan. Require support for the full band.

### `scale_range.inverse(curve, level)`



### `common_range(rows)`



### `envelope(a, left, right, wide)`

Extrema occur at endpoints or intervening knots, even for noisy curves.

### `transfer_scale(b, actual, limits, folder)`

Apply the scan-derived factor to training. Exclude the reference anchors.

### `compare(runs, floors, scan, folder)`



### `speed_points(a, d, optimum, reciprocal, ok)`

Common 20-epoch centred difference for published and simulated samples.

### `velocities(a, floor, reciprocal)`

No pseudocounts for sparse observations.

### `learning_speed(runs, floors, folder, parameters=PARAMETERS)`



### `decoder_summary(source, runs, floors)`



### `plot_units(folder)`



### `trajectory_panel(ax, b, runs, colors, title)`

Show finite-shot trajectories, breaking at gaps and sparse samples.

### `plot(folder, runs, metrics)`



### `analyze(source, output)`



## [sivak_static_decoder.py](scripts/sivak_static_decoder.py)

Post-hoc Fig. 5b sensitivity to decoding priors and the memory basis.

### `decode(ideal, noise, d, rates, basis, seed, shots)`



### `compare(folder)`



## [sivak_static_scan.py](scripts/sivak_static_scan.py)

Post-hoc check of the starting regime without any policy updates.

### `check_dem(env, initial, training)`

Recompute only x, holding the noisy circuits and their controls fixed.

### `scan(folder, dem_output=None)`



## [sivak_stim.py](scripts/sivak_stim.py)

Sivak et al., Fig. 5a and S8. A Stim reconstruction with one update per batch.

### `dependencies()`



### `odd_probabilities(circuit)`

Each DEM mechanism toggles its detectors. Combine independent flips by parity.

### `class Memory()`



### `Memory.__init__(self, period)`



### `Memory.expected(self, rates)`



### `Memory.noisy(self, rates)`



### `Memory.counts(self, rates, seed)`



### `class Policy()`

Analytic gradients at the sampling policy, SI VIII Eqs. 17–22.

### `Policy.__init__(self, sigma_lr=0.01, mu_lr=0.03, *, gates=N, controls=1, groups=8)`



### `Policy.gradient(self, z, rewards, mask, beta)`



### `Policy.update(self, *args)`



### `train(period, er, output, seed=17, *, sigma_lr=0.01, beta_scale=1, mu_lr=0.03)`



### `diagnose(output, workers=4, settings=DIAGNOSTICS)`

Run additional settings, reusing the primary results at analysis time.

### `repeat_sampling(output, workers=4)`

Repeat only the S8a comparison and the near-zero T=150 middle setting.

### `run_grid(output, workers=4)`



### `improvement(events, key='stochastic')`



### `paper_curves()`



### `trajectory(file)`



### `summarize_repeats(directory, primary=REFERENCE.parent)`

Compare seeds using the original reference and unchanged full-run estimators.

### `within_tolerance(r, target, mae)`



### `collect(directory)`



### `plot(data, refs, curves, path)`



## [sivak_threshold.py](scripts/sivak_threshold.py)

Train the previously measured arity setting. DEM labels never enter the sampler.

### `sampler(d)`



### `sample_chunk(job)`



### `class ArityMemory(Memory)`



### `ArityMemory.__init__(self, d, p, folder, pool=None, workers=1)`



### `ArityMemory.batch_rewards(self, candidates, offset)`



### `ArityMemory.measure(self, rates, epoch, seed)`



### `class PilotMemory(ArityMemory)`

Same physical instance, with an independent pilot estimate of local rewards.

### `PilotMemory.__init__(self, d, p, folder, **kwargs)`



### `PilotMemory.initial_baseline(self, agent)`



### `run(job, pilot=False)`



### `extra_block(job)`



### `measure_window(job)`



## [sivak_threshold_analysis.py](scripts/sivak_threshold_analysis.py)

Compare Fig. 5b,c with the shared two-floor setting. No policy updates.

### `on_axis(a, axis)`



### `estimate(branches)`



### `passages(a, threshold)`

Report sampled transitions through the line, retaining the time order.

### `crossings(runs, paper, folder)`



### `extra_samples(source, original, *, final=False)`

Replace just the two large-distance estimates. Never pool with the first draw.

### `relative(value, ref)`



### `difference(value, ref)`



### `points(runs, floors, paper, folder)`



### `matched_points(local, paper, distances)`

Pair by distance and centre epoch, enforcing the minimum within each distance.

### `same_formula(runs, floors, folder, summaries)`

Compare with Fig. 5b converted using the very same definition, window and distances.

### `reciprocal_terms(k, n, d, reference=None)`

Columns are one optimum and the ordered window. Reuse each draw in all differences.

### `speed_sampling(window, floors, folder, draws=10000, seed=20261214)`



### `speed_sampling.summarize(d, scope, xy, xx, ok, rx, ry)`



### `speed_window(source, folder, runs, floors)`



### `verify_pair(originals, runs, shared, floors, source)`



### `first_time(a)`



### `side_by_side(originals, runs, floors, finals, paper, folder)`



### `effective_cycles(f, target, factor)`

Invert linear (0), at-least-once (1) and odd-parity (2) conversions.

### `endpoint_bands(originals, floors, finals, paper, folder)`

Simultaneous bounds on the shared start, optimum and both endpoints.

### `convergence(runs, floors, folder)`



### `plot(folder, paper, originals, runs, finals)`



### `analyze(source, folder, *, pilot=False)`



## [sivak_windows.py](scripts/sivak_windows.py)

Fig. 5c, d13 to d15. Overlapping windows describe sensitivity, not independent runs.

### `observations(path)`

Use one pooled ideal per distance and the individual shot budget at every epoch.

### `windows(path)`



### `plot(rows, path)`



### `main(argv=None)`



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



## [yan_decoder_tables.py](scripts/yan_decoder_tables.py)

Reproduce the FP32 parameter counts (Table 9) and uniform MWPM column (Table 19).

### `parameter_counts(author)`



### `decode(circuit, matching, shots, seed)`



### `main()`



## [yan_tcn_capacity.py](scripts/yan_tcn_capacity.py)

Measure online FP32 training throughput for the two TCNs in Yan et al., Table 19.

### `contiguous_bn_input(module, inputs)`



### `contiguous_bn_gradient(module, inputs, output)`



### `saved_forward_bytes(model, x, y)`

Count distinct tensor storage kept by autograd through one forward pass.

### `saved_forward_bytes.pack(tensor)`



### `measure(author, device, distance, batch, warmup, updates)`

Time complete AdamW updates including two fresh Stim batches per update.

### `main()`



## [zen_distance5.py](scripts/zen_distance5.py)

Evaluate Zen et al. PRX Fig. 13 on the published Appendix S circuits.

### `ideal_circuit(gates)`



### `zero_state(n, gates)`



### `decoding(n)`

Each Z syndrome gets the logical parity of its lightest X recovery.

### `noise_signatures(n, gates, units, logical_bit)`



### `exact_rates(n, gates, grid, units, lut)`



### `monte_carlo(n, gates, p, lut, seed)`

Independently sample physical wires in Stim and decode their Z readouts.

### `compare(rate, accept, y, ticks)`



### `archive_comparison(upstream, n, gates)`



### `main()`



## [zen_five_connectivity.py](scripts/zen_five_connectivity.py)

Compare the selected five-qubit circuits of Zen et al. Figs. 8 and 21.

### `score(panel, method, index, estimate, se, bounds)`



### `run()`



## [zen_five_verification.py](scripts/zen_five_verification.py)

Replay the five-qubit negative logical-X state in Zen et al., Fig. 6.

### `observables(ops, words, logical='XXXXX')`



### `logical_recovery(checks)`



### `sample(ops, p, checks, recovery, seed)`



### `run()`



## [zen_steane_connectivity.py](scripts/zen_steane_connectivity.py)

Reproduce the published Steane circuits in Zen et al. Figs. 8a,c and 21.

### `nonlocal_gates(pairs, layout)`



### `run()`



## [zen_steane_ordering.py](scripts/zen_steane_ordering.py)

Diagnose the Steane layout ordering in Zen Fig. 21b from the published circuits.

### `mask(error, checks)`

Encode flipped checks in the same bit order as the fault counts.

### `propagated_faults(gates, checks)`

Propagate each possible single gate fault through the remaining gates.

### `counts_by_order(faults)`

Count equiprobable Pauli labels, using 15 labels per faulty gate.

### `pair_counts(gates, faults, failed)`

Split accepted double faults by gate type and individual flag response.

### `decoder_sensitivity(checks, masses, default)`

Vary tied minimum-weight recoveries while preserving single-fault correction.

### `crossing_sign_changes(counts)`

Apply Descartes' rule to the exact conditional-rate difference on 0 < p < 1/3.

### `run(metrics)`

Reconstruct both rates and compare their ordering to the saved simulation and figure.

### `run.rates(key, p)`



### `run.difference(p)`



## [zen_steane_policy_diagnosis.py](scripts/zen_steane_policy_diagnosis.py)

Compare sampled decisions with greedy decisions on the archived Steane search streams.

### `digest(path)`



### `decision(logits, action)`

Use the author's softmax and first-maximum tie rule.

### `recover(run, traces, outdir, env, network, agents)`

Log the original actions and their probabilities without changing the sampled stream.

### `recover.logged_scan(f, init, xs, *args, **kwargs)`



### `recover.logged_scan.logged_step(carry, item)`



### `follow_policy(env, logits_for, step, forced=None)`

Evaluate the archived prefix on the real state, then let the frozen policy act.

### `departures(gates, decisions)`



### `compare_paths(env, follow, replay)`



### `sample_frozen(env, network, params, key, episodes=1024, batch=32)`

Use only the first completed episode from each independent evaluation key.

### `sample_frozen.rollout(episode_key)`



### `sample_frozen.rollout.sample_step(carry, action_key)`



### `evaluate(run, outdir, env, network)`



### `main()`



## [zen_steane_ppo.py](scripts/zen_steane_ppo.py)

Run independent Steane IFT-LSP searches from the pinned rlftqc implementation.

### `fault_table(env)`

Construct exactly the 3 or 15 local Paulis per gate, in upstream order.

### `fault_table.local_paulis(row)`



### `candidate(env, network, params, seed)`



### `steane_flag_score(tableau, faults, slots)`

Count real gate-location faults for the Z target and one Z-readout flag.

### `audit_reward(env)`

Compare the compact CSS test to the upstream Pauli calculation, before training.

### `main()`



## [zen_steane_reward_replay.py](scripts/zen_steane_reward_replay.py)

Trace the archived Steane solution in the released and corrected search environments.

### `trace(gate_names, fix_actions, fix_denominator)`



### `main()`



## [zen_steane_training_traces.py](scripts/zen_steane_training_traces.py)

Replay selected PPO seeds and inspect early training episodes separately from final selection.

### `main()`



### `class main.ActionLog(agents.LogWrapper)`



### `main.ActionLog.step(self, key, state, action, params=None)`



## [zen_steane_verification.py](scripts/zen_steane_verification.py)

Noisy Steane verification on Zen et al. Fig. 6a and its two baselines.

### `gates(ref, method)`



### `decoder(words)`



### `decoder.syndrome(word)`



### `noiseless_checks(ops, words, flagged)`



### `sample(ops, p, flagged, decision, seed)`



### `paper_value(panel, method, index)`



### `compare(estimate, paper, limits)`



### `run()`



## [zen_surface17.py](scripts/zen_surface17.py)

Replay Zen et al. Fig. 9b on the two published grid circuits.

### `observable(word, ancilla=None)`



### `data_masks(words)`



### `decision_table(masks)`

Map every Z-basis data readout to failure after minimum-weight X recovery.

### `circuits(row, p)`



### `check_ideal(ops, mode, words)`



### `joint_probabilities(ops, checks, grid)`



### `exact(ops, checks, grid, recovery)`



### `sample(noisy, decision, mode, seed)`



### `run()`



### `diagnose(metrics)`

Condition on the published acceptance rule. Bound what each decoder can change.

## [zen_table1.py](scripts/zen_table1.py)

Replay PRX Table I and test every single gate fault in its Appendix M circuits.

### `signature(error, checks)`



### `possible_faults(size, sites)`



### `light_signatures(checks, n)`



### `evaluate_axis(operations, code_words, state, axis, css)`



### `wire_order(circuit)`



### `archive_matches(upstream, code, state, method, circuit)`



### `accepted(result)`



### `main()`
