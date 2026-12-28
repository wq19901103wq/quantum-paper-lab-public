# 纠错与神经解码：代码目录

![纠错与神经解码的计算模块如何从输入得到指标](figures/code-index.svg)

由总仓库 `scripts/render_code_index.py` 生成；不包含第三方源码和测试。

[方向说明](README.md) · [论文清单](PAPERS.md) · [运行记录](RESULTS.md)

## [agp_pairs.py](scripts/agp_pairs.py)

AGP v3, Sec. 8.2–8.3. Count fault pairs conditioned on the circuit checks.

### `triangle()`



### `cell(m, a, b, value)`



### `total(m, skip=0)`



### `bad(a, b)`

Both decoded outputs of one CSS component, in propagation order.

### `cnot()`

Integer weights in units of 1/225. Require equal verifier flags on each axis.

### `final_ec()`

Target-order Fig. 13 EC plus final waits. CNOT frame propagated without recovery.

### `final_ec.effect(i, axis, pattern)`



### `cat()`

Fig. 14 as drawn top to bottom; verifier 7, data block 8..14.

### `cat_effects(ops, i)`

Verification bit, parity flip and data errors just before the final T dagger.

### `weight(x, z)`

Distance from identity modulo the X and Z stabilizer supports of Steane.

### `final_pairs()`



### `harmful(x, z)`

Sec. 8.2: allow any extra Z subset on the X support through T dagger.

### `quotient(x)`



### `cat_pairs()`



### `auxiliary()`



### `projection()`

Optional coherent check of the unchanged and two residual X masks, z=0.

### `projection.vector(sign)`



### `projection.overlap(u, v)`



### `thresholds(alpha, dep, beta)`



### `direct_bound(row, p)`

Eqs. (29), (33)-(34), (37), (40) before relaxing the input rate to 1/A'.

### `write(path, rows)`



### `run(output)`



## [agp_threshold.py](scripts/agp_threshold.py)

AGP (arXiv:quant-ph/0504218v3, QIC 6, 2006), Sec. V.C: Steane CNOT 1-exRec malignant pairs.

### `par(x)`



### `syn(m)`



### `build_ops()`

Return the 575 locations of the CNOT 1-exRec as (type, block, qubit, block2, qubit2).

### `build_ops.op(k, a, i, b=None, j=None)`



### `build_ops.trans(a, b)`



### `build_ops.ec(e)`



### `trace(idx, z, f)`



### `trace.read(e)`



### `effects(idx, z)`



### `fails(a, b)`



### `threshold(A, B, C, power=8)`

Eqs. (better-threshold) and Sec. V.C: A', A'' and epsilon_0 = 1/A''.

### `enumerate_adversarial(storage=True)`



### `pauli_options(idx)`

Yield (prob_weight, x_trace, z_trace) for non-identity Pauli faults at a location.

### `output_bad(x1, x2, z1, z2)`



### `enumerate_depolarizing(storage=True)`



### `write_table(path, rows)`



### `run(output)`



### `plot(path)`



## [alpha_prior.py](scripts/alpha_prior.py)

Check two leakage priors against paired observations, independently of the PDF.

### `recover(p)`

Invert the conditional state-1 probability, which does not depend on w2.

### `analyze(src)`



## [alpha_prior_inputs.py](scripts/alpha_prior_inputs.py)

Extract paired stabilizer observations from public Pauli+ d=3 shard prefixes.

### `extract(directory, output)`



## [alpha_readout.py](scripts/alpha_readout.py)

AlphaQubit measurement simulation for Extended Data Fig. 2a (no decoder training).

### `gaussian(x)`



### `analytic(z, state)`



### `density(z, state, n=512)`

Average the Gaussian over the jump time, including survival to readout.

### `density.weighted(i)`



### `posterior(z, prior=PRIOR)`



### `sample(rng, state)`



### `sample.draw()`



### `diagnose(rows)`

Infer leakage odds from plot interiors only. Keep the caption test unchanged.

### `simulate()`



### `main()`



## [alpha_readout_inputs.py](scripts/alpha_readout_inputs.py)

Digitize Nature Extended Data Fig. 2a from PMC11602728.1 via Poppler 26.06.0.

### `vertices(element)`



### `interpolate(points, x)`



### `extract(svg)`



### `extract.z(x)`



### `main()`



## [alpha_readout_plot.py](scripts/alpha_readout_plot.py)

Replot the archived reference, simulation and separate diagnostic.

### `plot(directory)`



## [alpha_simplex.py](scripts/alpha_simplex.py)

Feasible constant-prior polygon for AlphaQubit Extended Data Fig. 2a.

### `gaussian(x)`



### `density(z, state)`

Methods closed form for the three conditional readout densities.

### `clip(poly, line)`

Clip a convex polygon in (w0,w1) by A*w0+B*w1+C >= 0, exactly.

### `halfplane(a)`

Convert sum_i a_i*w_i >= 0 to (A,B,C) on w2 = 1-w0-w1.

### `constraints(rows, dens)`

Build all exact linear half-planes for the 1035 posterior points.

### `feasible_polygon(lines)`



### `coords(poly)`



### `interval(values)`



### `evaluate(rows, dens, weights)`

Exact pass test and floating differences for a fixed prior.

### `simulate()`



### `write_outputs(output, metrics, rows, caption, d1, d1348)`



### `main()`



## [alpha_trajectory.py](scripts/alpha_trajectory.py)

Terminal-label pairing diagnostic, based on the public AlphaQubit_Project implementation.

Run:
  python3 alpha_trajectory.py --outdir /path/to/new-output
Defaults: d=3, rounds=25, p=0,.003,.008, seeds=0,1,42, 4096 shots.
Requires numpy and stim; no network, training, decoder or third-party source.
Only final-round labels are tested. This generic CSS/CX Stim noise model is
neither the paper's full SI1000 implementation nor Pauli+ reproduction.

### `validate(p, seed, shots)`



### `observable_indices(circuit)`

Resolve logical Z record offsets; reject any nonterminal observable.

Use circuit annotations instead of assuming a Stim measurement ordering.
For the fixed d3 memory-Z circuit the sole logical line uses three of the
final nine data measurements. Repeated includes combine by XOR.

### `mismatch_rows(left, right)`

Count shots with any different bit, without broadcasting.

### `run_point(p, seed, shots)`



### `summarize(rows)`



### `main(argv=None)`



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



## [astra_colmenarez_review.py](scripts/astra_colmenarez_review.py)

Offline S4 sensitivity review. Run from directions/qec with --output DIR.

### `geometry(d)`



### `phase_classes(weight)`

Count reduced data Z weights over all CX locations and Pauli faults.

### `exposure(d, rx=1.0, internal_idle=0)`



### `conditional_tail(local_errors, local_n, fig_errors, fig_n)`



### `compare()`



### `interval(row)`



### `intersection(rows)`



### `review()`



### `main(out)`



## [astra_zen_review.py](scripts/astra_zen_review.py)

Independent Fig. 9b review via integer Walsh inversion (Python >=3.10).

### `rate(name, p)`



### `masks(words)`



### `lookup(words)`



### `spectrum(row, words, flag)`



### `distribution(powers, p)`



### `decode(v, lut)`



### `readout(groups, f, lut)`



### `band(q, a)`



### `continuous(groups, lut)`



### `compute()`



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



## [bbpssw_adaptive.py](scripts/bbpssw_adaptive.py)

BBPSSW Fig. 1: unified adaptive sampling and frame clipping (std lib only).

Coarse domain F in [0.51,1] with 25 equally spaced samples, step 49/2400,
using the previously inferred coarse step from E.  One fixed adaptive rule
(midpoint-to-chord error recursion in plot coordinates; a sign-changing
interval is bisected to its first positive midpoint) is applied to all four
curves.  Every finite chord is clipped to the log frame [0,1]x[0,H] and the
clipped chords are kept, including those crossing the frame.  No target
vertex and no per-line parameter is used to build the grid.

### `model_point(f, method)`

Plot-space point (x, y) for the model, or None if the rate is <=0.

### `first_positive(lo, hi, method, depth=0)`

Coarsest dyadic midpoint in (lo,hi) whose model rate is positive.

### `refine_pair(a, b, method, delta, depth=0)`

Adaptive nodes in [a,b]; both endpoints must have finite y.

### `_inside(p)`

Inside the closed log frame; 'cross-boundary' means an endpoint outside.

### `adaptive_fs(method, delta)`

All sample F values for one method under the unified rule.

A sign-changing interval is bisected to its first positive midpoint.
Midpoint-to-chord error recursion applies only to chords whose two
endpoints both lie strictly inside the log frame; chords crossing any
frame edge are kept as the original coarse chord (boundary vertices are
therefore the clipped coarse chords).

### `polyline_nodes(fs, method, delta)`



### `frame_segments(nodes)`



### `curve_y(segments, x)`

Interpolate the polyline at x, clamping into a segment within ROUND.

### `_tight_failures(rows)`

Strict half-last-digit failures under the tightest bound that matters.

### `audit(delta=PRIMARY_DELTA)`



### `main()`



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



## [bbpssw_domain.py](scripts/bbpssw_domain.py)

BBPSSW Fig. 1: unified adaptive sampling with the visible-domain entry rule.

Same coarse domain F in [0.51,1] with 25 equally spaced samples (step 49/2400)
and the same unified midpoint-to-chord error recursion (delta, max depth) as
bbpssw_adaptive.py.  The only new rule: whenever an onset jump from a
non-positive yield to the first positive sample crosses the visible lower
bound of the log frame, the real entry point at rate 10^-3 is located by
bisection in the original rate space and that node (plot y = 0) is inserted
before the first positive sample; the rest is subdivided by the same chord
error.  Every finite chord is clipped to the log frame [0,1]x[0,H].  No
per-method, per-vertex or per-line parameter is used; target vertices are read
only after the polyline has been built.

### `model_point(f, method)`

Plot-space point (x, y) for the model, or None if the rate is <=0.

### `first_positive(lo, hi, method, depth=0)`

Coarsest dyadic midpoint in (lo,hi) whose model rate is positive.

### `visible_entry(lo, hi, method)`

Real F where the rate crosses the visible bound 1e-3, or None.

Bisection in the original yield space; because ordinate(1e-3)=0, the
returned F maps to the log-frame bottom (plot y = 0).

### `build_sequence(method)`

Ordered (F, plot point) samples for one method under the unified rule.

### `refine_seg(a, b, method, delta, depth=0)`

Adaptive (F, plot point) nodes in [a,b]; both endpoints finite.

### `_inside(p)`

Inside the closed log frame; 'cross-boundary' means an endpoint outside.

### `domain_fs(method, delta)`

All adaptive nodes for one method as (F, plot point) pairs.

A sign-changing onset interval that crosses the visible lower bound is
bisected in the rate space to its 12-step rate=1e-3 entry point (plot y=0).
Midpoint-to-chord error recursion applies only to chords whose two
endpoints both lie inside the log frame; chords crossing any frame edge are
kept as the original coarse chord and clipped afterwards.

### `polyline_points(fs)`



### `frame_segments(nodes)`



### `curve_y(segments, x)`

Interpolate the polyline at x, clamping into a segment within ROUND.

### `_tight_failures(rows)`

Strict half-last-digit failures at the fixed diagnostic tolerance.

### `formula_crosscheck()`

Std-lib renewal against the archived formula table (read after build).

### `audit(delta=PRIMARY_DELTA)`



### `main()`



## [bbpssw_domain_check.py](scripts/bbpssw_domain_check.py)

Rebuild Fig. 1 with density matrices and score the original v2 protocol.

### `xy(f, rate)`



### `sample(method)`

Use no paper vertices. Bisect in yield before taking logs at an onset.

### `sample.at(f)`



### `sample.interior(a, b, depth=0)`



### `clip(nodes)`

Clip the monotone paths to the published log frame.

### `distances(point, line)`

Closest axis-only distance, and independently the smallest square radius.

Absolute affine distances change slope at a zero. Their maximum can also
have minima at equal magnitudes. Test all these breakpoints and endpoints.

### `score(paths, points)`



### `summary(rows, checks)`



### `plot(paths, rows, out)`



### `run(out, figure=None)`



### `main()`



## [bbpssw_grid.py](scripts/bbpssw_grid.py)

BBPSSW grid audit (standard library only); continuous verdict unchanged.

### `entropy(p)`



### `step(p, modified)`



### `simulate(f, method)`



### `x_at(f)`



### `f_at(x)`



### `ordinate(value)`



### `load(name)`



### `infer_step(points)`



### `match(x, spacing)`



### `intersect(a, b, bounds)`



### `within(x, y, segments, tol, box=False)`



### `audit()`



### `main()`



## [bbpssw_netqasm.py](scripts/bbpssw_netqasm.py)

Bennett 单轮递推与第三方 NetQASM BBPSSW 归档对照（仅 Python 标准库）。

用法：
    python3 -B scripts/bbpssw_netqasm.py --outdir DIR
    python3 -B scripts/bbpssw_netqasm.py --source total_combined.json --outdir DIR

默认按已提取的充分统计（六档、每档 100 次）计算；--source 从归档顶层数组重算
并与充分统计校对。只做离线对照，不跑新仿真，也不把单轮当作图 1 已经解决。

### `probability(value)`

缺失、非数值、非有限或越界的值一律视为未知。

### `werner_fidelity(lam)`



### `bbpssw_theory(fidelity)`

Bennett et al., quant-ph/9511027v2 单轮；两个相同 Werner 对。

接受结果 00、11 两个平行分支。返回接受概率 p 与成功后单态占比。
p = F² + 2F(1−F)/3 + 5(1−F)²/9，F′ = (F² + (1−F)²/9)/p。

### `dejmps_theory(fidelity)`

Deutsch et al., quant-ph/9604039v1 单轮；对 Werner 输入与 BBPSSW 相同。

### `two_round_werner(fidelity)`

把 BBPSSW 输出继续当作 Werner 再递推一轮，用于区分轮次。

### `wilson(successes, trials)`

双侧 95% 的 Wilson 分数区间，不做连续性修正。

### `build_row(lam, successes, trials, or1_sum, or2_sum, ok_sum, ok_valid, input_checked, input_missing, output_missing)`



### `rows_from_sufficient()`



### `compare_source(data)`



### `assemble_metrics(rows, configurations=None, source_extra=None, crosscheck=None)`



### `main(argv=None)`



## [bbpssw_segments.py](scripts/bbpssw_segments.py)

BBPSSW Fig. 1: distinguish zero yield from the log-frame cutoff.

Use the Bell recursion on the grid inferred from interior abscissae.
Clip finite chords to the frame. A nonpositive rate has no log ordinate,
so start D0 at the model crossing of 10^-3. Report a second reconstruction
using only the spacing from E, without the other curves' interior samples.

### `d0_threshold(target=0.0)`

Solve 1 - S(Werner F) = target on the increasing branch.

### `uniform_grid(method, spacing, parts=256)`

Subdivide every fully visible coarse interval, keeping clipped chords.

### `full_grids(points, spacing)`

Inferred full grid per curve: coarse lattice + that curve's interiors.

### `polyline_nodes(method, fs, d0f)`

Unified node list.  D0 starts at the log-frame cutoff.

### `frame_segments(nodes)`



### `curve_y(segments, x)`



### `border_roots(segments)`



### `audit()`



### `main()`



## [bdsw_alice.py](scripts/bdsw_alice.py)

Exhaustive BDSW bilateral-ancilla amplitude simulation (stdlib only).

### `distance(a, b)`



### `transpose_encode(v)`



### `encode(a, bit)`



### `errors()`



### `pauli_label(label)`



### `fidelity(ks, labels)`



### `evaluate()`



### `run(path)`



## [bdsw_codewords.py](scripts/bdsw_codewords.py)

BDSW v2 Eqs. (79), (89)--(92), using the Fig.18 gate transcription.

Run: python scripts/bdsw_codewords.py (JSON on stdout; no output files).
Qubit 1 is the leftmost bit. U1^T is a transpose, not an adjoint:
reverse the circuit and transpose each local gate. Reference codewords are
used only for comparison, never to construct the circuit output.

### `paper_codewords()`

Normalized Eq.(91), then Eq.(92)'s bit complement; columns v0,v1.

### `local_gate(matrix, qubit)`



### `gate_matrix(gate, rotation_sign=1, z_on_u1=True)`



### `encoding_unitary(rotation_sign=1, z_on_u1=True)`

Actual Fig.18 U1^T, assembled from bdsw_five.GATES.

### `circuit_codewords(ancilla=0, rotation_sign=1, z_on_u1=True)`



### `error_operators()`

No error plus all fifteen single-qubit Pauli errors.

### `correction_conditions(codewords)`

All 16x16 ordered pairs; direct inner products, no syndrome shortcut.

### `compare(actual, reference)`



### `evaluate()`

Return JSON data, including unsuccessful original-condition results.

No training, baseline optimization, sampling, or best-run selection.
Z-on-U1 is explicit because the unilateral side cannot be inferred from
the phase-free Bell-label GATES alone. The other side is diagnostic only.

## [bdsw_coherent.py](scripts/bdsw_coherent.py)

Fixed BDSW recovery of coherent errors; Python standard library only.

### `inner(a, b)`



### `local(v, matrix, q)`



### `mm(a, b)`



### `dag(a)`



### `scaled(a, s)`



### `amplitude_damping(g)`



### `rotation(theta)`



### `twirl(kraus, mode)`



### `tp(kraus)`



### `class Decoder()`



### `Decoder.__init__(self)`



### `Decoder.decode(self, v)`



### `Decoder.trace(self, a, b)`



### `Decoder.channel(self, operations)`



### `summarize(c)`



### `evaluate()`



### `run(output)`



## [bdsw_collisions.py](scripts/bdsw_collisions.py)

Exact finite-block trajectory counts for Bennett et al., Eq. (46).

### `labels(x, m)`



### `step(pairs, mask)`

Parity and packed remaining labels. Empty mask: local discard rule.

### `pack(pairs)`



### `successors(m, d, masks)`

Group all nonempty masks by the surviving XOR difference.

### `simulate(limit)`



### `main()`



## [bdsw_conventions.py](scripts/bdsw_conventions.py)

Enumerate one shared logical Clifford convention for BDSW v2 (stdlib only).

### `cliffords()`



### `transform_axis(axis, c)`



### `apply_axis(action, v)`



### `columns(c)`



### `inverse(axis, c)`



### `relabel(bits, c)`



### `transformed_columns(c, encoded, paper)`



### `evaluate()`



### `run(path)`



## [bdsw_cost.py](scripts/bdsw_cost.py)

Exact five-pair search with split XRx cost; stdlib, single process.

### `exact_split(n=5, bxor_first=False)`



### `evaluate()`



### `comparison(data)`



### `main()`



## [bdsw_direct.py](scripts/bdsw_direct.py)

Exact standard-library density-matrix simulation of BDSW's direct protocol.

### `zero_matrix(n)`



### `input_state(p)`



### `overlaps(rho)`



### `bell_diagonalize(rho)`



### `tensor(a, b)`



### `bit(index, position)`



### `bilateral_cnot(rho)`



### `branches(rho)`



### `trace(matrix)`



### `fidelity_psi_plus(matrix)`



### `fraction_text(value)`



### `as_number(value)`



### `branch_record(matrix)`



### `simulate_point(p)`



### `polynomial(a, b, c)`



### `coefficients(transform)`



### `main()`



## [bdsw_first_hit.py](scripts/bdsw_first_hit.py)

First success vs. selected winner in the BDSW five-pair search.

### `enumerate_paths(prefix=())`



### `selection(trials, target, better)`



### `selection.seen(p)`



### `summarize(header, rows)`



### `main()`



## [bdsw_five.py](scripts/bdsw_five.py)

Exact Bell-label simulation of BDSW Fig.18 and Eqs.(69),(77),(78).

### `bits(value)`



### `string(value)`



### `circuit(value, inverse=False)`



### `affine(value)`



### `affine_inverse(value)`

Solve M x = w+b over GF(2); do not reuse the gate sequence.

### `measurement(value)`



### `references()`



### `verify_source(source)`

Check the original v2 TeX transcription independently of both transformations.

### `single_errors()`



### `recovery_map(transform)`



### `recover(output, lookup)`



### `evaluate()`



### `evaluate.amended(value)`



### `run(output)`



## [bdsw_five_link.py](scripts/bdsw_five_link.py)

Five physical teleportation links joined to the BDSW logical channel (stdlib).

### `dist(a, b)`



### `fe(ks)`



### `teleported_pauli(k, p)`



### `encoded(a, bit)`



### `channel(a, terms)`

Propagate one Kraus operator, adding amplitudes before measuring b.

### `correct(ks, a, table, swap=False)`



### `teleport(ks)`



### `physical()`



### `syndrome(ks)`



### `logical_resource(terms)`



### `paths(name, word, table, predicted)`



### `choi(ks)`



### `controls(terms, table)`



### `evaluate()`



### `run(output)`



## [bdsw_formation.py](scripts/bdsw_formation.py)

Offline BDSW formation calculation, standard library only.

Only Bell-diagonal two-qubit states are accepted by bell_formation.
E_F denotes the single-copy convex roof, not a regularized formation cost.

### `binary_entropy(p)`



### `bell_formation(weights, precision=60)`

Bell spectrum -> Wootters concurrence -> entropy; Decimal arithmetic.

### `target_density()`



### `four_states()`



### `inspect_ensemble(states)`

Equal weights; entropy independently from reduced matrix eigenvalues.

### `archived_states(run)`



### `evaluate(archive=ARCHIVE)`



### `main()`



## [bdsw_frames.py](scripts/bdsw_frames.py)

Signed local Clifford correspondence; exact Python 3.11 standard library.

### `mul(a, b)`



### `group(gs)`



### `axis(ch, word)`



### `transform(w, words, perm, correction='IIIII')`



### `find_mapping()`



### `bits_word(e)`



### `apply(w, v)`



### `local(v, gate, q)`



### `move(v, words, perm, correction)`



### `inner(a, b)`



### `gaussian(z, denominator=1)`



### `syndrome(w, gs)`



### `decoder(gs)`



### `residual(w, gs, lookup)`



### `logical_matrix(w, vectors, norm)`



### `evaluate()`



### `run(output)`



## [bdsw_gates.py](scripts/bdsw_gates.py)

Enumerate BDSW quant-ph/9604024v2, Tables 1 and 2 (EPP30.tex).

Computational order is source A,B; target A,B. No training or fitting.
The supplied tables are the fixed reference, including any discrepancies.

### `_identify(ket, basis)`



### `_summary(rows)`



### `_single(gates, references)`



### `simulate()`

Return all 64 reference comparisons as a JSON-serializable dictionary.

Each table-2 probability is the formal monomial of an independent
Bell-diagonal source and target; no particular distribution is assumed.
P means parallel target Z measurements (outcomes 00 or 11).

## [bdsw_hashing.py](scripts/bdsw_hashing.py)

Bennett-DiVincenzo-Smolin-Wootters (quant-ph/9604024), Figs. 7-9, Tables 1, 2, 4.

Werner-state bilateral-XOR recurrence followed by one-way hashing: net ebit
yield per input pair and the optimal number of recurrence rounds before
switching, checked against (a) the analytic hashing onset F = 0.8107, (b) the
recurrence identities, and (c) the companion BBPSSW archived values for the
standard (twirled, DR) and full-spectrum modified (Bx-rotated, DM) recurrences.

The improved rule (companion bbpssw ROTATIONS[0]) applies the deterministic
bilateral rotation Bx = exp(i(pi/4)(X@I + I@X)) at the end of every full
recurrence round; in the Bell-label order SINGLET, PHIP, PHIM, PSIP this swaps
the PHIP and PSIP labels and fixes SINGLET and PHIM.  The recurrence does NOT
commute with that swap, so faithful multi-round simulation must re-apply it.

The state-vector checks require NumPy. Plotting requires Matplotlib.

Usage:
    python3 bdsw_hashing.py --output /tmp/out/metrics.json
Writes metrics.json, tables.json, comparison CSV files and a plot.

### `werner_bell(f)`

Bell probabilities of an isotropic (Werner) state with singlet fraction f.

### `entropy(p)`



### `d0_formula(f)`

Unclamped direct hashing/breeding net yield D0 = 1 - S(rho_F).

### `hashing_yield(f)`

Clamped hashing yield for a Werner state (0 below the onset).

### `bx_rotate(p)`

Deterministic bilateral Bx rotation at the end of a modified round.

Swaps the PHIP and PSIP labels, fixing SINGLET and PHIM (companion
ROTATIONS[0] = kron(r,r) with r = (I+1j*X)/sqrt(2)).

### `recurrence_full(p, improved=False)`

One bilateral recurrence round on a 4-Bell probability vector.

Returns (acceptance probability, new Bell vector). The pre-rotation vector
is the plain bilateral-XOR map; with improved=True the deterministic Bx is
appended, which is the improved rule used by the 1996 paper's Bell-frame
picture and by the companion BBPSSW 'modified' step.

### `recurrence_standard(p)`

Twirled (standard) round: keep only the new singlet fraction, re-twirl.

### `composite(f, mode='full', max_rounds=64, one_step=False)`

Best net yield over integer stopping rounds, then return (net, rounds).

Direct hashing below threshold gives zero, but extra rounds may
enable hashing. Stop early only if the next round cannot improve the yield.

### `hashing_threshold()`

Bisect the smallest F whose clamped hashing yield is positive.

### `recurrence_identity(f)`

Closed-form standard-round acceptance and new singlet fraction.

### `build_items()`



### `build_items.add(iid, description, paper, calculated, tol=None, reference=None)`



### `build_items.add.norm(v)`



### `comparison_rows()`

Grid of F with both composite curves and the direct hashing yield.

### `write_csv(path, rows)`



### `digest(path, expected)`



### `extract(source)`



### `model(f, label)`



### `werner_example()`

BDSW pp. 10-11, 16, 19-20, 42. Eq. (48) is a bound, not a rate target.

### `werner_example.ensemble(costs, mixture)`



### `compare_anchors(rows)`



### `plot(points, path)`



### `main()`



## [bdsw_logical.py](scripts/bdsw_logical.py)

Fixed printed BDSW inputs through Fig18; standard library only.

### `bob(v)`



### `matrix(columns, s)`



### `distance(a, b)`



### `pack(a)`



### `channel_error(ks)`



### `fe(ks)`



### `branches()`



### `evaluate()`



### `run(output)`



## [bdsw_minimize.py](scripts/bdsw_minimize.py)

Numerical minimization for BDSW (quant-ph/9604024v2) p. 16, W_{5/8}.

The paper reports: "through a numerical minimization technique we found four
pure states, each having only 0.117 ebits of entanglement, that when mixed
with equal probabilities create the W_{5/8} mixed state".

Here W_{5/8} is the Bell-diagonal state with singlet (Psi^-) weight 5/8 and
1/8 in each of the three other Bell states.  This module performs a genuine
numerical optimization of FOUR equal-weight normalized complex pure states:

    minimize   (1/4) sum_i S( tr_B |psi_i><psi_i| )
    subject to (1/4) sum_i |psi_i><psi_i| = W_{5/8},   <psi_i|psi_i> = 1,

with NO use of the known analytic four/eight-state constructions as starting
points and NO use of the paper's 0.117 as a target (it is only compared with
afterwards, against the exact reference E_F(W_{5/8}) = H((4+sqrt(15))/8)).

Coverage claim
--------------
Every equal-weight pure-state ensemble {|psi_i>} with (1/4) sum |psi_i><psi_i|
= W is a 4x4 matrix M = [|psi_1> ... |psi_4>] satisfying M M^+ = 4W and
diag(M^+ M) = 1 (unit columns).  With R = sqrt(4W) (positive definite), the
polar form gives M = R U for a unique unitary U.  The map U -> M parametrizes the set
of ensembles surjectively (up to the four per-column phases, which leave every
projector and hence the cost invariant), and every unitary is exp(K) for an
anti-Hermitian K, i.e. 16 real Lie-algebra coordinates.
Therefore the parametrization covers ALL solutions.

Legacy cross references: `werner_example` in bdsw_hashing.py and
`formation`/`simulate` in bbpssw.py.

Requires: Python 3.11, NumPy 1.26.4, SciPy 1.12.0.

### `_herm_sqrt(rho)`

Hermitian positive-(semi)definite square root.

### `analytic_reference()`

Exact E_F(W_{5/8}) = H((4+sqrt(15))/8) obtained from the concurrence.

Bell-diagonal 2-qubit state: rho~ = rho, R = sqrt(sqrt(rho) rho~ sqrt(rho))
= rho (eigenvalues 5/8, 1/8, 1/8, 1/8), so C = 5/8-3/8 = 1/4, and
E_F = H((1+sqrt(1-C^2))/2) = H((4+sqrt(15))/8).

### `_anti_hermitian(x)`

16 real parameters -> 4x4 anti-Hermitian K.

Block layout: first four entries give the imaginary diagonal; then each
strictly-upper-triangular pair (a, b) gives  K[r,c]=a+ib,  K[c,r]=-a+ib,
so that K^+ = -K exactly.

### `decompose(x)`

Return (M, norms_sq, Phi).

M   = sqrt(4W) exp(K(x)) : 4x4 complex, columns are the unnormalized
      states, exactly M M^+ = 4W for every x.
norms_sq = |column|^2 (4 real).
Phi = normalized columns (unit vectors whenever used for the cost).

### `reduced_entropies(phi)`

Per-column entanglement = S(tr_B |psi><psi|) in bits (Schmidt).

### `objective(x)`



### `constraints_residual(x)`

Independent normalization defects.

g_i = |column_i|^2 - 1 for i = 0,1,2.  The fourth is implied because
sum_i |column_i|^2 = tr(4W) = 4, so g_3 = -(g_0 + g_1 + g_2).  This keeps
the constraint Jacobian full row rank (the full 4-row version is linearly
dependent and can make the SQP subproblem singular).

### `mixing_error(phi)`



### `normalization_error(phi)`



### `generate_starts(seed=SEED, n_starts=N_STARTS)`



### `run_start(x0, max_iter=MAX_ITER)`



### `evaluate(seed=SEED, n_starts=N_STARTS, max_iter=MAX_ITER)`



## [bdsw_optimal_recovery.py](scripts/bdsw_optimal_recovery.py)

Exact Fig. 18 Werner fidelities from the archived Bell-label channel.

### `histogram()`



### `shifted(c)`

Coefficients of (F-q)^k q^(5-k) for k=0,...,5.

### `dominates(a, b)`



### `numerator(c)`

Ascending F powers after multiplication by 3**5.

### `analyze()`



### `main()`



## [bdsw_parity.py](scripts/bdsw_parity.py)

Finite-block complex-amplitude simulation of BDSW Figs. 10 and 11.

### `kron(a, b)`



### `rotation(axis)`



### `apply_gate(state, nqubits, q1, q2, gate)`

Apply a 4x4 gate; q0 is the most significant computational bit.

### `apply_single(state, nqubits, q, gate)`



### `cnot(state, nqubits, control, target)`



### `product_state(labels)`



### `bits_of(value, n=4)`



### `unpack(label)`



### `transformed(labels, mask)`

Apply the paper's pairwise preprocessing and return target index.

### `run_hash_circuit(labels, mask)`



### `measure_pair(state, n, pair)`



### `pure_target_circuit(labels, mask)`



### `overlap_label(state, index, n_pairs)`



### `sparse_amplitudes(state, cutoff=1e-14)`

Keep basis index and both real/imaginary parts, including back-action phase.

### `enumerate_results()`



### `enumerate_results.example(labels)`



### `main()`



## [bdsw_random.py](scripts/bdsw_random.py)

Fixed-6-BXOR random topology search, BDSW quant-ph/9604024v2 pp.57-61.

Five Bell pairs of (phase, amplitude) labels in GF(2)^10; keep pair 1 and
measure the amplitude bit of pairs 2-5 (four syndrome bits).  The gate library
is that of p.58: BXOR(i,j) (source phase ^= target phase, target amplitude ^=
source amplitude), bilateral Ry (swap a pair's two bits), unilateral Z
(p.58 low-bit convention, not physical phase flip) and the composite sigma_x B_x, written XRx (target
amplitude ^= phase).  Eq.(74) is the objective: inputs sharing a measurement
must require the same recovery on the kept pair; all 16 inputs (no error + 15
single-pair errors) must be decidable.  Eq.(75) (all syndromes distinct) is
recorded but not used for selection.  All arithmetic is exact GF(2), no
floating-point tolerance.

This is a LOCAL extension: it fixes exactly 6 BXOR, samples random topologies
from scratch (no known gate order as a start), counts distinct BXOR topologies modulo
the S5 pair relabelings, and completes each topology by exhaustive readout
enumeration: the measured bit of each of the four discarded pairs can be any
of the three nonzero linear combinations of that pair's two output rows, which
is exactly what an appended Ry or XRx realizes ("three-axis enumeration", Z is
a constant flip that cannot change input differences).  It is NOT the original
authors' search and does not replace the archived unconstrained random or
exact searches.  Reference numbers from the archived runs are kept for
comparison.

Python 3 standard library only, offline.  Writes --output metrics.json and a
comparison.csv beside it (LF endings).

### `inputs()`



### `string(values)`



### `apply(x, gate, flip=1)`

Apply one gate to a 10-bit state, or to packed difference columns.

### `differences()`

One packed column per label bit over all C(16,2) input pairs.

### `bad_score(cols, readout=None)`

Eq.(74): input-pairs whose kept-pair difference stays undetected.

### `correctable(cols)`



### `best_readout(cols)`

Smallest bad_score over the 3^4 readout choices; returns (score, combo).

Combo index per measured pair: 0 = phase row, 1 = amplitude row, 2 = XOR;
these are exactly what appended Ry, (nothing) and XRx realize.  Among
score-0 combos the one with the fewest suffix gates is preferred, then the
lexicographically first.

### `suffix_gates(combo)`

Gates appended to a 6-BXOR block that realize a readout combo.

### `replay(gates)`

Per-input replay of Eq.(74)/(75); must agree with the packed check.

### `is_correctable(gates)`



### `canon_topology(topology)`

Canonical label of a 6-BXOR sequence under pair relabelings (S5).

### `canon_circuit(gates)`

Canonical label of a full circuit under pair relabelings (S5).

### `random_topology(rng)`



### `topology_cols(topology)`



### `complete_and_prune(topology, combo)`

6 BXOR + readout suffix, then remove redundant suffix gates.

### `random_fixed_length(rng, length, trials, collect=False)`

Uniform random circuits with exactly 6 BXOR and (length-6) singles.

### `replay_rows(gates, implementation)`



### `evaluate(seed=20261215, greedy_trials=20000, max_suffix=PAIRS - 1, probe_lengths=None, probe_trials=1000)`



### `run(output, **kwargs)`



## [bdsw_recovery.py](scripts/bdsw_recovery.py)

Exact full-input BDSW recovery; Python 3.11 standard library only.

### `word_bits(word)`



### `symp(a, b)`



### `xor(a, b)`



### `span(generators)`



### `weight(bits)`



### `pauli(vector, bits)`



### `dot(a, b)`



### `paper_vectors()`



### `circuit_vectors()`



### `correction_conditions(vectors)`



### `code_comparison()`



### `code_comparison.projection(v)`



### `independent_channel()`



### `independent_channel.syndrome(e)`



### `expanded(coefficients)`



### `evaluate()`



### `evaluate.syndrome(e)`



### `run(output)`



## [bdsw_search.py](scripts/bdsw_search.py)

Finite-block purification, quant-ph/9604024v2 §6.3. Pair numbers start at 1.

### `inputs(n)`



### `apply(x, gate, flip=1, physical_z=False)`

Apply to a single row or to packed input differences (flip=0).

### `differences(n)`



### `correctable(cols)`



### `replay(n, gates, physical_z=False)`



### `monte_carlo(n, trials=8192, limit=256)`



### `space_test(space, n)`

Test all weight-one/two differences directly, without replaying the gates.

### `linear_map(images)`

All XOR combinations, indexed by the subset bit mask.

### `all_spaces(n)`

Count isotropic (n-1)-spaces by successively choosing independent rows.

### `exact(n, bxor_first=False)`

Dijkstra on measurement row spaces, prepending one gate per edge.

With M the measured rows and J swapping the bits in each pair, an
undetected difference is harmless iff it belongs to J span(M): the
free output bits are precisely the unmeasured phases of discarded pairs.
This follows from A^-1 = J A^T J for the symplectic linear circuit A.
Thus a basis change preserves Eq. (74). Input permutations preserve the
test set and conjugate the gate set to itself with the same costs.

### `state_check(gates)`

Five-pair QECC via Fig.16. Propagate both logical amplitudes for each error.

Construct actual complex unitaries, never infer acceptance from Bell bits.
Z means physical Z here (as in Table 1). Keep both recovery conventions.

### `evaluate()`



## [bdsw_sequential.py](scripts/bdsw_sequential.py)

BDSW §6.3 sequential trial search and verification of the first successes.

### `build(exe)`



### `sample(exe, seed, start, n, limit)`



### `check_block(b, seed, start, n, limit)`



### `simulate(folder, workers)`



### `gates_for(seed, trial, limit, depth)`

Independent Python reconstruction of an individual counter stream.

### `compact(b)`



### `archive(folder)`



### `verify(seed, limit, d, c, i)`



### `evaluate(data)`



### `main()`



## [bdsw_sharing.py](scripts/bdsw_sharing.py)

BDSW Fig.12: exact density matrices and finite balanced label ensembles.

### `eye(d)`



### `mix(a, b, q)`



### `tensor(a, b)`



### `trace_out(rho, keep, n)`

Partial trace, ordered keep axes, big-endian computational basis.

### `singlet()`



### `branch(label)`

Actual 8x8 state, including independent maximally mixed vacant qubit.

### `werner(f)`



### `error(a, b)`



### `fidelity(rho)`



### `symmetric_separable()`

Integral |u,u,u><u,u,u| du = symmetric projector / 4.

### `label_sequences(n, balanced)`



### `bell_distribution(n, balanced)`



### `multicopy(n)`



### `metrics()`



### `encode(value)`



### `main()`



## [bdsw_subsystems.py](scripts/bdsw_subsystems.py)

Reduced-state distinguishability of the printed and Fig.18 BDSW codewords.

### `reduced(left, right, subset)`

Trace out all but subset, using leftmost physical qubit as bit 0.

### `maxabs(matrix)`



### `analyze()`



### `run(output)`



## [bdsw_switches.py](scripts/bdsw_switches.py)

Continuous-F optimal DR/DM hashing switch boundaries for BDSW Figs. 7–9.

### `entropy(p)`



### `werner(f)`



### `step(p, method)`



### `yields(f, method)`



### `argmax_earliest(values)`



### `local_stop(values)`



### `bisect_cross(method, left_round, right_round, lo, hi)`



### `bisect_cross.diff(x)`



### `boundaries(method, scan_points=30000)`



### `scan_diagnostics(method, scan_points=30000)`



### `old_grid()`



### `figure_rows()`



### `run(output)`



## [bdsw_symplectic.py](scripts/bdsw_symplectic.py)

GF(2) symplectic diagnosis of the BDSW Fig.18 / Eq.(77),(78) discrepancy.

Reuses the Figure 18 gate sequence, the Eq.(77)/(78) matrix and Table 3 from
bdsw_five.py (no gate search).  An error on a Bell pair is a two-bit label
(phase, amplitude); the five pairs give a ten-bit affine map y = M x + b.
A map induced by a Clifford-type circuit must preserve the per-pair
symplectic form  Lambda = blockdiag([[0,1],[1,0]], ...) on GF(2)^10, i.e.
M^T Lambda M = Lambda.  This script checks that condition, enumerates the
violating column pairs, searches every symplectic coordinate rename, rebuilds
the affine map from Table 3 alone, and enumerates minimum-edit-distance
single- and double-cell flips of the original matrix.  The unmodified
Eq.(77)/(78) matrix is always kept as the control.

Python 3 standard library only, offline.  Output parent directories are
created; records go to --output and comparison.csv beside it (LF endings).

### `symplectic_form()`

Per-pair (phase, amplitude) symplectic form on GF(2)^10.

### `matmul(a, bm)`



### `transpose(a)`



### `is_symplectic(mat, lam)`



### `affine(mat, x, offset)`

Eq.(69) affine map, column-vector label convention, GF(2).

### `measurement(y)`

Four measured amplitude bits (pairs 2-5).

### `single_errors()`



### `recovery_numbers(mat, offset)`



### `recoverable(mat, offset)`



### `table3_inputs()`



### `t3match(mat, offset, cases)`



### `circuit_matrix()`



### `reconstruct_table3()`

Rebuild the affine map from Table 3 alone (no-error + 15 single errors).

### `symplectic_permutations()`

Coordinate renames preserving Lambda: pair permutation x orientation.

### `permutation_matrix(p)`



### `is_permutation_matrix(a)`



### `matrix_inverse(a)`



### `coordinate_rename_search(paper, table3)`

Same-side / domain / codomain renames and conjugation to Table 3.

### `full_1024_check(mat, offset, label)`



### `evaluate()`



### `run(output)`



## [bdsw_twirl.py](scripts/bdsw_twirl.py)

BDSW quant-ph/9604024v2 (EPP30.tex): Bell-basis twirl checks.

Table 4 and Eqs. 99-103 are reproduced numerically in the paper's original
Bell-basis column order

    (Psi-, Phi-, Phi+, Psi+)   =   (SINGLET, PHIM, PHIP, PSIP)

using the Pauli gates and Bell kets from bbpssw.py and pure NumPy.  Pairs are
rotated bilaterally by U x U with U = (I + i sigma)/sqrt(2); the effective
Bell-basis matrix is V^dagger (U x U) V.

Every check returns a JSON-serialisable dict with the common keys

    matched, denominator, max_absolute_error, rows

and `rows` keeps every computed cell, including mismatches.

### `to_bell_basis(op)`



### `_generators()`



### `word_matrix(word)`

Matrix product of a word like 'xxxy' in written (paper) order.

### `twirl(m, words)`

Equal-weight average of U^dagger M U over the given Bell-basis unitaries.

### `werner_form(m)`

Werner projection: keep the singlet, equalise the triplet block by its
trace, and clear every off-diagonal entry.

### `_m(arr)`

Represent complex entries by [real, imaginary] pairs in JSON.

### `_units()`



### `_report(rows)`



### `_check_twirl(words, inputs, projector)`



### `_check_table4()`



### `simulate()`



### `simulate.diag_form(m)`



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



## [cat_axes.py](scripts/cat_axes.py)

All effective single-qubit Clifford axes, retaining all syndrome flags.

Only Python's standard library is used. Axis names are images of X,Y,Z;
the existing cat coordinates index probabilities as I,Z,X,Y (2*x+z).

### `permute(channel, axes)`



### `flags(inner, outer, f, axes)`

Weight classes of inner syndromes, then multisets of outer blocks.

Each class contains C(inner-1,w) distinct retained flags with identical
joint logical masses. Summing their entropy contributions with this
multiplicity does not discard a flag. Outer blocks can be permuted:
reanchoring their reference x only relabels syndrome/logical cosets.

### `rate(inner, outer, f, axes)`



### `mixed_flags(inner, outer, f, fixed_z_blocks)`

All blockwise axes modulo inner X/Y symmetry and outer local S.

A block has just two classes: fix old Z (XYZ), or move it (ZYX).
Permuting blocks makes only their counts relevant. Within each group
compress the retained inner flags into multisets, not averaged channels.

### `mixed_flags.group(size, axis)`



### `mixed_rate(inner, outer, f, fixed_z_blocks)`



### `calculate()`



### `calculate.add(method, axes, metric, value, fidelity=None)`



### `calculate.asymptotic(f)`



### `main()`



## [cat_bezier.py](scripts/cat_bezier.py)

Fixed adjacent-chord-limited Bezier hypothesis, DSS Fig. 8; stdlib only.

### `controls(points)`

Sixth-neighbour tangent, clipped separately to half each adjacent chord.

### `coefficients(control)`



### `nearest(point, curves, tol=1e-11)`

Global segment search; all stationary roots plus segment endpoints.

### `stats(rows, rule)`



### `calculate()`



### `calculate.group(rs)`



### `main()`



## [cat_block_axes.py](scripts/cat_block_axes.py)

Independent blockwise Clifford check by sequential syndrome convolution.

### `classes(m)`



### `canonical(a, b, c, d)`



### `flags(n, axes, f)`



### `convolve(inner, axes)`



### `exact_rate_bounds(n, axes, f)`



### `window(n, axes, paper)`



### `rate(n, axes, f)`



### `bracket(fn)`



### `archive(path)`



### `compare()`



## [cat_capacity.py](scripts/cat_capacity.py)

Exact syndrome-conditioned coherent information for depolarizing cat codes.

The rate calculation does not use the reference values. Rates are
achievable lower bounds, not evaluations of the unknown quantum capacity.

### `entropy(p)`



### `hashing(f)`



### `cat_flags(n, f)`

Return (multiplicity, joint P(s,L)) by syndrome weight.

L is indexed 2*x+z. Choose x_0 as logical X and parity(z) as
logical Z, with syndrome x_i XOR x_0. No decoding/postselection.

### `conditional_information(flags)`



### `single_rate(n, f)`



### `two_flags(inner, outer, f)`

Exact two-level cat, with a Hadamard between the two levels.

Permutations of flagged inner channels leave the outer summed entropy
invariant; multiset weights replace ordered flag tuples exactly. All
inner syndromes remain visible to the outer hashing code.

### `two_rate(inner, outer, f)`



### `threshold(rate)`



### `calculate()`



### `calculate.asymptotic(f)`



### `write_results(output, result)`



### `read(path, sha)`



### `extract(folder)`



### `table(path, rows)`



### `curve_distance(p, x, y, root)`

Project onto the graph in original PS coordinates, including steep segments.

### `curve_distance.distance(px)`



### `figures(vertices, result)`



### `sample_grid(p)`

Hypothesis for Fig. 8 only. The off-frame point is a plotting convention.

### `polyline_distance(x, y, points)`



### `polyline_distance.segment(a, b)`



### `sampling_diagnostic(vertices, rows, strokes, result)`

Compare rendering hypotheses separately from the continuous-curve test.

### `plot(rows, result, path)`



### `main()`



## [cat_caps.py](scripts/cat_caps.py)

Fixed square-cap inverse diagnostic for DSS Fig. 8; Python standard library.

### `inverse(pair)`

Hypothetical square-cap inverse; unresolved short strokes stay unchanged.

### `rectangle(pair)`



### `overlaps(a, b)`

Closed oriented rectangles intersect, including touching boundaries.

### `summary(rows, field)`



### `calculate()`



### `calculate.group(rs)`



### `main()`



## [cat_concatenated.py](scripts/cat_concatenated.py)

Two-layer Fig.7 Pauli propagation and exact integer Walsh probabilities.

Standard library only. No inner conditional channel generates the main result.
Index = (syndrome << 2) | (2*logical_x + logical_z).

### `gates(inner, outer)`

Decode each contiguous inner block, H roots, decode outer roots.
Indices are zero based. Fig.7 descending targets are retained explicitly.

### `propagate(x, z, circuit)`



### `outcome(x, z, inner, outer)`



### `columns(inner, outer)`



### `fwht(values)`

Unnormalized Walsh-Hadamard transform, in place, exact for integers.

### `class Physical()`



### `Physical.__init__(self, inner, outer)`



### `Physical.joint(self, numerator, denominator)`

Return exact integer joint numerators over (3*denominator)**N.

F=numerator/denominator, including arbitrary rationals. The inverse
Walsh division is exact. No clipping, renormalizing or float subtraction.

### `Physical.entropy(self, a, d)`



### `Physical.root(self, bits=36)`

All bisection points are dyadic; final bracket width 2**(-bits).

### `conditional_entropy(values, total)`



### `summary(values, total)`



### `rank(vectors)`



### `map_checks(model)`

Independent encoded observables: inverse circuit stabilizer commutators.

### `ordered_reference(inner, outer, f)`

Existing cat_capacity masses expanded to *ordered* flags, comparison only.

### `compare_existing(model, a, d)`



### `single_network_check()`



### `calculate()`



### `main()`



## [cat_corners.py](scripts/cat_corners.py)

Joint corner-rounding, cap-length and residual diagnostic for Fig. 8.

### `corner_width_bound(corners)`

Upper bound for a rounded observed side, with each corner within .5/axis.

### `classify_length(length)`



### `calculate()`



### `main()`



## [cat_envelope.py](scripts/cat_envelope.py)

Read the fixed CAT figure-8 archive and compare its positive-rate envelope.

### `load_model()`



### `read_csv(name)`



### `ps_coordinates(fidelity, rate)`



### `model_rate(model, method, fidelity)`



### `winner(model, fidelity)`



### `refine_switch(model, left, right, method_left, method_right)`



### `refine_switch.difference(f)`



### `extract_switches(model, figures)`



### `point_distance(point, path)`

Shortest Euclidean distance to the whole printed line, including verticals.

### `observed_envelope(paths)`

Find changes of the top solid path using PS coordinates alone.

### `dash_margin(vertices, paths, switches)`

Min vertical separation from the top solid; never join different dashes.

### `dash_margin.gap(x, y)`



### `compare_switches(model, figures, vertices)`



### `run(output)`



### `main()`



## [cat_erratum.py](scripts/cat_erratum.py)

DSS quant-ph/9706061v3. Distinguish the 1999 correction from endnote [36].

### `bell(p, f, *, old_count=False, old_power=False)`

Multiplicity and Phi+, Phi-, Psi+, Psi- for ONE weight-r syndrome.

### `orbits(p, m)`

Count ordered strings of (inner weight, outer bit) by occupation.

### `double(p, m, f)`



### `rate(p, m, f)`



### `lower(f)`

3 x 5. Ignore outer information on logical phase and all X/Z correlation.

### `roots()`



### `roots.limit(f)`



### `normalization()`



### `chart(vertices)`



### `run(output)`



## [cat_flags_loss.py](scripts/cat_flags_loss.py)

Fixed-coordinate inner flag loss; Python 3.11 standard library only.

### `partitions(n)`

Canonical restricted-growth enumeration, with no label duplicates.

### `partitions.visit(labels)`



### `validate(n, groups)`



### `group_name(groups)`



### `refines(fine, coarse)`



### `grouped_channels(n, f, groups)`



### `flags(n, m, f, groups)`



### `rate(n, m, f, groups)`



### `calculate()`



### `main()`



## [cat_flatten.py](scripts/cat_flatten.py)

Recursive-flatten + integer-round + arc-length-dash rendering for DSS v3 Fig. 8.

Recomputes the physical rates through ``cat_capacity.single_rate`` and compares the
archived 1259 figure vertices against (a) the archived physical rate baseline, (b) a
recursively flattened Bezier polyline rounded to integer PS units, and (c) for the
even (dashed) curves, an arc-length dash rendering of the rounded polyline.

The flattening tolerance and depth are inferred from the four SOLID curves only;
the dashed curves are held out.  Dash pitch/length are measured diagnostics used
for the supplementary dash-rendered column.  One fixed rule for all seven curves;
no per-line tuning. The dash diagnostics are in-sample.

stdlib-only; run:  python3 -B scripts/cat_flatten.py --output DIR/metrics.json

### `split(ctrl, t=0.5)`

De Casteljau split of a four-point control polygon at t.

### `flatness(ctrl, eps)`

Max distance of the two control points to the chord P0-P3, <= eps.

### `_leaves(ctrl, eps, depth)`



### `_leaves.rec(c, d)`



### `flatten_curve(p, eps, depth, integer=False)`

Flatten curve p to a polyline; optionally round to integer PS units.

### `cumulative(points)`



### `_pos(points, s, idx, arc)`



### `dash_segments(points, dash, pitch, phase=0.0)`

Chords covered by pen-down intervals of the arc-length dash pattern.

### `dist_to_spans(x, y, spans)`



### `_refine(pt, curves, seg)`



### `_refine.dist(t)`



### `length(cs, t, steps=140)`

Integrate |B'(u)| from 0 to t, with coefficients in ascending order.

### `segment_prefix(curves)`



### `dash_arc_stats(p, vertices)`

Per-dash (line, lead_arc, arc_length) along the continuous Bezier.

### `load_vertices()`



### `rows_for(rows, p)`



### `infer_flatten_params(vertices)`

Choose (eps, depth) on the four SOLID curves only; dashed held out.

### `summarize(rs, field)`



### `calculate()`



### `calculate.group(rs)`



### `main()`



## [cat_interpolation.py](scripts/cat_interpolation.py)

Fixed PCHIP rendering diagnostic for DSS v3 Fig. 8; Python 3.11 stdlib.

### `evaluate(c, t)`



### `roots(c, tol)`

Isolate every real root on [0,1] using derivative partitions.

### `pchip(points)`

Weighted harmonic interior slopes; shape-preserving endpoint slopes.

### `pchip.endpoint(h0, h1, d0, d1)`



### `distance(x, y, segments, tol=1e-11)`



### `plot_points(p)`



### `summarize(rows)`



### `calculate()`



### `main()`



## [cat_monte_carlo.py](scripts/cat_monte_carlo.py)

Uniform random [[n,1]] stabilizers for the search in quant-ph/9706061v3 p. 20.

Encode each generator as X in the low n bits and Z in the next n bits.
The author sample count and seed are unknown. See cat_search for the local run.

### `_symp(a: int, b: int, n: int) -> int`

Binary symplectic inner product ``<a, b>`` over GF(2).

### `sample_checks(n: int, rng: random.Random) -> tuple[int, ...]`

Draw one uniform random (n-1)-dimensional isotropic subspace of GF(2)^(2n).

With rank r there are 2**(2*n-r) - 2**r admissible extensions.
This depends only on r, so the ordered bases are uniform. Each
isotropic space has the same number of such bases.

### `counts(n: int, checks: tuple[int, ...]) -> np.ndarray`

Joint syndrome / logical-coset / Pauli-weight histogram for an [[n,1]] code.

Within each syndrome use its first error as origin. The four cosets
of the stabilizer in its normalizer are in arbitrary order.

## [cat_network.py](scripts/cat_network.py)

Figure 7 cat circuit: sparse complex amplitudes, independent of cat_flags.

### `cnot(state, control, target)`

Basis index bit 0 is reference; physical bits are 1,...,p.

### `network(state, p)`



### `initial(p)`



### `pauli(state, position, operator)`



### `evolve(error)`

Encode Bell+zero ancillas, apply actual Pauli matrices, decode.

### `project(state, p)`

Joint Bell/ancilla projective amplitudes, no label rule used.

### `predicted(error)`

Independent Pauli conjugation rule, used only for comparison.

### `profile(p)`

Weight coefficients come from measured amplitudes, not predicted labels.

### `distribution(counts, f)`



### `equations(p, f)`

Equivalent joint form of Eqs.36-39; each individual syndrome, no binomial.

### `entropy(probabilities)`



### `qss(joint)`



### `rate(counts, f)`



### `root(function)`



### `calculate()`



### `write(output, result)`



### `main()`



## [cat_outer_flag.py](scripts/cat_outer_flag.py)

Outer-syndrome erasure diagnostics for the two-level cat code.

### `merged_flags(inner, outer, f, sort_by_weight)`

Return joint masses after erasing the final outer syndrome bit.

### `rate(inner, outer, f, sort_by_weight)`



### `calculate()`



### `main()`



## [cat_outer_parity.py](scripts/cat_outer_parity.py)

Enumerate all one-dimensional linear erasures of outer cat syndromes.

### `vectors(width)`

All nonzero vectors in GF(2)^width, with leftmost bit first.

### `_complete_bins(inner, outer, f, sort_by_weight, vector=None)`

Joint logical masses indexed by the complete outer syndrome.

### `_coset_key(vector, syndrome)`

Canonical representative of {s, s xor v}; preserve the quotient flag.

### `_rate(inner, outer, vector, sort_by_weight, f)`



### `_root(inner, outer, vector, sort_by_weight, iterations)`



### `calculate()`



### `_summary(rows)`



### `_shared_vectors(rows)`



### `main()`



## [cat_physical_counts.py](scripts/cat_physical_counts.py)

Physical weight enumerators for the XX-inner, ZZ-outer cat code.

No decoder or syndrome is discarded.  For q=(1-F)/3, the joint
probability is sum_w counts[s,l,w] F**(n-w) q**w.  Logical labels are
commutation labels relative to fixed physical logical operators; changing
the syndrome representative only permutes the four labels within s.

### `pauli_sources(inner, outer)`

Return JSON-serializable physical generators (qubits block-major).

Stabilizer order defines syndrome bits, least significant first.
Logical labels 0,1,2,3 denote I,X,Z,Y: bit 0 is anticommutation
with logical Z, bit 1 with logical X. Phases are immaterial.
Source: quant-ph/9706061v3 p19 (XX inner, ordinary ZZ next level).

### `pauli_sources.word(letter, positions)`



### `counts(inner, outer)`

Return exact int64 counts[s, logical, weight], for n <= 15.

Convolve the four physical Pauli choices at each site by xor of their
commutation signatures.  At most 4**15 errors occur, safely in int64.

## [cat_registration.py](scripts/cat_registration.py)

Uniform-coordinate registration of DSS Fig. 8; Python 3.11 stdlib.

### `split(c)`



### `split.mid(u, v)`



### `segment_distance(point, a, b)`



### `box_distance(point, control)`



### `distance_bounds(point, curves, eps=EPS)`

Convex-hull box lower bounds; curve endpoints give upper bounds.

Adaptive subdivision covers every parameter interval, including loops.
GUARD is an explicit floating-point cushion, not interval arithmetic.

### `search(evaluate, budget=BUDGET, gap=GAP)`

Best-first Lipschitz subdivision of the entire closed offset square.

evaluate(center, radius) returns bounds on the full point maximum there.
Pruned boxes have lower bound >= incumbent and need no further work.

### `search.visit(box, inherited)`



### `calculate()`



### `calculate.evaluate(offset, radius)`



### `main()`



## [cat_search.py](scripts/cat_search.py)

Search [[n,1]] stabilizers on an i.i.d. depolarizing channel (n <= 5).

### `graphs(n)`

Graph state |G> and Z^word|G> span the code. Include disconnected graphs.

### `graph_counts(rows)`

Joint coset weight enumerators for every nonzero word on one graph.

### `fingerprint(counts)`

Sort within, then between syndromes. This preserves H(L|s) for every F.

### `evaluator(counts)`

Return signed coherent information per physical channel use.

### `evaluator.rate(f)`



### `search(n)`



### `summary(rows)`



### `summary.best(candidates)`



### `physical(inner, outer, reference)`



### `five_cat_sampling()`

Post-hoc probability of missing the local Pauli-axis orbit, ignoring signs.

### `main(directory)`



## [cat_strokes.py](scripts/cat_strokes.py)

Integer-anchor rendering diagnostics for DSS Fig. 8 (standard library).

### `chordal(points)`

Chord-length Hermite interpolation in both coordinates, without fitting.

### `parametric_distance(point, curves)`



### `anchors(p, integer=True)`



### `summarize(rows, field)`



### `calculate()`



### `calculate.stats(rs)`



### `main()`



## [cat_syndromes.py](scripts/cat_syndromes.py)

Syndrome loss diagnostic; standard library, original Hadamard only.

### `channels(n, f, frame)`



### `outer_values(ch, bits)`



### `block_flags(base, m)`



### `convolve(a, b)`



### `total_flags(base, m)`



### `grouped(base, labels)`



### `rate(n, m, f, mode='full', frame='none', labels=None)`



### `partitions(n)`



### `partitions.grow(a)`



### `partition_scan()`



### `calculate()`



### `calculate.asymptotic(f)`



### `main()`



## [check_lahiri_qldpc.py](scripts/check_lahiri_qldpc.py)

Optional comparison with the published qLDPC 0.5.0 library.

## [cmda_drift.py](scripts/cmda_drift.py)

Fixed nominal MWPM baselines for the five drift conditions of CMDA Table 1.

This is a drift extension of the stationary MWPM baseline in
results/adaptive-rl-stationary-20261102.  It reuses the *same* d=3, three
rounds, p0=0.004 circuit and decodes every drifted block with a *fixed*
nominal PyMatching matcher (no adaptation, no training, no seed selection).

Five drift conditions are generated against the local circuit:
  gradual_moderate  all noise rates * 2^(0.6  * sin(2*pi*(b-20)/150))
  gradual_severe    all noise rates * 2^(1.5  * sin(2*pi*(b-20)/150))
  sudden_moderate   segmented random modes, measurement+reset x2.5, gates x1.75,
                    hot qubit pairs x5
  sudden_severe     same segmented sequence, x6 / x3.5 / x12
  heterogeneous     per-qubit lognormal OU (sigma=0.5, correlation 2000
                    windows), initial log-mean 0

Noise is held constant inside 100-window blocks and sampled at the block
start.  Warmup is 20 blocks (2000 windows) and is discarded; 300 scored
blocks (30000 windows) are kept per seed.  Paper values (verified on paper
pdf pages 91-92, CMDA section VIII Table 1) are compared to the local mean
with the criterion |local - paper| <= paper_half + local_half + 0.005.

Stim / NumPy / PyMatching are imported lazily so the schedule generation,
circuit scaling, statistics and output writing are testable with only the
standard library.  This script only writes the requested metrics.json and
the comparison.csv beside it; it never commits, and paper_reproduced stays
false because the author circuit and CMDA training are not available.

### `drift_rng(seed: int, salt: int) -> random.Random`

Deterministic per-(seed, salt) stream, stable across Python versions.

### `splitmix64(x: int) -> int`

splitmix64 finalizer (bijective on 64-bit inputs).

### `block_seed(run_seed: int, block_index: int) -> int`

Per-block detector-sampler seed derived from the run seed.

### `gradual_period_blocks(scored_blocks: int) -> float`

Two full sine periods across the scored block window.

### `gradual_phase(block: int, warmup_blocks: int, period_blocks: float) -> float`

Phase sampled at the block start, zero on the first scored block.

### `gradual_multiplier(block: int, amplitude: float, warmup_blocks: int=DEFAULT_WARMUP_BLOCKS, scored_blocks: int=DEFAULT_SCORED_BLOCKS) -> float`

Rate multiplier 2^(A sin(2*pi*(b-20)/150)) for one block.

### `physical_qubits(text: str) -> tuple`

Sorted physical qubit ids referenced by the circuit instructions.

### `build_sudden_schedule(seed: int, total_blocks: int, qubits, warmup_blocks: int=DEFAULT_WARMUP_BLOCKS, rng_salt: int=1)`

Segment schedule: list of (mode, hot_qubits) per block.

mode 0 = nominal, 1 = measurement+reset, 2 = gates, 3 = hot-zone pair.
Warmup stays nominal; every segment length is uniform in [20, 40] blocks
and switches to one of the other three modes with equal probability.
Hot-zone segments draw two distinct physical qubits.  Moderate and severe
share the exact same stream for the same seed.

### `sudden_segments(schedule)`

Condense a per-block schedule to segments (start, end, mode, hot).

### `ou_lag1_phi(corr_windows: float, windows_per_block: int=WINDOWS_PER_BLOCK) -> float`

AR(1) coefficient at block resolution for a correlation time.

### `build_hetero_schedule(seed: int, total_blocks: int, qubits, sigma: float=0.5, corr_windows: float=2000.0, rng_salt: int=2)`

Per-block per-qubit multipliers exp(X_q(b)) for a lognormal OU.

X follows a stationary AR(1) in block steps with X_0 ~ N(0, sigma^2)
(OU stationary, initial log-mean 0) and lag-1 autocorrelation
exp(-100/2000).  Each physical qubit has an independent stream.

### `fmt_prob(p: float) -> str`



### `nominal_modifier(gate, targets, after_h)`



### `gradual_modifier(mult: float)`



### `gradual_modifier.modifier(gate, targets, after_h)`



### `measurement_reset_modifier(mult: float)`



### `measurement_reset_modifier.modifier(gate, targets, after_h)`



### `gate_modifier(mult: float)`



### `gate_modifier.modifier(gate, targets, after_h)`



### `per_qubit_modifier(multmap)`



### `per_qubit_modifier.modifier(gate, targets, after_h)`



### `_rewrite_line(gate, p0, targets, targets_str, mults)`

Return rewritten line(s), or None when the original line is kept.

### `scale_circuit(text: str, modifier)`

Return circuit text with noise probabilities scaled per modifier.

modifier(gate, targets, after_h) -> None (leave the line alone), a float
(same multiplier for every target / pair) or a per-target(-pair) list of
floats.  A line whose multipliers are all 1.0 is emitted byte-identical,
so the nominal case reproduces the archived circuit exactly.

### `build_block_scalers(condition, seed, warmup_blocks, scored_blocks, qubits, sudden_schedule=None)`

List of modifier functions, one per block (warmup + scored).

### `summarize_rates(rates_per_seed, paper_mean_percent, paper_half_percent, scored_windows_per_seed=30000, errors_per_seed=None)`

Per-condition summary over the seeds with a df=9 t interval.

### `parse_seeds(spec: str)`

Parse '0-9' or '0,1,2,4-7' style seed selections.

### `_build_matcher(circuit_text)`



### `_sample_block(circuit_text, seed, windows)`



### `_decode_block(matcher, det, obs)`



### `_versions()`



### `run_seed_condition(condition, seed, circuit_text, matcher, qubits, expected_detectors, warmup_blocks, scored_blocks, sudden_schedule=None)`

Run one (condition, seed): sample 100-window blocks, decode fixed MWPM.

### `_sudden_schedule_record(sched)`

Compact schedule audit: one segment entry per drawn run.

### `run_experiment(circuit_text, seeds, conditions, warmup_blocks, scored_blocks, circuit_path=None)`

Run all requested conditions and return the metrics document.

### `_assert_finite(obj)`

Recursively reject non-finite floats so JSON never contains NaN.

### `write_output(metrics, output: Path)`



### `main(argv=None)`



## [cmda_faults.py](scripts/cmda_faults.py)

Single-window Bayes error from a flat, single-logical-observable Stim DEM.

Each error line is a single Bernoulli event. The ^ annotations describe
a decomposition for graph decoders, without adding independent draws.
For truncation we merge events sharing the same detector mask, keeping
both logical parities. For the full distribution we transform raw events.
What the numbers mean
---------------------
For a syndrome s and logical label l in {0,1}, P(s,l) is the total mass of all
independent-error configurations whose XOR is (s,l).  A single-window decoder
sees s and must output one label; the Bayes-optimal choice costs
min(P(s,0),P(s,1)) on that s, so

    E* = sum_s min(P(s,0), P(s,1))

is the minimum error rate any single-window decoder can reach under the model.
Enumerating all configurations of at most K simultaneously firing sources gives
a partial mass d_K(s,l) <= P(s,l), hence

    LB_K = sum_s min(d_K(s,0), d_K(s,1))  <=  E*

is a lower bound.  With M_K the enumerated total mass the leaked mass
R_K = 1 - M_K bounds the residual: the truncated-ML decoder
D(s) = argmax_l d_K(s,l) has true error <= LB_K + R_K, so

    LB_K <= E* <= LB_K + R_K

is a rigorous sandwich.  The exact "always predict the trivial label" rate
P(flip=1), from the label-parity generating function, is reported as a looser
exact upper bound together with the per-order label-mass convergence.

This is the floor of the *DEM-as-local-noise-model*: it is not a measurement of
CMDA's error, not a physical fault-order decomposition, and it makes no claim
that the independent DEM model equals the unpublished original circuit.

### `parse_dem(text)`

Read flat error instructions with a single L0 and zero detector shifts.

### `walsh(values)`

Unnormalized, in-place Walsh-Hadamard transform on binary masks.

### `bayes_error(events, *, return_table=False)`

Recover P(s,0)-P(s,1) for every syndrome without truncation.

In the Walsh basis, event i contributes (1-2p_i) if dot(k,mask_i)
XOR label_i is 1, and 1 otherwise. Compute the log product for all k
by one transform, then invert the spectrum by a second transform.

### `replay(table, expected_risk)`

Score the fixed likelihood table on the original ten held-out streams.

### `replay.interval(x)`



### `merge_sources(events)`

XOR-merge events sharing a detector mask into multi-outcome sources.

Returns a list of (fill, branches) where fill is the probability of the
harmless (0,0) outcome and branches is a tuple of (mask, label, q).  For a
mask != 0 group with label-0 events p0 and label-1 events p1:

    X = prod_{p0}(1-2p)      Y = prod_{p1}(1-2p)
    Pa0=(1+X)/2 Pa1=(1-X)/2  Pb0=(1+Y)/2 Pb1=(1-Y)/2
    q00=Pa0 Pb0  qm0=Pa1 Pb0  qm1=Pa0 Pb1  q01=Pa1 Pb1

(mask,0) gets qm0, (mask,1) gets qm1, (0,1) gets q01, (0,0) gets q00.
A zero mask collapses: (mask,0) becomes (0,0) (into the fill), (mask,1)
becomes a (0,1) logical toggle and (0,1) stays a toggle, so the label-1
toggle probability is Pb1 regardless of the harmless label-0 group.

### `exact_flip1(events)`

Exact P(label=1) of the independent model.

Only the parity of the label-1 subgroup matters: a same-mask source toggles
the label with probability (1 - prod(1-2p))/2 over its label-1 events.

### `label_marginal_by_weight(sources, max_order)`

Exact per-weight (label0, label1) masses via the t,y generating function.

H(t,y) = prod_i (1 + t * sum_b r_b y^label_b), r_b = q_b / fill_i; the
coefficient of t^k split by y parity, times Q0 = prod fill_i, is the exact
mass of configurations with exactly k firing sources carrying label 0/1.

### `accumulate(sources, max_order)`

Enumerate configurations of up to max_order firing sources.

Returns (orders, dist).  dist maps syndrome int -> [label0, label1] mass.
Each order record carries mass (added at that order), cumulative mass,
leakage 1 - cumulative, lower/upper bounds and partial label masses.

### `compute(events, max_order)`



### `run(dem_path, max_order, *, score=False)`



### `write_output(result, output)`



### `main()`



## [cmda_online.py](scripts/cmda_online.py)

Causal sliding-window reweighting for Varma & Sundari, Tables 1 and 2.

### `estimates(correlations, i, j, boundary)`

Unshrunk probabilities from empirical E[det_i det_j]; diagonal gives marginals.

### `class Tracker()`



### `Tracker.__init__(self, nominal)`



### `Tracker.observe(self, events)`



### `Tracker.probabilities(self)`



### `Tracker.matcher(self)`



### `shifts(schedule, errors)`

Treat a transition at the start of the scored stream as left-censored.

### `stream(name, seed, nominal, circuit, reference)`



### `simulate()`



### `summarize(data)`



### `main(output)`



## [cmda_oracle.py](scripts/cmda_oracle.py)

Recheck every scored block and compare Table 1's oracle-prior MWPM.

### `verify(folder)`



## [cmda_peeling.py](scripts/cmda_peeling.py)

Reproduce the nominal-prior Union-Find row in Varma & Sundari, Table 1.

### `boundary_rows(h)`

One redundant syndrome parity per connected component with open ends.

### `class Peeling()`



### `Peeling.__init__(self, graph)`



### `Peeling.predict(self, events)`

One deterministic correction per distinct syndrome, repeated in sample order.

### `stream(name, seed, matcher, peeling, circuit, previous)`



### `summarize(name, samples)`



### `local_rates(values, geometric)`



### `local_rates.rates(gate, targets, after_h)`



### `inputs(name, seed, qubits, geometric, centered)`



### `noise_comparison(nominal, peeling, circuit)`



### `main(output)`



## [colmenarez_basis.py](scripts/colmenarez_basis.py)

Offline paired Z/X comparison; standard library only, no new sampling.

### `key(row)`



### `number(row, field)`



### `difference(a, b)`



### `indexed(rows)`



### `read(path)`



### `validate(row)`



### `analyze(directory=ROOT / 'results')`



### `write(output, metrics, rows)`



### `main()`



## [colmenarez_best.py](scripts/colmenarez_best.py)

Choose the lowest logical-plus error rate among ME, UE and UEA.

### `_read(path)`



### `_key(row)`



### `_tol(q, half_bar, shots)`



### `analyze(layout_rows, preprint_rows, journal_rows, local_rows)`



### `analyze.check_grid(row, layout)`



### `analyze.merge(table, k, value)`



### `point(row)`



### `write_csv(path, result)`



### `main()`



## [colmenarez_bridge.py](scripts/colmenarez_bridge.py)

Offline whole-circuit mixture, Python 3.9 standard library only.

### `interval(a, b, q, tolerance)`

All closed solutions; an affine mixture has at most one interval.

### `intersect(rows)`



### `close(a, b)`



### `analyze(source=SOURCE)`



### `main()`



## [colmenarez_bridge_rate.py](scripts/colmenarez_bridge_rate.py)

Independent logical-flip diagnostic for the rotated UEA Fig. 5a points.

### `probability_interval(a, q, tolerance, physical_p)`

Solve |a + (1-2a)*k*p - q| <= tolerance for k, with flip prob in [0,1].

### `intersect(rows)`



### `close(x, y)`



### `analyze(source=SOURCE)`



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



## [colmenarez_counts.py](scripts/colmenarez_counts.py)

Offline budget/interval diagnostics for archived Colmenarez plus-state points.

Only standard library. Candidate compatibility is not author configuration.

### `interval(k, n, model, z)`

Return plotted center, half width, midpoint-minus-center.

### `diagnose(q, h, n, model='wald', z=1.0, epsilon=5e-05)`

Intersect center uncertainty with integer counts; bound bar over that range.

Coordinate errors are assumed independent bounded relative errors, not
confidence intervals. The 0.0003 midpoint bound comes from archived extractor.

### `diagnose.inverse(value)`



### `quantiles(values)`



### `load(reference, combined)`



### `load.key(r)`



### `summarize(rows)`



### `analyze(reference=REFERENCE, combined=COMBINED)`



### `main(argv=None)`



## [colmenarez_crossings.py](scripts/colmenarez_crossings.py)

Compare adjacent-distance curve crossings on the fixed Colmenarez grid.

### `read(path)`



### `idx(r)`



### `readings(rows)`



### `load()`



### `tolerance(point, version)`



### `crossings(data)`



### `main()`



## [colmenarez_dem.py](scripts/colmenarez_dem.py)

Replay S4 rotated ME, crossing graph edge order and weights on identical shots.

### `cross(order, values)`



### `graphs(c)`



### `tally(events, flips, models)`



### `sample(job)`



### `simulate(archive, workers, path)`



### `selected(path)`



### `summarize(obj)`



### `main()`



## [colmenarez_diagnose.py](scripts/colmenarez_diagnose.py)

Post hoc checks of the two Fig. 5 discrepancies. Never replace the original samples.

### `audit_bridge(key, c)`



### `operations(c)`



### `audit(data, archive)`



### `extra_x(key, text)`



### `main()`



## [colmenarez_distance.py](scripts/colmenarez_distance.py)

Adjacent-distance suppression comparison for Colmenarez logical |+> data.

### `read(path)`



### `key(row)`



### `unique_readings(rows)`



### `close_pairs()`



### `summarize(rows)`



### `main()`



## [colmenarez_exact.py](scripts/colmenarez_exact.py)

Integer-count and conditional Fisher diagnostics for archived Colmenarez Fig. 5/S4.

### `count_range(q: float, n: int, rel_tol: float=REL_TOL) -> tuple[int, int]`



### `_logchoose(n: int, k: int) -> float`



### `fisher_two_sided_bound(x: int, n1: int, y: int, n2: int) -> tuple[float, str]`

Fisher probability-order two-sided; p=1 is a valid upper bound for wide supports.

### `key(r)`



### `load_grid()`



### `scenarios(d, q, n, x, selected=False)`



### `run()`



### `main()`



## [colmenarez_fig5.py](scripts/colmenarez_fig5.py)

Resample Colmenarez et al. Fig. 5 using the published Stim circuits (Zenodo 18014961).

### `inputs(path)`



### `inspect(c, index)`

Count only entangling layers. Check whether moving late reset errors changes the DEM.

### `sample(job)`



### `main()`



## [colmenarez_highcount.py](scripts/colmenarez_highcount.py)

High-count (50M fresh shots each) check of three marginal Colmenarez points.

Covers rotated ME d=11 idx=5 and rotated UE d=3 idx=5 (logical |+>, Fig. S4)
plus unrotated UEA d=9 idx=3 (logical |0>, Fig. 5b). Reuses the author's
Zenodo 18014961 v1 circuits, non-decomposed MWPM, and the pre-agreed
tolerance 3*sqrt(h^2 + q(1-q)/N) + 0.002*q with fresh seeds.

### `sample_chunk(job)`



### `main()`



## [colmenarez_layout.py](scripts/colmenarez_layout.py)

Paired rotated/unrotated layout differences for fixed Colmenarez |+> counts.

### `read(path)`



### `key(r)`



### `readings()`



### `unique_readings(rows)`



### `tolerance(q, h, n)`



### `ordering(delta)`



### `compare()`



### `summarize(rows)`



### `main()`



## [colmenarez_me_d11_check.py](scripts/colmenarez_me_d11_check.py)

Offline audit of the persistent Colmenarez S4 rotated-ME d=11 deviation.

Uses only the Python standard library.  It reads the archived 55M-shot counts
from results/colmenarez-highcount-20261216/metrics.json, checks the figure
error-bar hypotheses and, when the author's Zenodo archive is present, directly
inspects plot_main.py and the X/rotated/ME/d11/index=5 Stim circuit with
zipfile.  No new sampling is performed.

The archive is absent from some private Git snapshots because .upstream/ is
git-ignored.  In that case the script records a transparent archive gap and
uses previously archived circuit metadata; it never claims to have read the
missing zip file.

### `sha256_path(path: Path) -> str`



### `read_json(path: Path)`



### `write_json(path: Path, obj) -> None`



### `poisson_tail_ge(k: int, lam: float) -> float`

Stable P[X >= k] for X ~ Poisson(lam).

### `poisson_cdf_le(k: int, lam: float) -> float`

P[X <= k] = 1 - P[X >= k+1], accurate enough for the reported tail.

### `parse_plot_main(text: str) -> dict`

Extract error-bar formula, post-selection and sampling markers.

### `_parse_gate_line(line: str)`



### `parse_circuit(text: str, p_expected: float) -> dict`

Pure-stdlib Stim subset audit: gates, layers, noise targets, readout.

### `expected_table1(layout: str, scheme: str, d: int)`



### `expected_noise_from_structure(d: int=11) -> dict`

Inference from clean reference pattern and Table 1 (not a zip read).

### `analyze_archive(path: Path, expected_sha: str | None=ARCHIVE_SHA) -> dict`

Read plot_main.py and the target circuit directly from the author zip.

### `load_evidence() -> dict`



### `error_bar_diagnostics(point: dict, evidence: dict) -> dict`



### `build_metrics(evidence: dict, archive_result: dict) -> dict`



### `comparison_row(metrics: dict) -> dict`



### `write_csv(path: Path, rows: list[dict]) -> None`



### `build_run_record(metrics_path: Path, comparison_path: Path, archive_result: dict, command: list[str]) -> dict`



### `main(argv=None, record_command: bool=True) -> int`



## [colmenarez_mirror.py](scripts/colmenarez_mirror.py)

Cross-basis reset-noise test for the rotated UEA circuits.

### `variants(circuit, d)`

Check source timing and qubit identity before inserting an independent flip.

### `variants.ids(op)`



### `variants.insert(axis, rate, replace=False)`



### `sample(archive, workers)`



### `analyze(data)`



### `main()`



## [colmenarez_p_slopes.py](scripts/colmenarez_p_slopes.py)



### `read(path)`



### `key(r)`



### `val(row, field)`



### `analyse(version, paper, local, pgrid)`



### `main()`



## [colmenarez_plus.py](scripts/colmenarez_plus.py)

X-state (logical |+>) Fig. 5-plus comparison for Colmenarez et al. arXiv 2601.05113.

Reuses the verified Zenodo 18014961 v1 package and the sampling/decoding method
from colmenarez_fig5.py, but reads the 450 /X/ circuits instead of /Z/ and checks
the encoding stabilizer measurement in the Z basis.  In the X-state files the MX
count includes the final X-basis readout of every scheme, so it is NOT the ME
check count; the encoding check count used here is `checks_z` (targets of the
Z-basis readouts M/MR/MZ/MRZ).

Two modes:
  --sample   independently sample the 450 points (seed 20261215000 + sorted
             index, 7 workers, 100k batches, 5M shots for index<=7 else 1M,
             original non-decomposed MWPM), write sampled.json next to the
             requested metrics.json, then recompute metrics.json and
             comparison.csv against reference.csv.
  default    read {directory}/sampled.json and {directory}/reference.csv and
             recompute metrics.json / comparison.csv.  Pure standard library.

Only --sample imports Stim / PyMatching / NumPy / colmenarez_fig5.

### `keyof(row)`



### `expected_shots(index)`



### `expected_p(index)`

Physical error rate 10^(-3 + index/7) used by the published circuits.

### `validate_point(row)`



### `load_sampled(path)`

Load sampled.json, verify the full 450-point grid, duplicates and ranges.

### `load_reference(path)`

Load reference.csv (header layout,scheme,d,index,figure,half_bar).

### `tolerance(q, h, N)`

Agreed deviation scale: 3*sqrt(h^2 + q(1-q)/N) + 0.002*q.

### `pair(points, refs)`

Pair every sampled point with the same (layout,scheme,d,index) reference value.

### `table1(layout, scheme, d)`

Paper Table 1 formulas (same CX counts and depths for the plus-state circuits).

### `verify_designs(rows)`

Check every design's CX count, entangling depth and encoding measurement against Table 1.

### `panel_trends(rows)`

Compare schemes at the same d and p, sharing ME across panels.

### `build_metrics(sampled, rows, refs, designs)`

Metrics dict; no absolute paths and no wall-clock timestamps.

### `write_json(path, obj)`



### `write_csv(path, rows)`



### `load_circuits(archive, side='X')`

SHA-verified archive → the 450 noisy circuits of one target state.

### `measurement_targets(ops)`

ops: iterable of (gate_name, target_count). Returns (mx, z) target counts.

For the plus states, MX appears in the final X-basis readout of every scheme;
the encoding (ME only) stabilizer readout is Z-basis (M/MR/...).

### `sample_plus(job)`

Reuse colmenarez_fig5.sample, then correct the check basis for X states.

### `run_sampling(archive, workers)`

Full preflight inspection of all 450 circuits, then parallel sampling.

### `main(argv=None)`



## [colmenarez_plus_reference.py](scripts/colmenarez_plus_reference.py)

Read symbols and bars from the Colmenarez logical-plus figure, via pdftocairo.

### `pair(markers, bars)`

Match symbols and symmetric bars in probability, not log, coordinates.

### `extract(svg)`



### `main()`



## [colmenarez_residues.py](scripts/colmenarez_residues.py)

Modulo-four count diagnostic for archived Colmenarez Fig. 5 plus points.

### `count_range(q, n, rel_tol=TOL)`



### `mod4_conditional(q, n, lo, hi)`



### `analyze()`



### `main()`



## [colmenarez_s4.py](scripts/colmenarez_s4.py)

Compare X-state markers on journal supplement p.4 to both archived X batches.

### `centers(svg)`



### `compare(values)`



### `main()`



## [colmenarez_s4_repeat.py](scripts/colmenarez_s4_repeat.py)

Replay Colmenarez S4 using both fixed grids and only the fresh follow-up shots.

### `sample(archive, path)`



### `fresh(data, original)`



### `compare(k, ref, journal, label, n, errors)`



### `analyze(path)`



## [colmenarez_slice.py](scripts/colmenarez_slice.py)

Independent logical plus-state replication, first at index 5, then all 450 settings.

### `wilson(errors, shots)`



### `validate(data, points, seed_base, grid)`



### `load_inputs(sampled, old_directory, grid=GRID)`



### `analyze(sampled, old_directory, grid=GRID)`



### `analyze.digest(path)`



### `run_sampling(archive, workers, reuse=None)`



### `main(argv=None)`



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

## [dejmps_baselines.py](scripts/dejmps_baselines.py)

Compare the three Bennett rotation rules with Deutsch, using archived PS readings.

### `raw(state, rule)`

Unnormalized populations in singlet, Phi+, Phi-, Psi+ order.

### `conjugacies(rule)`



### `conjugacies.agrees(order, state)`



### `basin()`



### `block(f, k)`

k independent Werner sources and one target; keep all sources on even parity.

### `near_boundary()`

Outward bounds for ten rounds on 1/2 <= A <= 11/20, no final-quality cut.

### `near_boundary.upper(floor)`



### `run(output)`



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



## [dejmps_bell.py](scripts/dejmps_bell.py)

Rigorous fixed-ten-round DEJMPS/Bennett bound over Bell-diagonal A>=1/2.

### `dejmps(A, B, C, D, rounds=10)`



### `bennett(A, rounds=10)`



### `ratio(A, B, C, D)`



### `ceil6(num, den)`



### `global_bound()`



### `_point(p)`



### `_upd(hi, lo, value, point)`



### `scan_grid()`



### `scan_edges()`



### `refine_edge()`



### `check_figure2()`



### `run(output)`



## [dejmps_boundary.py](scripts/dejmps_boundary.py)

Offline DEJMPS equation (10) boundary diagnostics; standard library only.

### `cases()`



### `initial(exponent, weights)`



### `step(state)`



### `simulate(exponent, weights, precision=120, mode='stable', limit=LIMIT)`



### `run(output)`



## [dejmps_breeding.py](scripts/dejmps_breeding.py)

Ideal recurrence plus asymptotic breeding; Python 3.11 standard library.

### `werner(f)`



### `entropy(p)`



### `step(p, method)`

DM order: singlet, Phi+, Phi-, Psi+; DE order: Phi+, Psi-, Psi+, Phi-.

### `relabel(p)`

T conjugates the DM map into DE; local Bell frames differ.

### `fixed(f, method, rounds=10)`



### `optimal(f, method, budget=4096)`



### `read_csv(path)`



### `run(outdir, output=None)`



## [dejmps_chsh.py](scripts/dejmps_chsh.py)

Check Deutsch et al. quant-ph/9604039v1 p.9 Eq (11) and CHSH claim. Pure stdlib.

### `eye(n)`



### `add(a, b, z=1.0)`



### `scale(a, z)`



### `mm(a, b)`



### `dag(a)`



### `kron(a, b)`



### `trace(a)`



### `apply_u(u, r)`



### `expect(r, o)`



### `ketbra(v)`



### `matvec(a, v)`



### `jacobi_eigh(a, tol=1e-15, sweeps=60)`



### `werner(a)`



### `coherent(a)`



### `bell_pops(r)`



### `max_chsh(r)`



### `fef(r)`



### `purify(c, t)`



### `eq7_step(p)`



### `branch_diff(b0, b1)`



### `trajectory(r, a=None)`



### `mrec(m)`



### `mrec.z(x)`



### `compute()`



### `csv_row(r)`



### `fmt(x)`



### `clean(x, d=12)`



### `write_outputs(output, recs, boundary, witness, checks, summary)`



### `main()`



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



## [dejmps_convergence.py](scripts/dejmps_convergence.py)

DEJMPS equation (10): convergence for every Bell input with A>1/2.

Standard-library only.  Each trajectory keeps the signed distance x=2A-1
(so the A=1/2 separatrix stays put), checks the V=(2A-1)(1-2B) product
identity and the sum rule on every visited state, and records the two-step
strict increase of V away from the boundary.  Writes a compact digest metrics.json and a rectangular
comparison.csv (LF endings) next to the --output path.

### `fmt(value, digits=14)`

Canonical decimal format; exact zero reads as 0.000...e+00.

### `cases()`

Deterministic enumeration of every fixed input (no randomness).

### `initial(kind, exponent, a_percent, weights)`



### `step(state)`



### `simulate(kind, exponent, a_percent, weights, precision=220)`



### `run(output)`



## [dejmps_finite.py](scripts/dejmps_finite.py)

Finite-pool ten-round DEJMPS/Bennett retention; Python 3.11 stdlib only.

### `protocol_data(a)`

Return Decimal p_t (acceptance, not p/2) and ten-round yields.

### `log_add(a, b)`



### `normalise_log(values)`



### `log_distribution(n_pairs, probabilities)`

Exact final distribution in log space; no underflow in rare outcomes.

### `all_success_log(n_pairs, ps)`

N=1024: any failed attempt leaves zero survivors after ten floors.

### `decimal_distribution(n_pairs, ps)`

Independent direct probability distribution using Decimal.

### `bound_expectation(n_pairs, ps)`

Strict bounds using at most one discarded pair per round.

### `exp_float(x)`



### `down(x)`



### `up(x)`



### `window_status(lo, hi)`



### `sig(x, digits=10)`



### `exact_row(n_pairs, a, ps_d, ps_b, yd, yb)`



### `bound_row(n_pairs, a, ps_d, ps_b, yd, yb)`



### `pgf(n, ps, z)`

G_next(z) = E[(1-p+p*z)^floor(M/2)], split by parity of M.

### `refine(n, probabilities, invert=False)`



### `figure_check(cache)`



### `crosscheck(cache)`



### `run(output)`



## [dejmps_matched.py](scripts/dejmps_matched.py)

Matched Deutsch ten-round target, continuous near-critical inputs.

### `evolution(e, half, one)`

Track excess/initial excess, even at e=0; no cancelled subtraction.

### `bennett(e, half, one)`



### `value(e, forced=None, precision=70)`



### `odds(lo, hi, derivative=False)`

Compare infidelity odds without subtracting two fidelities close to 1.

### `history(r)`

Bennett odds are increasing in the input odds on [0,1].

### `classify(lo, hi)`



### `cover()`



### `function(e, n, target=None)`



### `boundary(lo, hi)`



### `boundary.gap(l, h)`



### `run(output)`



## [dejmps_netqasm.py](scripts/dejmps_netqasm.py)

Offline third-party single-round comparison; Python standard library only.

Usage: python3 -B scripts/dejmps_netqasm.py --data total_combined.json --outdir DIR
No simulator, training, figure adjustment, or multi-round inference is performed.

### `probability(value)`

Missing, nonnumeric, nonfinite, and out-of-range values stay unknown.

### `theory(fidelity)`

Deutsch quant-ph/9604039v1 pp. 7–8, Eqs. (7),(10), Werner input.

Bell order Phi+, Psi-, Psi+, Phi-. Returns acceptance N and A'.

### `wilson(successes, trials)`

Two-sided 95% binomial Wilson score interval, without correction.

### `compare(data)`



### `main(argv=None)`



## [dejmps_pools.py](scripts/dejmps_pools.py)

Ten-round retention for all integer pools and a closed Werner interval; standard library only.

### `ceil_div(n, d)`



### `round_bounds(lo, hi, denominator, twirl)`

Integer enclosures for each p_t, in units of 2^-72.

Unnormalized Bell weights have one shared scale for both endpoints.
The update has nonnegative coefficients, including after twirling.

### `round_bounds.advance(w)`



### `interval_cap(lo, hi, denominator)`



### `continuous()`



### `bin_expect(values, n, p)`

Nonnegative sum, normalized mode-centered weights; no subtraction.

### `backward(ps, maximum)`

Return V_0(0..maximum); recursive support shrinks by two.

### `linear_bound(ps)`



### `certify(a)`



### `regression()`



### `run(output)`



## [dejmps_stopping.py](scripts/dejmps_stopping.py)

Bound the ten-round DEJMPS/BBPSSW yield ratio and partition first hits.

### `coefficients(rounds)`

Positive integer coefficients of the two yield-ratio polynomials.

Evaluate at a power of ten and unpack. Each coefficient is bounded by
the sum at t=1, below 36**degree. Trap even a loss of trailing zeros.

### `upper_bound(rounds=10)`



### `trajectory(initial, deutsch, limit, stop_error=None)`

Store infidelity directly, including values much smaller than the precision of 1-F.

### `intervals(initial)`

Return [lo, hi) target infidelities with constant first-hit rounds.

### `partition(precision)`



### `compare_fixed()`



### `run(output)`



## [dejmps_tolerance.py](scripts/dejmps_tolerance.py)

Continuous first-hit DEJMPS/Bennett ratio in [0.501,0.55] for targets 0.90/0.94.

### `at(a, dt, r)`



### `first(a, dt, t)`



### `rf(a, d, b)`



### `bisect(f, lo, hi)`



### `dual(a, dt, r)`



### `slope(a, d, b)`



### `sgn(x)`



### `parts(lo, hi, d, b, k=0)`



### `analyze(prec)`



### `max_diff(a, b)`



### `cross_check(high)`



### `fmt(x)`



### `clean(o)`



### `solve()`



### `write_outputs(metrics, segments, output)`



### `run(output)`



## [dejmps_units.py](scripts/dejmps_units.py)

Ten-round units audit; standard library only, outward interval coverage.

### `class I()`

Binary64 interval with outward rounding after every basic operation.

### `I.__init__(self, lo, hi=None)`



### `I.__add__(self, other)`



### `I.__mul__(self, other)`



### `I.__truediv__(self, other)`



### `class Dual()`

Interval automatic derivative with respect to the initial fidelity.

### `Dual.__init__(self, value, derivative=0)`



### `Dual.__add__(self, other)`



### `Dual.__mul__(self, other)`



### `Dual.__truediv__(self, other)`



### `enclosure(lo, hi, derivative=False)`



### `enclosure.scale(value)`



### `point(a, precision=60)`



### `cover()`

Partition whole domain; return every unresolved boundary enclosure.

### `root(lo, hi, target)`



### `run(output)`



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



## [dennis_spacetime.py](scripts/dennis_spacetime.py)

Dennis et al. v1, storage bounds and finite-size tests of Eqs. (35), (46).

### `lattice(size, noisy)`

Periodic square or cubic lattice. First link direction runs along columns.

### `matching_data(links, order)`



### `interval(fails, n)`



### `mwpm(size, rate, noisy, n)`



### `classes(edges, size, p)`

Sum plaquette boundaries with the two possible twists on each seam.

Spins on plaquettes toggle the four bordering errors. The factors in a
row are horizontal errors between consecutive spin rows, then vertical
errors within the new row. A global flip counts each boundary twice.

### `optimal(size, rate)`



### `exhaustive()`



### `planar(size)`



### `parameters(size, torus)`



### `bounds()`



### `write(path, rows)`



### `run(output)`



### `plot(path, ml, matches)`



## [dennis_topological_memory.py](scripts/dennis_topological_memory.py)

Dennis, Kitaev, Landahl & Preskill, J. Math. Phys. 43, 4452 (2002): topological quantum memory.

### `binary_entropy(x)`



### `toric_code_data(L)`

L x L toric code: 2L^2 qubits (horizontal/vertical links), L^2 star (X) and plaquette (Z) checks.

### `toric_code_data.h(r, c)`



### `toric_code_data.v(r, c)`



### `gf2_basis(vectors)`



### `run(output, plot=False)`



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



## [ed8a_correlated.py](scripts/ed8a_correlated.py)

Compare ED8a per-round suppression with the 60 vector markers and old windows.

### `paired(cells, total=N)`



### `index(records, expected)`



### `load_points(data)`



### `compare(data=DATA)`



### `main()`



## [ed8a_envelope.py](scripts/ed8a_envelope.py)

Fixed shotwise P-mixtures: conservative simplex certificates, Python 3.11.

### `inverse(rate, n)`



### `load()`



### `probability(vertex, rates, index)`



### `bounds(vertices, a, b, n, uncertain=False)`



### `impossible(vertices, a, b, n, lo, hi, uncertain)`



### `simplex(size)`



### `solve(constraints, size, uncertain=False, limit=LIMIT)`



### `witness(constraints, size)`



### `analyze()`



### `analyze.relaxed(delta)`



### `analyze.relaxed.expand(rates)`



### `main()`



## [ed8a_initial_idle.py](scripts/ed8a_initial_idle.py)

Separate timing diagnostic for the first ancilla reset in ED8a.

### `add_initial_idle(circuit, distance)`



### `sample(key)`



## [ed8a_joint.py](scripts/ed8a_joint.py)

Joint ED8a window feasibility using exact simultaneous binomial intervals.

### `lepr(p, n)`



### `_betacf(a, b, x)`



### `_ibeta(x, a, b)`



### `_beta_quantile(prob, a, b)`



### `interval(k, n, alpha=ALPHA / CELLS)`

Two-sided Clopper-Pearson interval; exact marginal coverage >= 1-alpha.

### `_counts(record, old)`



### `load()`



### `_witness(bands, windows)`

Find shared four-distance LEPR rates inside interval bands/windows.

### `analyze()`



### `main()`



## [ed8a_plot.py](scripts/ed8a_plot.py)

Plot original point estimates against the three paired decoders.

### `plot(folder)`



## [ed8a_rounds.py](scripts/ed8a_rounds.py)

ED8a rounds: decomposed vs undecomposed DEM MWPM on fixed tracked circuits.

This is an independent sampling entry point for the Bluvstein et al. Neutral
Atom paper Extended Data Fig. 8a comparison. It re-samples the already tracked
p=0.006 rotated-surface-code circuits

    results/neutral-atom-rounds-20261101/circuits/d{d}-r{n}.stim

for every (distance, rounds) in d in {3, 5, 7, 9} and rounds in
{4, 8, 12, 16, 20} (20 points), 200,000 independent shots per point,
seed = 2026121500 + 100*distance + rounds, batch = 10,000. Each sampled batch
is decoded twice from the same detectors/observables:

  * a decomposed detector-error-model matching graph ("standard", the formal
    ED8a decoder setting kept from the earlier run), and
  * an undecomposed detector-error-model matching graph ("undecomposed",
    diagnostic only; hyperedges ignored by PyMatching).

Every circuit file is verified against the ``circuit_sha256`` recorded in
``results/neutral-atom-rounds-20261101/records.jsonl`` before it is sampled
(the tracked hash is the sha256 of the circuit text without the single trailing
newline that the file adds). A mismatch aborts the point.

For each point the script records, for both decoder settings, the integer
logical error count and the per-round LEPR (with first-order standard error and
Wilson-95 converted bounds), plus the pairwise prediction-change /
only-standard / only-undecomposed / both-wrong counts and a deterministic
sampling summary (num detectors/observables and the sha256 of the sampled
detector/observable streams). It then assembles adjacent-distance suppression
ratios with approximate 95% intervals, the 4->20-round relative decrease
1 - r(20)/r(4) compared with the paper figure reading ranges, and the
descriptive maximum decrease over the sampled rounds.

All 20-point results are written directly to ``--output`` (metrics.json) and to
a sibling ``comparison.csv`` (LF). No timing or other non-deterministic fields
are written. numpy/stim/pymatching are imported lazily inside the sampling
functions so the statistics, CSV writer, circuit-hash checks and error checks
can be tested with the standard library alone.

### `seed_for(distance, rounds)`

Fixed seed rule for one (distance, rounds) point.

### `lepr(probability, rounds)`

One logical qubit: invert parity accumulation across n rounds.

### `wilson(errors, shots)`

Two-sided Wilson 95% interval for a binomial rate from integer counts.

### `summarize(errors, shots, rounds)`

Per-point error probability, LEPR, first-order SE and Wilson-95 LEPR.

### `ratio_stats(a, b)`

Adjacent-distance ratio and approximate 95% interval from shot counts.

``a`` and ``b`` are point summaries with integer ``errors``, ``shots`` and
``rounds``. First-order propagation over the independent distance samples.

### `decrease(r4, r20)`

1 - ratio(r20)/ratio(r4); positive means worse suppression from 4 to 20.

### `paper_decrease_range(r4_range, r20_range)`

Propagate the two reading ranges: 1 - r20/r4 over (lo4,hi4)x(lo20,hi20).

### `circuit_sha256_text(text)`

Tracked circuit hash: strip the single formatting newline before hashing.

### `load_tracked_hashes(records_path)`

Map (distance, rounds) -> circuit_sha256 from the earlier run records.

### `sample_point(circuit_path, distance, rounds, *, shots=SHOTS_PER_POINT, batch=BATCH, seed=None, tracked_sha256=None)`

Sample one point and decode the same shots with both matching graphs.

numpy/stim/pymatching are imported here (lazily) so the rest of this module
stays testable with only the standard library.

### `versions()`



### `as_count(point, setting)`



### `assemble_metrics(rows, readings, *, distances, rounds_list, shots, batch, seed_base, circuits_dir, records_path, readings_source)`

Assemble records, ratios, 4->20 decreases and descriptive grid maxima.

### `assemble_metrics.portable(path)`



### `write_comparison_csv(path, metrics)`

Write a long-format comparison.csv with LF line endings.

### `run_grid(results_dir, readings_path, *, distances=GRID_DISTANCES, rounds_list=GRID_ROUNDS, shots=SHOTS_PER_POINT, batch=BATCH, seed_base=SEED_BASE)`

Verify every circuit against records.jsonl, then sample and decode it.

### `main(argv=None)`



## [ed8a_shape.py](scripts/ed8a_shape.py)

Offline whole-curve fixed P mixture; standard library only.

### `lepr(p, n)`



### `kl(q, p)`



### `interval(k, n, cells=240, alpha=0.05)`

Chernoff inversion + union bound: joint coverage >=1-alpha.

### `interval.root(a, b, lower)`



### `load()`



### `mix(w, a, i=0)`



### `ratio(w, p)`



### `score(w, points)`



### `lower(vertices, points, uncertain=False)`



### `solve(points, limit=5000, tolerance=0.02)`



### `outer_witness(w, values, points, k=1)`

Construct shared rate at every distance, avoiding independent ratios.

### `analyze()`



### `main()`



## [ed8a_vector.py](scripts/ed8a_vector.py)

Read ED8a markers and vertical intervals from the publisher PDF (page 28).

### `paths(source)`



### `calibrate(ticks, first, last)`



### `calibrate.read(t)`



### `extract(source)`



### `extract.key(row)`



## [fern_adaptive.py](scripts/fern_adaptive.py)

Exact syndrome-entropy thresholds for Fern's adaptive concatenation tables.

Jesse Fern, arXiv:quant-ph/0703258v3, Tables III/IV and Section IX.
Only Python's standard library is used; no training or sampling is performed.
Probability vectors are ordered I,X,Y,Z throughout the public interface.

### `channel_probs(table, p)`

Physical probabilities in the order I,X,Y,Z.

### `increments(code)`

State increments for physical X,Z; state = syndrome << 2 | I/X/Z/Y.

### `permutations(code)`



### `enumerate_joint(code, probabilities)`

Enumerate 4^n errors into unnormalized P(syndrome, logical).

### `canonical(row)`

Canonical posterior and its recovery shift under logical Paulis.

### `layout(code, table)`

Posterior classes and their position-automorphism orbits.

### `class_posteriors(code, table, p)`

Merge inner syndromes only after canonical Pauli recovery.

### `shannon(probabilities)`



### `row_entropy(dp)`

H(L|S) of an unnormalized outer joint distribution.

### `outer_orbit_entropy(code, posteriors, item)`

Exact XOR convolution for one ordered inner-posterior combination.

### `entropy(code, table, level, p)`

Average syndrome-conditioned logical Shannon entropy, in bits.

### `threshold(code, table, level)`

Bracketed Illinois secant root of H-1, with a residual check.

### `threshold.residual(p)`



### `calculate()`



### `write_results(output, result)`



### `main()`



## [fern_bounds.py](scripts/fern_bounds.py)

Offline Table VII/VIII comparison from existing Fern--Whaley thresholds.

No roots or old experiments are recomputed.  Table VIII is the physical Pauli
channel entropy at each selected unrounded local threshold, not the entropy at
the paper's printed threshold and not a concatenated logical entropy.

### `read_comparison(run)`

Read an archived CSV without executing its producing script.

### `physical_shannon_entropy(channel, p)`

Return H(pI,pX,pY,pZ) in bits at probability p (not percent).

### `entropy_bits(probabilities)`



### `selection(method, channel, threshold_percent, code, run, source_row, scope, table_iii_paper=None)`



### `choose_thresholds()`

Select exactly the archived candidates fixed in protocol.md.

### `result_row(table, metric, selected, paper, calculated, tolerance)`



### `calculate()`



### `write_results(output, result)`



### `main()`



## [fern_bracket_digits.py](scripts/fern_bracket_digits.py)

Unified audit of parenthetical digits in Fern Tables III and IV.

### `load_inputs()`



### `bracket_interval(printed)`



### `compare(inputs)`



### `summarize(rows)`



### `summarize.label(r)`



### `summarize.group(items)`



### `build_report()`



### `main()`



## [fern_canonical.py](scripts/fern_canonical.py)

Canonical-form tests for affine qubit channels under Steane recursion.

### `mm(a, b)`



### `transpose(a)`



### `det3(a)`



### `rotation(axis, angle)`



### `affine_amplitude_damping(gamma, angle)`

Explicit amplitude-damping Kraus channel followed by known X rotation.

### `unital_frame(ptm)`

Two-sided signed-SVD frame; return O_left, diagonal, O_right.

### `describe(m)`



### `run_channel(gamma, angle)`



### `evaluate()`



### `main()`



## [fern_code_gap.py](scripts/fern_code_gap.py)

Compare Fern Tables III/IV code gaps and finite-level gains to Unoptimized.

### `read_csv(path)`



### `half_last_place(text)`



### `build_rows()`



### `build_rows.add(kind, table, level, code_a, code_b)`



### `main()`



## [fern_crossing.py](scripts/fern_crossing.py)

Fig. 3 caption crossings and finite-range optimality, without sampling.

Only the qX=qZ crossings are checked.  The three archived roots are inputs;
Table VI, Table IV and non-crossing curves are not recalculated.

### `archived_roots(path=ARCHIVE)`

Read only the three reused roots, never the old out-of-range winner.

### `single_tail(x, best)`

Cover n=51..1500 with the same rigorous logarithmic bounds as geometry.

### `single_optimum_at_root(x)`

Root only the 50 short codes; bound all remaining 1450 codes.

### `concatenated_optimum_at_root(x)`

Screen all 1752 codes, rooting only those not rigorously excluded.

### `root_sides(root, kind)`

Call the archived geometry envelopes immediately below and above p*.

### `comparison_row(method, paper, calculated, role, **extra)`



### `small_scale_cross_check(single_root)`



### `calculate()`



### `write_results(output, result)`



### `main()`



## [fern_css.py](scripts/fern_css.py)

Fern et al. [[7,1,3]] CSS concatenation map: bisection and iteration.

### `g(a, b)`



### `step(a, b)`

Apply one concatenation level to the two Pauli transfer components.

### `axis_residual(a)`



### `fixed_root()`



### `bisect_predicate(predicate, lo, hi)`



### `boundary_critical(depth=DEFAULT_DEPTH)`

Largest angle reaching the identity target within the given depth.

### `boundary_critical.reaches_identity(x)`



### `axis_critical_by_iteration(depth=DEFAULT_DEPTH)`



### `outcome(a, b, max_steps=OUTCOME_STEPS, eps=CONVERGENCE_EPS)`



### `critical_sides(xc, theta_c)`



### `depth_sensitivity(xc)`



### `interior_supplement()`



### `comparison_rows(computed)`



### `evaluate()`



### `run(output)`



## [fern_css_branches.py](scripts/fern_css_branches.py)

Explicit syndrome branches for the Steane code under physical X rotations.

### `codewords()`



### `syndrome(mask)`



### `recover(s)`



### `branch_kraus(theta, s)`



### `apply_kraus(k, rho)`



### `branch_prob(k, rho)`



### `rho_from_bloch(x, y, z)`



### `branch_data(theta)`



### `channel_from_branches(branches, rho)`



### `operator_ptm(k)`



### `formal_terms(theta)`



### `compare(theta, branches)`



### `eval_at(theta)`



### `evaluate()`



### `run(path)`



## [fern_css_channel.py](scripts/fern_css_channel.py)

Full Pauli recursion for Fern et al. generalized Shor CSS blocks.

### `block(a, b, q)`

q[u][v]; inner majority(u)/parity(v), then outer parity(u)/majority(v).

### `marginals(q)`



### `axis_map(n, t)`



### `root(n, m, axis)`



### `root.f(t)`



### `channel(px, pz, py)`



### `calculate()`



### `main()`



## [fern_css_region.py](scripts/fern_css_region.py)

Compare full first-quadrant disk-cap boundaries for Fern's CSS map.

### `closed_form_a(b)`

Largest a from the paper's n=1 inequality, clipped to the disk.

### `_iter_b_decimal(a, b, depth)`



### `_iter_b_decimal.dg(x, y)`



### `iter_b(a, b, depth)`



### `critical_circle_b(depth=120)`

High-precision b on the unit circle where b_depth equals x_c.

### `boundary_a(b, depth)`



### `trapz(xs, ys)`



### `solve()`



### `run(output)`



## [fern_css_rotation.py](scripts/fern_css_rotation.py)

Full Pauli-transfer recursion for the physical X rotation in Fern VI.A.1.

### `g(u, v)`



### `codewords()`



### `logical_expansion(lx, lz)`



### `encoded_first_layer(ptm)`

Stable-subspace Pauli expansion, including syndrome recovery signs.

### `family(c, s)`

Trace preserving X-axis channels, including damping inside the disk.

### `rotation_ptm(theta)`



### `apply_level(m)`



### `gap(a, b)`



### `compose(a, b)`



### `checks()`



### `distance(m)`



### `iter_ptm(theta, depth=DEPTH)`



### `classify(theta, depth=DEPTH)`



### `find_boundary(depth=DEPTH)`



### `evaluate()`



### `run(path)`



## [fern_css_signs.py](scripts/fern_css_signs.py)

Directional fourth-order boundary coefficients for Fern's CSS row map.

### `g(a, b, c, d)`



### `step(v)`



### `constants()`



### `patterns(direction)`



### `boundary(xc, e, direction, depth=5)`



### `boundary.margin(C)`



### `coefficient_formula(xc, k, v)`



### `calculate()`



## [fern_depol_depth.py](scripts/fern_depol_depth.py)

Recombine independent sibling pools for the 5 in 56 depolarizing threshold.

### `table(k)`



### `unit()`



### `stamp(k)`



### `build(exe)`



### `draw(exe, k, g, depth=10)`



### `validate(row, k, g)`



### `simulate(folder, workers)`



### `root(y)`



### `stats(rows)`



### `main()`



## [fern_depol_paired.py](scripts/fern_depol_paired.py)

Use the archived centre and the same random streams at two closer endpoints.

### `configured()`



### `configured.validate(row, k, g)`



### `configured.draw(exe, k, g)`



### `estimate(d, rows)`



### `main()`



## [fern_depol_resampled.py](scripts/fern_depol_resampled.py)

Independent, enlarged Monte Carlo sample for the 5 in 56 ten-level code.

### `configured()`



### `configured.offset(k, g)`



### `configured.stats(rows)`



### `configured.stats.outer(values)`



## [fern_depolarizing.py](scripts/fern_depolarizing.py)

Fern--Whaley Fig. 2 and Table V depolarizing thresholds (exact, no sampling).

The logical conditional entropy is evaluated with all syndromes retained.
Only Python's standard library and the repository's exact small-code routines
are used.  Paper numbers are comparison targets, never calculation inputs.

### `figure_vertices()`

Return the 81 supplied depol.eps vertices, keyed by outer length.

### `paper_probability(y)`

Map a depol.eps ordinate to probability p per nonidentity Pauli.

### `binary_entropy_log_ratio(log_ratio)`

H_2(sigmoid(log_ratio)), evaluated without an overflowing exponential.

### `inner_channels(inner, p)`

Return zero-syndrome parameters and nonzero-syndrome bias masses.

For the zero inner syndrome, t,u are the two outer-bit masses and d0,d1
are their corresponding Z contrasts.  Each nonzero entry is
(probability of that syndrome class, conditional Z bias).

### `x_conditional_entropy(outer, channels)`

H(X|S), averaged over every inner and outer syndrome.

### `z_conditional_entropy(outer, channels, tolerance=ENTROPY_TOLERANCE)`

H(Z|X,S) using even posterior-bias moments and a rigorous tail bound.

If b is the logical parity bias, 1-h2((1-b)/2) equals
sum_k b**(2k)/(log(2)*2k*(2k-1)).  Independence conditioned on X,S turns
the 2k-th moment into (a_2k+c_2k)**m.  Both a_e and c_e are nonincreasing
for even e, which supplies the stopping bound below.

### `logical_conditional_entropy(inner, outer, p, details=False)`

Average H(X,Z|all syndromes), via H(X|S)+H(Z|X,S).

### `decomposed_rate(inner, outer, p)`



### `threshold(inner, outer, direct=False)`

Bisect the zero-rate point in p=.06..07 without paper initializers.

### `comparison_row(inner, outer, paper_p, tolerance, source, kind, calculated_p, tolerance_f=None, **extra)`



### `small_scale_cross_check()`

Compare the entropy decomposition with two independent exact routines.

### `calculate()`



### `write_results(output, result)`



### `plot(result, path)`



### `main()`



## [fern_disk.py](scripts/fern_disk.py)

Continuous disk-cap certificate for Fern et al., VI.A.1.

### `dec(x)`



### `down(x)`



### `up(x)`



### `radius_floor(v)`



### `g(v, u)`



### `advance(box, floor=Q(0))`



### `tail(box)`



### `trial(l, r, floor=Q(0), ceiling=Q(1))`



### `cover(l, r, floor=Q(0), ceiling=Q(1), depth=0)`



### `witness()`



### `solve()`



### `main()`



## [fern_distance.py](scripts/fern_distance.py)

Exhaustive weight-four check for a two-level five-qubit code.

### `bits_for(word)`



### `parity(value)`



### `symplectic(x, z, gx, gz)`



### `syndrome(x, z, checks)`



### `make_checks(words, block_offset=0)`



### `make_lifted_outer()`



### `class_of(x, z, checks)`



### `decoder_table(checks)`



### `pauli_errors(weight)`



### `fixed_decode(x, z)`



### `independent_count(weight)`



### `lookup_tables()`



### `calculate()`



### `write_outputs(rows, output)`



### `main()`



## [fern_dominant.py](scripts/fern_dominant.py)

Fern & Whaley, Table I. Compare the named codes and separate order diagnostics.

### `channel(p)`

Use I, X, Y, Z order at each public interface.

### `swap(row)`



### `repeat(row, n)`

One joint vector per weight, combining complementary bit patterns.

### `repeat.parity(k)`



### `inner_rows(p, code)`



### `outer_rows(inner, code)`

Group exactly identical rows, then exploit cyclic rotations of five positions.

### `information(rows)`

1-H in nats for normalized joint masses, retaining all syndrome labels.

### `rate(code, p)`



### `root(code)`

Bracket the low branch then refine. Validate signs on both sides of the estimate.

### `phase_bound(error, upper)`

BPBP phase entropy for homogeneous Z noise. Enclose in bits, keeping Z syndromes.

### `phase_bound.words(size)`



### `bit_moment(p, reveal)`

Bound the squared logical X bias, with or without every physical Z known.

### `two_level_exclusion()`

Cover the 625-bit code by two sign tests using rational inequalities.

### `calculate()`



### `main()`



## [fern_entropy.py](scripts/fern_entropy.py)

Fern & Whaley Fig. 1, exact through level two and independent trees through ten.

### `build(exe)`



### `joint(rows)`

Distribution of the syndrome and logical Pauli, in I X Y Z order.

### `law(p)`

Joint masses of the sampled error and its translated posterior at level two.

### `alias_table(p)`

Walker alias table with a uniform column and a 53-bit coin per draw.

### `digest(p)`



### `draw(exe, p, seed, n)`



### `check(item, i, g)`



### `simulate(folder)`



### `validate(items)`

Only accept one complete contiguous series per input, in canonical order.

### `collect(folder)`



### `estimate(moments)`



### `calculate(items)`



### `plot(result, output)`



### `main()`



## [fern_envelope.py](scripts/fern_envelope.py)

Fern and Whaley Fig. 5. Exact syndrome averages for every length 2 through 150.

### `class Repetition()`

Flatten all binomial weights for a vector of candidate lengths.

### `Repetition.__init__(self, lengths)`



### `Repetition.components(self, p1, p2)`

Return H(X|S), ln 2 - H(Z|X,S) per block, in nats.

### `Repetition.info(self, p1, p2)`



### `Repetition.roots(self, p2)`



### `winner(roots)`

Separate n=1, even where direct hashing beats every code.

### `scores(rows, grid)`



### `crossing(n)`

p2 at which length n+1 overtakes n near the red marker.

### `crossing.gap(b)`



### `inspect_marker(point)`

Compare the cap with the first excluded length. No extrapolation of the curve.

### `calculate()`



### `extract(path)`

Read only the two curves and the cross, excluding the legend.

### `plot(data, path)`

Plot the original-axis comparison separately from the length-cap diagnostic.

### `main()`



## [fern_equal_axes.py](scripts/fern_equal_axes.py)

Fern et al. quant-ph/0409084v2, V.B equal axes and VI.A.

### `joint(n, u, y)`

Parity times majority, with parity-bit mean u and joint mean y.

### `step(a, x, y, z)`



### `limit(t, roots)`



### `limit.end(r)`



### `sample(a, roots, t, y)`



### `grid(a, roots)`



### `calculate()`



### `run(output)`



## [fern_five_cells.py](scripts/fern_five_cells.py)

Replay all completed fixed-budget cells from the Fern five-qubit run.

### `reproduce(batches)`



### `main()`



## [fern_five_mc.py](scripts/fern_five_mc.py)

Grouped importance sampling. All p values are fractions, H is in bits.

### `channel_probs(table, p)`



### `combine(rows)`



### `build(binary)`



### `sample(table, level, p0, grid, groups, trees, seed, binary=None)`

Return raw sums in group-major, input-grid order. Trees are per group.

### `main()`



## [fern_five_precision.py](scripts/fern_five_precision.py)

Fresh fixed-budget estimates for Fern Tables III and IV, five-qubit code.

### `plan(table, level)`



### `dump(path, obj)`



### `sample(folder, exe, cfg, grid)`

One checkpoint per group. A new grid replays the same physical draws.

### `pool(cfg, data)`



### `jackknife(cfg, data, scores, stride)`



### `evaluate(cfg, get)`



### `calculate(folder=None)`



### `main()`



## [fern_five_threshold.py](scripts/fern_five_threshold.py)

Finite five-code thresholds. Replay grouped scores or resume physical draws.

### `seed(table, level, group)`



### `measure(folder, exe, table, level, grid, prefix=None)`

Each file is an atomic checkpoint of one stream and its abscissae.

### `pool(data, drop=None)`



### `root(grid, values)`

Lagrange interpolation at equally spaced points, then bisection in pp.

### `simulate(folder)`



### `jackknife(data, stride)`



### `comparison(data)`



### `run(dest, simulate_dir=None)`



## [fern_five_two.py](scripts/fern_five_two.py)

Finite-depth entropy thresholds for Fern's five-qubit code, pure X/Z noise.

### `classes(p_num)`



### `cyclic_orbits()`



### `eval_entropy(p_num, level)`



### `root(level)`



### `calculate()`



### `main()`



## [fern_frames.py](scripts/fern_frames.py)

Diagnostic axis-frame scan for Fern and Whaley Table I, p. 2.

### `framed_rows(p, frames)`

B syndrome weights 0,1,2; permute only known logical Pauli labels.

### `value(p, frames, outer)`



### `fast_value(p, frames, outer)`

Double precision prefilter, using the same syndrome convolution and orbit.

### `label(frames)`



### `refine(frames, outer, fa, fb)`



### `scan(outer)`



### `calculate()`



### `main()`



## [fern_gain.py](scripts/fern_gain.py)

Derive Fern & Whaley's Table VII/VIII gain ratios from archived results.

### `rows(path)`



### `find(data, **criteria)`



### `number(row, key)`



### `gain_record(table, metric, channel, hashing, bit_phase, lower=None)`



### `entropy(channel, pct)`



### `sensitivity(lower, bounds)`

Envelope from two endpoint shifts. Not a confidence interval.

### `make_results()`



### `write_csv(path, data)`



### `main()`



## [fern_gates.py](scripts/fern_gates.py)

Direct density-matrix check of Fern et al. noisy-gate model, §IV.A.

### `zeros(rows, cols)`



### `trace(matrix)`



### `pure_density(vector)`



### `encode(rho)`

Isometry |0>→|000>, |1>→|111>.

### `bit_flip_channel(rho, p)`

Independent X flips on all three physical bits.

### `decode_recover(rho)`

Decode by majority correction then trace out the two syndrome bits.

### `logical_bit_flip_channel(rho, p)`

Ideal encoded repetition-code channel, from the same 8D path without gate noise.

### `mix_identity(rho, epsilon)`



### `max_abs_difference(left, right)`



### `six_states()`



### `evaluate()`



### `write_outputs(output_path)`



### `main()`



## [fern_general_noise.py](scripts/fern_general_noise.py)

Direct 8x8 density-matrix simulation of Fern et al. §IV.B.

### `zeros(n)`



### `add_scaled(dst, src, scale)`



### `amp_kraus(g)`



### `tensor_kraus(ks, n)`



### `apply_kraus(rho, operators)`



### `nchan(r)`



### `ndchan(r)`



### `ne(r)`



### `mix(a, b, x)`



### `direct_channel(rho, e, d)`



### `calculate()`



### `write_outputs(path)`



### `main()`



## [fern_generalized.py](scripts/fern_generalized.py)

Generalized Shor Bloch-axis maps from Fern et al., section V.B.

### `g(n, p)`

Probability of a majority error, counting an even tie with weight 1/2.

### `f(n, t)`

Bloch-axis map 1 - 2*g_n((1-t)/2), not the error probability g_n.

### `bf(a, x, z)`



### `pf(b, x, z)`



### `right_then_left(a, b, x, z)`

pf_b after bf_a: [f_b(x**a), f_a(z)**b].

### `left_then_right(a, b, x, z)`

bf_a after pf_b: [f_b(x)**a, f_a(z**b)].

### `nine_as_printed(x, z)`

The separate nine-bit expression printed in the paper: [f3(x)^3,f3(z^3)].

### `mappings()`



### `_bisect_fixed(axis_map, lo, hi)`



### `_iterate(axis_map, start)`



### `axis_threshold(axis_map, samples=20000)`

Find a strict interior fixed point and retain its +/-1e-6 basin checks.

### `axis_functions(mapping)`



### `printed_intervals()`

Evaluate the unrounded polynomials at decimal endpoints with exact arithmetic.

### `calculate()`



### `main()`



## [fern_geometry.py](scripts/fern_geometry.py)

Fig. 3, arXiv:0708.1597v3. Segments crossing qX=qZ, in original EPS units.

### `intersections(hashing_pct, single_pct, concatenated_pct)`



### `boundary(x, n, m)`

At fixed bit marginal x, solve for the phase marginal with H=1.

### `envelope(x)`

Screen Fig. 3 concatenated candidates at an attainable endpoint.

### `single_envelope(x)`

Solve short codes, then exclude long codes by the central weight alone.

### `right_panel_chords()`

Rebuild local chords at published sample positions, in probability units.

### `figure_check(hashing_pct, single_pct, concatenated_pct)`



### `calculate()`



### `main()`



## [fern_hash16.py](scripts/fern_hash16.py)

Fern & Whaley p. 7. Entropy of the 5 in 16 code at the two-Pauli hashing point.

### `entropy(values)`



### `hashing(y, gap)`

Hold pY and pX-pZ fixed, find the low-noise root of physical H=1.

### `hashing.channel(z)`



### `classes(probs)`

Joint masses of minimum bit weight and actual phase, with conditional bit bias.

### `classes.branch(k, phase)`



### `patterns(m)`

Multinomial coefficients for all compositions into six labelled classes.

### `patterns.split(n, k)`



### `logical(probs, m=16)`



### `row(y, gap)`



### `calculate()`



## [fern_hashing.py](scripts/fern_hashing.py)

Fern and Whaley Fig. 3: hashing curve in two versions and held-out EPS knots.

### `extract(data, series=0)`

Skip legend strokes and decode the requested polyline in EPS units.

### `h(x)`



### `increasing_root(f, lo, hi)`



### `ordinate(x)`



### `touches(x, z, sx, sz)`

Does the H=1 curve enter the half-linewidth disk around this knot?

H increases in each argument. Only the quadrant towards H=1 is needed.
A box enclosing an arc can rule out the entire arc. A feasible point
proves intersection by continuity along the radius.

### `touches.reached(u, v)`



### `touches.height(u)`



### `measure(record)`



### `overlap(a, b)`



### `joint_box(a, b)`



### `joint_box.axis(r, name, half)`



### `allowed(box, model)`

Admissible nonnegative correction interval, including coordinate rounding.

### `allowed.error(x, y, t)`



### `diagnose(rows)`



### `weights(i)`

Binomial(5000, i/99), normalized around the mode to avoid underflow.

### `smooth_curve(k=1313)`

Post-hoc example, using three copies of the same on-curve control point.

### `transition_range(i, bounds)`

All repeated grid locations k consistent with one common rounded coordinate.

The expected abscissa increases with k. Use integer binomial masses so
the test around the change of sign is independent of the float recursion.

### `axis_check(records, points)`



### `clipped_points(points)`

Clip the two boundary-crossing chords against the lower frame limits.

### `clipped_points.intercept(pair, axis)`



### `rendering(records, rows)`



### `calculate(originals=None)`



### `main()`



## [fern_high.py](scripts/fern_high.py)

Fern and Whaley Table II, sampling levels 8 through 10 around level 7.

### `anchor(col)`



### `categories(col, p)`



### `params(col)`



### `draw(exe, col, seed, trees)`



### `coeff(x, grid=GRID)`



### `dot(a, b)`



### `fit(sums, short=False)`



### `fit.f(x)`



### `estimate(row)`



### `estimate.slope(h)`



### `build(exe)`



### `digest(col)`



### `verify(item, c, g)`



### `simulate(folder)`



### `pool(rows)`



### `compare(label, value, se)`



### `calculate(items)`



### `main()`



## [fern_independent.py](scripts/fern_independent.py)

Fern--Whaley Table VI: independent X/Z noise, exact and unsampled.

Reuse the earlier independent-Pauli finite syndrome distribution and stable
binary-entropy helper.  Paper thresholds are comparison targets, never root
initializers.

### `phase_flip_entropy(outer, q)`

H(logical outer bit|outer syndrome) for iid phase flips.

At syndrome distance k the two complementary branches have joint masses
q^k(1-q)^(outer-k) and q^(outer-k)(1-q)^k.

### `logical_parity_information(inner, outer, p, details=False, tolerance=ENTROPY_TOLERANCE)`

1-H(parity|inner syndromes), as a positive controlled-tail series.

### `logical_residual(inner, outer, p, details=False, tolerance=ENTROPY_TOLERANCE)`

H(X,Z|S)-1 without rounding a long-code parity entropy to one.

### `logical_conditional_entropy(inner, outer, p, details=False)`

Average H(X,Z|all syndromes); use logical_residual for root signs.

### `threshold(inner, outer)`

Bisect H(X,Z|S)-1 on the fixed low-noise bracket.

### `threshold.residual(p)`



### `shannon_entropy(probabilities)`



### `finite_entropy(inner, outer, p)`

Independent finite sum over ordered inner and outer syndromes.

This does not call the moment series or the accelerated X/Z formulas.
It is intended only for small codes in the numerical cross-check.

### `scan_outer_lengths(inner, table_outer, reference_p)`

Screen all 256 lengths at p*, then root every possible improver.

### `comparison_row(inner, outer, paper_percent, calculated_p, scan=None)`



### `small_scale_cross_check()`



### `calculate()`



### `write_results(output, result)`



### `main()`



## [fern_independent_tail.py](scripts/fern_independent_tail.py)

Analytic long-outer-length tail check for Fern--Whaley Table VI.

### `reference_bracket(inner, outer, p)`



### `inner_moment(inner, p)`



### `stable_phase_entropy(outer, q)`

Stable binomial sum; avoids converting huge integer coefficients.

### `stable_residual(inner, outer, p, tolerance)`



### `central_log_lower(n, q)`

Log of one central syndrome contribution to phase repetition entropy.

### `same_parity_log_ratio(n, q, moment)`

log((L[n+2]/A^(n+2))/(L[n]/A^n)).

### `tail_certificate(inner, p)`



### `calculate()`



### `write(output, result)`



### `main()`



## [fern_inset_grid.py](scripts/fern_inset_grid.py)

Aggregate the archived independent Fig. 3 boundary models in inset coordinates.

### `load_rows()`



### `main()`



## [fern_interval.py](scripts/fern_interval.py)

Exact rational certificates for Fern's symmetric four-component interval.

### `p(z)`



### `f(z)`



### `endpoint_certificates()`



### `proof_summary()`



### `run(output)`



## [fern_levels.py](scripts/fern_levels.py)

Fern & Whaley Table II, fixed levels 0..7 including the 5 in 64 code.

### `archived()`

Key by level and noise, never by closeness to the printed threshold.

### `calculate()`



## [fern_limit.py](scripts/fern_limit.py)

Table III, finite repetition-code roots versus the infinite-length criterion.

### `factors(p, c)`

Return q, A and B squared using rational-safe channel probabilities.

### `certificate(c)`

Bounds use only rational operations, including the test on exp(13.6).

### `central(n)`

Probability of floor(n/2) under fair flips.

### `scaled_x(n, q)`

X entropy divided by B**n. Pair complementary weights about n/2.

### `scaled_z(n, p, c)`

(1-Z entropy) divided by A**n. Sum any unit-bias atom separately.

### `log_ratio(n, p, c)`



### `root(n, c, printed_line=False)`



### `root.test(p)`



### `compute()`



### `main()`



## [fern_lower.py](scripts/fern_lower.py)

Fern & Whaley, Tables V, VII, VIII. Sample the full finite cascades.

### `groups(col, percent)`

Exact multinomial law for seven distance/phase pairs.

### `table(col, point)`



### `build(exe)`



### `digest(col, point)`



### `check(row, c, k, g)`



### `batch(exe, col, point, seed, n)`



### `simulate(folder)`



### `root(ys)`

Offset from the printed p in percentage points.

### `estimate(col, rows)`



### `compare(data)`



### `main()`



## [fern_optimal.py](scripts/fern_optimal.py)

Fern--Whaley Table IV: optimal concatenated codes under depolarizing noise.

Exact syndrome averages, deterministic bisection and a bounded local search.
Paper values are comparison targets only; no sampling or third-party packages.

### `parity_information(outer, channels, tolerance=ENTROPY_TOLERANCE)`

Return 1-H(Z|X,S), series length and a rigorous tail upper bound.

### `logical_residual(inner, outer, p, details=False, tolerance=ENTROPY_TOLERANCE)`

H(X,Z|S)-1 as H(X|S)-I_parity, without subtracting rounded entropies.

### `logical_conditional_entropy(inner, outer, p, details=False)`

Average H(X,Z|all syndromes); use logical_residual for long-code signs.

### `threshold(inner, outer)`

Bisect the low-noise root on the fixed, paper-independent bracket.

### `direct_hashing_threshold()`

Reuse the already implemented n=1 direct-hashing calculation.

### `finite_entropy(inner, outer, p)`

Independent finite syndrome sum for small-code numerical checks.

### `scan_outer_lengths(inner, table_outer, reference_p)`

Screen all 160 lengths at p*, then root every possible improver.

### `comparison_row(inner, outer, paper_percent, calculated_p, source=SOURCE, scan=None)`



### `rounding_interval_check(inner, outer, paper_percent)`

Check residual signs at the endpoints of the printed rounding interval.

### `cited_threshold_check()`

Post-hoc audit of the 3 in 19 citation, outside the Table IV score.

### `small_scale_cross_check()`



### `calculate()`



### `write_results(output, result)`



### `main()`



## [fern_outer.py](scripts/fern_outer.py)

Fern & Whaley Table IV: exclude arbitrary longer phase-flip codes, including odd lengths.

### `floor_sqrt(x)`

Integer lower bound in units of 1/SCALE.

### `exclude_tail(ch, first)`

Use both middle weights for an odd number of informative positions.

### `interval(ch, m, terms)`

Per-block coherent information at a single length, in 1e-90 nats.

### `finite(ch, first, winner, terms)`

Keep one conservative upper bound for every competitor, refining only unresolved ones.

### `check_new(n, m, paper)`



### `reuse(n, m, paper, reported)`

Verify the recorded signs and that the earlier total-probability bracket implies this row.

### `calculate()`

Use archived Table IV threshold estimates, with independent sign checks on the selection.

### `main()`



## [fern_outer_tail.py](scripts/fern_outer_tail.py)

Finite-range entropy-bound extension of Fern--Whaley Table VI.

### `calculate()`



### `intervals(values)`



### `write(output, result)`



### `main()`



## [fern_pair.py](scripts/fern_pair.py)

Fern & Whaley Fig. 3. Optimize both orders of the two repetition codes.

### `info(x, terms=128)`

Lower/upper series bounds for parity information given all inner flags.

### `hz(z)`

Outer phase entropy for each n,m. Same central expansion as the single code.

### `optimum(x)`



### `measure(panel, kind, points)`



### `touches(x, z, sx, sz)`

Bound the distance to the decreasing envelope with shrinking rectangles.

### `touches.dist(a, b)`



### `extract(folder)`



### `smooth(rows)`

Post-hoc Bernstein curve. Grid inferred from the right panel's sampling axis.

### `calculate(panels)`



## [fern_pair_endpoint.py](scripts/fern_pair_endpoint.py)

Post-hoc check of the two-layer Fig. 3 plotting grid with a single-code fallback.

### `fallback(x, strict)`

Compare lengths 220..1500 for the outer code alone by reversing the axes.

### `fallback.residual(z)`



### `possible_lengths(version, panels)`

Intersect both orientations' rounding intervals at the first grid value.

### `sample(control, i)`

Bernstein average at i/99 using exact integer binomial masses.

### `evaluate(points, version, panel, kind, vertices)`



### `evaluate.scores(key)`



### `calculate(versions)`



## [fern_phase.py](scripts/fern_phase.py)

Independent posterior enumeration for Fern's Steane pure-phase threshold.

### `h2(x)`



### `posterior(p)`

Return probability, P(logical=1 | syndrome) for each of 8 syndromes.

### `axis_entropy(p)`



### `root(target)`



### `invert_entropy(h)`



### `joint_interval()`



### `finite_levels()`



### `calculate()`



### `calculate.compare(kind, label, paper, value, tolerance)`



### `write(path, data)`



## [fern_phase_two.py](scripts/fern_phase_two.py)

Independent two-level Steane pure-phase calculation for Fern's Table IV.

### `_entropy(q)`



### `_first_level(p)`

Return (mass, logical posterior) classes: zero and all nonzero syndromes.

### `_top_level_entropy(p)`



### `axis_entropy(p)`

Steane pure-phase (0,0,p) two-level weighted conditional entropy in bits.

### `root()`

Return the two-level H=0.5 diagnostic root as a probability.

## [fern_physical_row.py](scripts/fern_physical_row.py)

Full measure-prepare channel and Fern CSS row-map diagnostics (stdlib only).

### `g(a, b, c, d)`



### `step(row)`



### `eigenvalues_hermitian(h)`

Hermitian Jacobi via its real symmetric 2n-dimensional representation.

### `channel(eps, xc)`



### `run()`



### `main()`



## [fern_precision.py](scripts/fern_precision.py)

Fern et al. quant-ph/0409084v2, pp. 6, 9–10.

### `bisect(above, left='0', right='1')`



### `majority(n, t)`



### `axis(f)`



### `g(a, b)`



### `disk(b, levels=120)`



### `angle(b)`



### `derived(x, k=None)`



### `row(x, e, levels=120)`



### `joint(roots)`



### `evaluate()`



## [fern_quartic.py](scripts/fern_quartic.py)

Fern et al. V.D.2: resolve the fourth-order shift of a seven-qubit CSS row.

### `constants()`



### `initial(xc, e, c)`



### `boundary(xc, e, depth)`

Solve a_depth(C)-xc=0 in the preselected interval.

### `boundary.margin(c)`



### `outcome(xc, e, c)`



### `sweep(precision)`



### `calculate()`



## [fern_recovery.py](scripts/fern_recovery.py)

Exact recovery maps for Fern arXiv:quant-ph/0703258v3, Section VIII.

Only Python's standard library is used.  Polynomial coefficients are exact
Fractions; no sampling, fitting, or selection from the printed answers occurs.

### `poly(*coefficients)`



### `padd(a, b)`



### `pscale(a, scale)`



### `psub(a, b)`



### `pmul(a, b)`



### `pstr(a)`

Canonical ascending polynomial with a common positive denominator.

### `signed_delta(a)`



### `commute(a, b)`

Symplectic sign of two Pauli strings, without their overall phase.

### `apply_pauli(word, basis_state)`

Return ((real,imag), output_basis_state) for a computational basis ket.

### `summed_action(terms, basis_state)`



### `table_one_checks()`



### `error_logical(recovery, error)`

Logical Pauli of Pi*recovery*error*Pi, including its code action.

### `basis_coefficients(recovery, pauli)`

Table II row from 16 physical errors and an inverse Pauli transform.

### `basis_enumeration()`



### `quasi(recovery, lambdas)`



### `formula_coefficients(recovery, logical)`

Sparse printed Table II formula, used only as the comparison target.

### `bit_flip_lambdas()`



### `product_lambdas(probabilities)`



### `flip_mass(bits)`



### `recovery_word(bits, levels)`



### `enumeration(levels)`

Retain every ordered I/X string and select by exact posterior mass.

### `total_map(records, optimized=False)`



### `comparison(item, source, paper, calculated, expected)`



### `vector_comparisons(rows, prefix, source, paper_expressions, calculated, expected)`



### `sparse_formula(recovery, logical)`



### `calculate()`



### `write_results(output, result)`



### `main()`



## [fern_row.py](scripts/fern_row.py)

Fern et al. [[7,1,3]] CSS four-component off-diagonal iteration.

### `g(a, b, c, d)`



### `step(row)`

The XY entry in the X row carries the extra minus sign on p. 9.

### `necessary_conditions(row)`

Two necessary row conditions, evaluated without normalization.

### `initial_row(epsilon, xc)`



### `component_errors(row)`



### `iterate(epsilon, max_levels, xc, *, continue_after_hit=False)`



### `grid_row(epsilon, xc)`



### `condition_at(epsilon, xc, condition)`



### `condition_boundary(xc, condition)`



### `decimal_g(a, b, c, d)`



### `decimal_step(row)`



### `decimal_fixed_root()`



### `decimal_fixed_root.residual(a)`



### `decimal_cross_checks(grid)`

Independent 70-digit root, conditions and iteration at selected cases.

### `comparison_rows(main, xc)`



### `evaluate()`



### `run(output)`



## [fern_shor_channel.py](scripts/fern_shor_channel.py)

Complete Pauli-channel recursions for generalized Shor codes (Fern et al., V.B.).

### `multiply(a, b)`



### `majority_block(channel, n, kind)`

Enumerate independent Pauli error labels and apply majority recovery.

### `compose(a, b)`



### `recursion(channel, a, b, order='pf_after_bf')`



### `bloch(c)`



### `from_bloch(v)`



### `depol(p)`



### `iterate(channel, fn, limit=20000)`



### `axis_root(fn, axis)`



### `axis_root.delta(t)`



### `scalar_f(n, t)`



### `calculate()`



### `main()`



## [fern_single.py](scripts/fern_single.py)

Fern & Whaley Fig. 3, both single repetition code envelopes, n=1..1500.

### `coefficients()`

C(n,w-r)/C(n,w), w=floor(n/2). Entries beyond w stay zero.

### `log_entropy(x)`

Log of conditional bit entropy. Factor out a central string probability.

For readout weight w-r the less likely string has mass t. Its complement
has mass t exp(a), where a = (2r+n%2) log((1-x)/x). Their contribution in
nats is t [a + (1+exp(a))log(1+exp(-a))]. Standalone t can underflow.

### `log_bias(log_h)`

Solve 1-h2((1-b)/2)=H for log b, including very small H.

### `thresholds(x)`



### `optimum(x)`



### `touches(x, z, sx, sz)`

Intersect a monotone envelope with a disk in the original EPS frame.

### `touches.reached(u, v)`



### `touches.height(u)`



### `extract(folder)`



### `measure(panel, kind, points)`



### `transition()`

The winning lengths switch between adjacent zoom knots 22 and 23.

### `smoothing(rows)`

Use the hashing curve's fixed, post-hoc control mesh. Do not refit.

### `plot(rows, output)`



### `calculate(panels)`



## [fern_smallq.py](scripts/fern_smallq.py)

Fern & Whaley, p. 6. Single bit-flip length at fixed independent qZ.

### `bisect(fn, low, high)`

First sign change for a monotone crossing from negative to positive.

### `finite(z, n=None)`

Invert all allowable qZ's together, or just the given length.

### `finite.margin(x)`



### `entropy(x, z, n)`

Independent sum over actual error weights with complement log odds.

### `entropy.term(k)`



### `prop3(x, z)`

Unreduced infinite-length equality for independent X and Z flips.

### `row(z)`



### `normal(step)`

Diagnostic limit with t=n*qZ fixed. Locate a stationary point, not a global bound.

### `normal.solve(t)`



### `normal.solve.residual(s)`



### `calculate()`



## [fern_smoothing.py](scripts/fern_smoothing.py)

Post-hoc rendering check for Fern and Whaley Figures 2 and 4.

### `previous(name)`



### `bezier(values, t)`

Evaluate a Bernstein polynomial. Control ordinates stay unchanged.

### `clipped_start(values)`

The first visible point in Fig. 4 lies between two output samples.

### `controls(fig)`



### `calculate()`



### `main()`



## [fern_source.py](scripts/fern_source.py)

Compare the printed CSS threshold to a different calculation in the TeX source.

### `step(a, b)`

Magnitudes in the three minor entries agree after every iteration.

### `boundary(x, e, first)`



### `boundary.gap(c)`



### `trajectory(x, e)`



### `coefficients(x, k)`



### `evaluate()`



## [fern_special_v1.py](scripts/fern_special_v1.py)

Jesse Fern, quant-ph/0703258v1 p.4, Tables III and IV, Special code.

### `calculate()`



## [fern_steane_bits.py](scripts/fern_steane_bits.py)

Single-axis binary adaptive Steane calculation for Fern Table IV.

### `entropy(q)`



### `canonical(q)`



### `patterns()`



### `integer_lift(pairs)`

All entries share a denominator. Merge only equal exact odds.

### `channels(p, level)`



### `base_channel(p)`



### `branch(classes, child_indices)`

Syndrome/logical joint distribution for seven binary child channels.

### `level_entropy(p, level)`



### `root(level)`



### `kernel()`



### `orbit_sum(exe, classes)`



### `third()`



### `calculate()`



### `write_results(path, result)`



### `main()`



## [fern_steane_distance.py](scripts/fern_steane_distance.py)

Exact low-weight enumeration for two-level Steane concatenation.

### `parity(v)`



### `syndrome(mask)`



### `dec_mask(mask)`



### `local_table()`



### `layer_min_distance()`



### `outer_class(maskx, maskz)`



### `calculate()`



### `write(rows, output)`



### `main()`



## [fern_steane_high.py](scripts/fern_steane_high.py)

Fern Table IV, independent binary axes, levels 4 through 7.

### `kernel()`



### `sample(exe, classes, level, top_bits, count, seed)`



### `root(h, split=False)`



### `summarize(level, batches, power=None)`



### `calculate()`



### `write_results(path, result)`



## [fern_steane_joint.py](scripts/fern_steane_joint.py)

Steane table III levels 1-7 joint Pauli Monte Carlo.

### `combine(rows)`



### `sectors(ps)`



### `sample(exe, level, config, threads)`



### `regression(exe)`



### `parse(raw, config)`



### `root(ps, ys)`



### `analyze(level, batch)`



### `compile_engine(exe)`



### `main()`



## [fern_syndrome.py](scripts/fern_syndrome.py)

Exact Fern–Whaley page-4 examples; Python standard library only.

### `mul(a, b)`



### `anti(a, b)`



### `strings(n)`



### `syndrome(e)`



### `logical(e)`



### `recovery_table()`



### `recovery_example(table)`



### `layered(e)`



### `direct(e, table)`



### `pair_clusters()`



### `val(c, p)`



### `weighted_entropy(p, clusters, selected_syndrome=None)`



### `run()`



### `write_results(path, result)`



### `main()`



## [fern_table_joint.py](scripts/fern_table_joint.py)

Unified, offline comparison of Fern Tables III and IV high level cells.

### `finite_levels()`



### `load_rows()`



### `interval(s)`



### `build()`



### `main()`



## [fern_table_print.py](scripts/fern_table_print.py)

Preserve all printed digits in Jesse Fern Tables III and IV.

### `read(path)`



### `overlap(lo, hi, center, truncate)`



### `calculate()`



### `summarize(rows)`



### `summarize.stats(rs)`



### `main()`



## [fern_third.py](scripts/fern_third.py)

Exact level-three [[5,1,3]] threshold for Fern quant-ph/0703258v3 Table III.

Python performs the exact small enumerations and bracketed root solves.  The
level-three orbit sum is evaluated by the independent C++17 kernel beside this
file.  Probability vectors are always ordered I,X,Y,Z; merging uses only
logical-Pauli XOR shifts.  No sampling, training, or printed-value seeding.

### `convolve(rows)`

Joint syndrome/logical distribution for five ordered I,X,Y,Z rows.

State low bits are I,X,Z,Y, while each input and each four-entry syndrome
row remains I,X,Y,Z.  This is also the independent integer-layout routine.

### `syndrome_rows(joint)`



### `canonical_integer(row)`

Reduced posterior key and recovery shift, without permuting X,Y,Z.

### `level_one_layout(weight=13)`

Exact integer-weight layout; two classes for the depolarizing channel.

### `posterior_entropy(classes)`



### `level_one_posteriors(p)`

Merge raw syndromes only after their known logical-Pauli recovery.

### `normalize_merged(merged)`



### `level_two_layout()`

Use an exact integer point to resolve ties before translating each row.

### `level_two_posteriors(p)`

The 20 level-two class probabilities and canonical logical posteriors.

### `dihedral_permutations()`

Ordered position maps for five rotations and five reflections.

### `dihedral_orbits(class_count)`

Small-scale Python reference; the C++ kernel streams the 20-class case.

### `orbit_count(class_count)`

Burnside count for D5 acting on ordered five-tuples.

### `level_three_reference(classes)`

Direct Python orbit sum, intended for small independent test alphabets.

### `bracketed_root(residual, bracket=BRACKET)`

Illinois secant iterations with a permanently sign-changing bracket.

### `bracketed_root.evaluate(p)`



### `comparison_row(level, calculated, residual, calls)`



### `lower_comparisons()`

Only the two previously established validation cells, not new targets.

### `compiler_command(exe)`



### `compile_kernel(directory)`



### `class CPPKernel()`

Persistent single-thread process, so its orbit layout is built only once.

### `CPPKernel.__init__(self, executable)`



### `CPPKernel.entropy(self, classes)`



### `CPPKernel.close(self)`



### `CPPKernel.__enter__(self)`



### `CPPKernel.__exit__(self, *args)`



### `rounding_edge(exe)`

Certify H>1 at the lower endpoint of the printed p interval.

### `display_checks(target)`

Post-hoc display hypotheses on all eleven distinct roots, including hashing.

### `calculate()`



### `write_results(output, result)`



### `main()`



## [fern_thresholds.py](scripts/fern_thresholds.py)

Fern 等 quant-ph/0409084v2 的广义 Shor 与七位 CSS 码，按级联终点求临界值。

### `majority(n, t)`

从轴分量得到错误概率，用二项分布计算奇数多数恢复后的轴分量。

### `shor(t, m, axis)`

依次应用 m 位的位翻转恢复和 5 位的相位翻转恢复。

### `g(a, b=0, c=0, d=0)`

计算七位 CSS 码的一个分量，后两项为零时得到 VI.A.1 的平面映射。

### `signed(v)`

按 XI、XX、XY、XZ 的排列更新整行，只有 XY 前带负号。

### `sin_cos(t)`

在绝对值不超过 0.6 弧度的范围内独立计算正弦、余弦。

### `converge(v, step, index, tol=TOL)`

所有分量都到达指定端点才返回结果，超过预算抛错。

### `trajectory(key, t)`

从轴分量、圆周高度或旋转角直接判断最终去向。

### `pauli(v, m, indices)`

逐级传播四种 Pauli 联合概率，判断选定的轴是否到达终点。

### `bracket(run, lo, hi, high=1)`

用两个终点不同的输入二分 50 次，保留最后两端和所需级数。

### `adjacent(key, p)`

记录印数和相邻两点的去向，另用完整 Pauli 分布或负角核对。

### `css(x, e, c)`

从正文给出的等幅扰动初态出发，迭代至首分量到 1 或全行到零。

### `coefficient(x, k)`

从不动点和导数求三项等幅扰动的四阶系数。

### `evaluate()`

计算各阈值与四阶系数，对照正文和旧记录，保留两种精度下的差值。

## [fern_two_depths.py](scripts/fern_two_depths.py)

Finite-depth dual-Pauli thresholds for Fern's five-qubit code.

### `build(binary)`



### `sample(level, groups, per_group, seed, binary)`



### `interpolate_root(rows, groups, omit=None)`



### `jackknife(rows, groups)`



### `budget(lev)`



### `validate(rows, groups, per)`



### `calculate(groups=32, per_group=None, level=None, seed=20261218, binary=None, archive=None)`



### `main()`



## [fern_two_pauli.py](scripts/fern_two_pauli.py)

Fern--Whaley Fig. 4 and Table VII two-Pauli thresholds, without sampling.

The five-bit inner syndrome distribution comes from fern_whaley.flags.  The
outer calculation uses the Fourier entropy integral and a controlled even
moment series; paper values are comparison targets, never root initializers.

### `inner_classes(p)`

Return (multiplicity,a,b,bias_a,bias_b) after exchanging X and Z.

a,b are the joint masses of outer bit 0,1.  The biases multiply to give
the logical outer-Z parity bias conditioned on inner/outer syndromes.

### `integration_grid(step, cutoff)`

Trapezoidal weights including 1/[(1+w^2)cosh(pi w/2)ln2].

### `x_conditional_entropy(outer, p, step=INTEGRATION_STEP, cutoff=INTEGRATION_CUTOFF, details=False)`

H(X|S) by Fourier integration over the log-likelihood ratio.

### `x_conditional_entropy.values()`



### `z_parity_information(outer, p, tolerance=ENTROPY_TOLERANCE, details=False)`

I=1-H(Z|X,S), with unit-bias mass removed from the tail series.

### `logical_residual(outer, p, details=False)`

H(X,Z|S)-1=H(X|S)-I, evaluated without subtracting nearby entropies.

### `logical_conditional_entropy(outer, p, details=False)`



### `threshold(outer)`

The low-noise root on the fixed bracket, without paper initializers.

### `figure_vertices()`



### `paper_probability(y)`



### `comparison_row(method, inner, outer, paper_p, calculated_p, tolerance, source, kind, **extra)`



### `shannon_entropy(probabilities)`



### `finite_entropy(outer, p)`

Independent ordered-syndrome enumeration for small outer codes only.

### `small_scale_cross_check()`



### `integration_sensitivity(roots)`



### `calculate()`



### `write_results(output, result)`



### `plot(result, dest)`

Show the original coordinates and the signed per-vertex residual.

### `main()`



## [fern_two_resampled.py](scripts/fern_two_resampled.py)

Two-Pauli channel, fixed 5 in 84 followed by eight levels of [[5,1,3]].

### `source(reps=1)`



### `build(exe, reps=1)`



### `law(k, reps=1)`



### `draw(exe, k, g, depth=8, reps=1)`



### `validate(row, k, g, reps)`



### `simulate(folder, workers, reps)`



### `root(y)`



### `stats(rows, reps)`



### `main()`



## [fern_two_tail.py](scripts/fern_two_tail.py)

Extended Fern--Whaley two-Pauli outer-length scan, using local stable routines.

### `stable_residual(n2, p, details=False)`



### `accelerated_threshold(n2)`

Bracketed Illinois false position; retain the fixed low-noise bracket.

### `root_record(n2)`



### `suspicious_indices(records)`



### `integration_checks(records, indices)`



### `calculate()`



### `write_results(output, result)`



### `main()`



## [fern_unoptimized.py](scripts/fern_unoptimized.py)

Fern Tables III/IV: exact nonadaptive (Unoptimized) thresholds.

Only the four Unoptimized cells are in scope.  The threshold is the basin
boundary between infinite concatenation converging to identity and not doing
so, not the adaptive entropy=1 criterion.  Python's standard library suffices.

### `physical_axes(table, p)`

Return Bloch x,y,z, reusing Fern's I,X,Y,Z channel definition.

### `steane_s(x)`



### `steane_t(x, y, z)`



### `five_u(x, y, z)`



### `channel_map(code, state)`

Rahn eqs. (43)-(46), retaining all three axes.

### `iterate(code, table, p, limit=ITERATION_LIMIT)`



### `_axis_distance(code, table, root, target)`

Closest approach of the critical trajectory to Rahn's unstable axis.

### `threshold(code, table)`

High-precision bisection on the infinite-iteration basin boundary.

### `calculate()`



### `write_results(output, result)`



### `main()`



## [fern_upper.py](scripts/fern_upper.py)

Fern & Whaley Eq. (4) and the Upper rows of Tables VII and VIII.

### `residual(column, p)`



### `calculate()`



### `main()`



## [fern_whaley.py](scripts/fern_whaley.py)

Exact syndrome-entropy thresholds for Fern & Whaley Table III.

Reference: Fern & Whaley, New lower bounds on the non-zero capacity of
Pauli Channels, arXiv:0708.1597v3, Table III (p. 5) and Proposition 3
(p. 7).  The calculation is deterministic and uses no sampling.

### `channel_probs(column, p)`

Return (pI, pX, pY, pZ) for one of the three Table III columns.

### `flags(n, column, p)`

Return (multiplicity, joint P(s,L)) grouped by syndrome weight.

Pauli errors are X^x Z^z.  For the n-bit bit-flip code the syndrome is
s_i = x_i XOR x_0 (i=1..n-1), logical X is x_0, and logical Z is the
parity of z.  L is indexed by 2*x_0 + parity(z).  All syndromes are kept.

### `average_conditional_entropy(n, column, p)`

Average over all syndromes of H(logical Pauli | syndrome), in bits.

### `threshold_percent(residual, lo, hi)`

Bisect the low-noise crossing. The two endpoints must bracket zero.

### `finite_threshold(n, column)`

Solve average syndrome-conditioned entropy = 1 for p, in percent.

### `prop3_residual(p, column)`

Left minus right side of the Proposition 3 equality, in probability.

### `prop3_threshold(column)`

Return the smallest positive equality root of Proposition 3, in percent.

### `calculate()`



### `write_results(output, result)`



### `main()`



## [fern_xz_depth.py](scripts/fern_xz_depth.py)

Fern & Whaley p. 6. Independent groups of recombined 5-in-84 trees.

### `laws(p)`



### `alias(law, bits)`



### `tables(k)`



### `stamp(k, fresh=False)`



### `unit(fresh)`



### `seed_for(k, g, fresh)`



### `build(exe, fresh=False)`



### `draw(exe, k, g, depth=9, fresh=False)`



### `validate(row, k, g, fresh=False)`



### `simulate(folder, workers, fresh=False)`



### `root(y)`



### `stats(rows, fresh=False)`



### `main()`



## [fit_graphqec_matching.py](scripts/fit_graphqec_matching.py)

Run the authors' archived S15 fit on both sets of Concat-Matching counts.

### `run(parent, data)`



## [gate_budget.py](scripts/gate_budget.py)

Post hoc. Freeze the trained d=7 models and compare at the published routed count.

### `at_count(y, pred, conf, mwpm, k)`



### `online(model, x, graph, pred, expected)`

Single-shot public API loop with a prebuilt graph. Include the branch and prediction.

### `run(work, archive, output)`



## [gate_compare.py](scripts/gate_compare.py)

Rebuild the table comparisons from archived counts without ML dependencies.

### `scores(data, table, x, branch)`



### `grid_stats(g, branch)`



### `comparisons(data, references)`



### `write(metrics, output)`



## [gate_eval.py](scripts/gate_eval.py)

Matched tests, teacher agreement, batch speed and the independent MWPM grid.

### `load_model(folder, width, fit)`



### `infer(model, x)`



### `route(y, pred, confidence, fallback, threshold)`

Always score real logical flips. Teacher agreement has a different denominator of errors.

### `evaluate(model, mode, d, p, seed, stage=1)`



### `throughput(model, x)`



### `grid(mode, d, p, model=None)`



### `run(work, output)`



## [gate_run.py](scripts/gate_run.py)

Run all five steps against a pinned upstream checkout from run_experiment.py.

### `main()`



## [gate_teacher.py](scripts/gate_teacher.py)

Independently check the 50 teacher-agreement counts with the authors' own CSV evaluator.

### `check(work, upstream, archive)`



## [gate_train.py](scripts/gate_train.py)

Chongder 2607.05814v2. Use the upstream Trainer from commit 0adace6 on PYTHONPATH.

### `jobs()`



### `key(mode, d, p, seed)`



### `circuit(mode, d, p)`



### `sample(c, n, seed)`



### `stream(d, p, seed, stage)`



### `digest(*arrays)`



### `match(c, x, split=False)`



### `fit(work, job)`



## [gkp_codewords.py](scripts/gkp_codewords.py)

Gottesman, Kitaev & Preskill, PRA 64, 012310 (2001): finite-squeezed GKP codewords.

### `codeword_raw(q, Delta, kappa, alpha=math.sqrt(math.pi))`

Unnormalized wavefunction of |tilde 0>, Eq. (31).

### `norm_codeword(Delta, kappa, alpha=math.sqrt(math.pi))`



### `psi_0(q, Delta, kappa, alpha=math.sqrt(math.pi))`



### `p_plus(q, Delta, kappa, alpha=math.sqrt(math.pi))`

Fig. 2, Eq. (31): use separately normalized even and odd combs.

### `intrinsic_error_prob(Delta, kappa)`

Exact probability that |0~> is measured closer to an odd multiple of alpha than an even one.

### `gkp_asymptotic_bound(Delta)`

Eq. (38): (2 Delta / pi) exp(-pi / (4 Delta^2)).

### `mean_photon_number(Delta, kappa, alpha=math.sqrt(math.pi))`

Exact <n> = (<q^2> + <p^2> - 1)/2 for the approximate codeword |0~>.

### `mean_photon_number.dpsi(q)`



### `check_qudit_code(d=18, n=2)`

Eqs. (8)-(11): stabilizers X^6, Z^6, logical X^3, Z^3; 9 orthogonal error subspaces.

### `wigner_lattice_check(n=2)`

Eq. (28): Wigner delta signs (-1)^{s t} on q = alpha j + n alpha t / 2, p = pi s / (n alpha).

### `run(output, plot=False)`



## [glancy_knill_gkp.py](scripts/glancy_knill_gkp.py)

Glancy & Knill, PRA 73, 012325 (2006): error analysis for encoding a qubit in an oscillator.

### `p_no_error(Delta, kappa, n_leg=80)`

Eq. (24): probability that both x and p shifts of |0~> lie within [-sqrt(pi)/6, sqrt(pi)/6].

### `correct_x_shift(u1, u2)`

Eqs. (14)-(17): residual shift after x-error correction and whether a logical X occurred.

### `check_circuit_rule()`



### `integrated_window(delta)`

Independent Eq. (24) check. Integrate v analytically before u.

### `integrated_window.integrand(u)`



### `run(output, plot=False)`



## [graphqec_author_inference.py](scripts/graphqec_author_inference.py)

Run the released BB72 network or author BP+OSD settings on author DEMs.

CPU inference only; reduced shot budgets must not be labelled full reproduction.
The two methods use their respective released syndrome bases, not paired shots.

### `main()`



## [graphqec_band.py](scripts/graphqec_band.py)

Compare BB72 BP-OSD runs with the published counts, treating a shot as a cluster.

### `squares(failed, total)`

Extrema of sum(K²), with exactly failed nonzero K, each in 1..12.

### `rate_and_se(n, total, ss)`

Delta-method error for the sample mean of K, transformed to a per-round LER.

### `compare(row, seed=424242)`



### `read(path)`



### `input_digests(upstream)`

Replay only the detector sampler, not decoding. Hash complete ordered bit matrices.

### `input_matches()`



### `calculate()`



## [graphqec_bb144.py](scripts/graphqec_bb144.py)

Aggregate Hu et al. Table 1 BB144 network counts, keeping the pilot out of the budget.

### `pack(folder, per_stream)`



### `aggregate(data)`



### `compare(h)`



### `main()`



## [graphqec_bb144_full.py](scripts/graphqec_bb144_full.py)

Replay the 400,000 BB144 shot counts using the same estimator as the initial 4,000.

## [graphqec_bb72.py](scripts/graphqec_bb72.py)

Recompute the BB rows of Hu et al. Table 1 from whole-shot histograms.

### `read(f)`



### `write(f, obj)`



### `sha(path)`



### `check_hist(h, n)`



### `pack(directory, n)`



### `histogram(cache, n, dem)`



### `moments(n, total, ss, r)`

Delta method on K=wrong bits per shot. r is rmax+1.

### `comparison(code, method, h)`



### `audit(current, old)`



### `calculate(cache, source=HERE)`



### `main()`



## [graphqec_bb72_bposd_extra.py](scripts/graphqec_bb72_bposd_extra.py)

Add 320,000 independent BB72 BP-OSD shots to the locked 80,000-shot run.

Keeps the locked configuration (commit 51c4074, Z checks, p=0.005, rmax=5,
min-sum max_iter=3000, OSD-CS order 10) and uses new rank seeds 424250..424281.
Compares the combined 400,000-shot estimate with the initial-submission CSV
counts (80,000 shots, 6,116 failed blocks, 37,034 wrong logical bits).

### `sha(data)`



### `combine(old_ranks, new_ranks)`

Aggregate whole-shot histograms from locked and fresh ranks.

### `main()`



## [graphqec_bb_failures.py](scripts/graphqec_bb_failures.py)

Decompose Table 1 BB-code logical-bit error ratios (stdlib only).

### `read_json(name)`



### `summarize(n, failures, bits, k, r, hist=None)`



### `add_hist(a, b)`



### `histograms()`



### `calculate()`



### `write_csv(path, data)`



### `main()`



## [graphqec_bb_subsets.py](scripts/graphqec_bb_subsets.py)

Exhaust common arbitrary p-point deletions under the published BB selection.

### `fit(points)`



### `threshold(low, high)`



### `load(path=INPUT)`



### `evaluate(groups, ps, keep)`



### `scan(groups, ps)`



### `main()`



## [graphqec_bb_thresholds.py](scripts/graphqec_bb_thresholds.py)

Recompute published BB thresholds and scan common contiguous p windows.

### `fit(points)`



### `threshold(low, high)`



### `load(path, low_path=LOW)`



### `record(mode, lo, hi, groups)`



### `main()`



## [graphqec_bb_weights.py](scripts/graphqec_bb_weights.py)

Compare fixed BB threshold crossings under four prespecified fit weights.

### `s11(errors, shots, k, rounds)`



### `load(path)`



### `fit(points, weighting)`



### `threshold(low, high, weighting)`



### `analyze(groups)`



### `main()`



## [graphqec_bp.py](scripts/graphqec_bp.py)

Reconstruct the two classical color-code columns in Hu et al., Table 1.

### `read_rows(path)`



### `one(rows)`



### `reference(d, method)`



### `compare(d, method, shots, errors)`



### `validate_geometry(d, row)`



### `combine(d, streams)`



### `bp(d, folder)`



### `archived(d, method)`



### `analyze(folder=HERE)`



### `save(result, output)`



## [graphqec_bposd_budget.py](scripts/graphqec_bposd_budget.py)

Re-evaluate archived BB72 BP+OSD points using their published shot counts and rank seeds.

### `main()`



### `main.save(name, obj)`



## [graphqec_color.py](scripts/graphqec_color.py)

Compare TCd3 inference with the two S1 series and the three entries of Table 1.

### `rate(q)`



### `estimate(row)`



### `compare(data=DATA)`



### `main()`



## [graphqec_color_basis.py](scripts/graphqec_color_basis.py)

Change only the checks seen by BP-OSD at Table 1's noise rate.

### `main()`



## [graphqec_color_exact.py](scripts/graphqec_color_exact.py)

Evaluate the complete TCd3 Z-syndrome distribution, without Monte Carlo error.

### `distribution(bits, mechanisms)`



### `point(row)`



### `main()`



## [graphqec_color_plot.py](scripts/graphqec_color_plot.py)

Plot the S1 overlay and the BP-OSD discrepancy in units of standard error.

## [graphqec_color_s1.py](scripts/graphqec_color_s1.py)

Recover the dark blue distance-three markers from page 32 (pdftocairo SVG).

### `extract(svg)`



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

## [graphqec_d5.py](scripts/graphqec_d5.py)

Compare the TCd5 row of Table 1 and the entire Concat-Matching panel of S1.

### `estimate(k, n, d)`



### `fit(rows, field, pmax)`



### `fit.solution(beta)`



### `read(path)`



### `measured(folder)`



### `check_thresholds(folder)`

S15 has two free slopes for two code sizes. Check the crossing directly.

### `analyze(folder=HERE)`



## [graphqec_d5_nn_compare.py](scripts/graphqec_d5_nn_compare.py)

Recompute Fig. S1 comparisons from the archived TCd5 inference counts.

### `markers(svg, output)`

Adapt graphqec_color_s1's grid calibration to the d=5 crosses on the right.

### `compare(sample, refs, figure)`



### `plot(rows, path)`



### `main()`



## [graphqec_d5_nn_grid.py](scripts/graphqec_d5_nn_grid.py)

Run the 14-point Fig. S1 grid for the [[19,1,5]] GraphQEC network.

This is a fixed-weight CPU inference comparison, not a retraining run.  The
module keeps the standard-library comparison helpers importable without the
simulation environment; NumPy, PyTorch, Stim and the author checkout are loaded
only when the full simulation can actually start.

### `digest(data)`



### `utc_stamp()`



### `display_path(path)`



### `estimate(errors, shots, rounds=ROUNDS)`

Per-round logical error rate and its propagated standard error (Eq. S11).

### `choose_shots(elapsed_seconds, limit=SPEED_LIMIT, default_shots=DEFAULT_SHOTS, fallback_shots=FALLBACK_SHOTS)`



### `verdict(local_errors, local_shots, ref_errors, ref_shots, rounds=ROUNDS)`

Compare local and reference rates with the 3x combined standard error.

### `parse_reference(file, updated=False, expected_sha=None)`

Read the 14 [[19,1,5]] GraphQEC rows from an accuracy CSV.

### `parse_archived_initial(file=DEFAULT_PARTIAL)`

Read the explicitly partial archived first-release inputs, if present.

### `parse_figure(file)`

Read optional GraphQEC d=5 Fig. S1 marker readings from CSV.

Concat-Matching marker files deliberately lack the method/distance columns
required here and are rejected instead of being reused as network points.

### `verify_partial_against_initial(partial, initial)`



### `make_row(p, local, initial, v2, figure, initial_source, table1_printed=TABLE1_PRINT)`



### `build_comparison(rows_by_key, initial, partial, updated, figure, initial_source=None)`



### `summarize_statuses(comparison)`



### `version_or_none(name)`



### `environment_versions()`



### `require_packages()`



### `resolve_updated(args)`



### `checkpoint_paths(folder)`



### `inspect_inputs(args)`



### `json_default(value)`



### `write_json(path, data)`



### `write_outputs(output, metrics, comparison_rows, run_record)`



### `build_reference_state(args, info)`



### `run_provenance(args, info, refs, env, upstream=None, checkpoint=None, recovered=None)`



### `make_metrics(args, refs, provenance, rows_by_key, status, summary, notes)`



### `make_run_record(args, status, exit_code, result_text, limitations, env, info, refs, digest_inputs, point_times=None)`



### `report_blocked(args, info, started_at)`



### `validate_upstream(root)`



### `materialize_checkpoint(folder, recover)`



### `load_model(code, config_path, weights_path)`



### `build_dem(code, p)`



### `run_point(model, code, p, shots, seed=SEED, batch=BATCH, direct_check=DIRECT_CHECK, prefix_shots=None, weights_sha=MODEL_SHA, config_sha=None, parameters=PARAMETERS)`



### `run_point.summarize(n, distinct, timing_record)`



### `load_existing(output, seed)`



### `run_full(args, info, started_at, run_start)`



### `build_parser()`



### `main(argv=None)`



## [graphqec_d7_endpoint.py](scripts/graphqec_d7_endpoint.py)

Replay the rightmost d=7 GraphQEC marker in Fig. S1 (arXiv:2502.19971v2).

### `reference(path, updated)`



### `infer(params)`



### `combine(parts)`



### `compare(errors, refs)`



### `main()`



## [graphqec_d7_s1.py](scripts/graphqec_d7_s1.py)

Read Fig. S1's TCd7 network crosses and replay the endpoint from saved counts.

### `markers(svg)`



### `counts(path, updated)`



### `extract(svg, initial, updated, output)`



### `replay(folder)`



### `main()`



## [graphqec_figs1_d7_extra.py](scripts/graphqec_figs1_d7_extra.py)

Add 320,000 Concat-Matching shots for GraphQEC Fig. S1 d=7, p=0.0045.

Reuses sample_graphqec_matching.simulate with fresh seeds (start=1000, i.e.
425242..425273) and compares both the fresh 320k and the combined 400k shots
with the initial-submission count (7,101 errors in 80,000 shots).

### `main()`



## [graphqec_joint_fit.py](scripts/graphqec_joint_fit.py)

Conditional global fluctuation diagnostic for GraphQEC S1 thresholds.

### `hypergeom_cdf(total, first, second)`

Return exact-support probabilities for first-side errors conditional on total.

### `draw_support(rng, support)`



### `threshold(rows)`



### `conditional_diagnostic(series, replicates=REPLICATES, seed=SEED, local_key='original')`



### `conditional_diagnostic.quantile(q)`



### `main()`



## [graphqec_locked.py](scripts/graphqec_locked.py)

Offline BB72 nine-point single-version (locked) comparison plus five cross-version pairs.

The host re-runs the four points that originally only existed under Stim 1.16.0 /
ldpc 2.4.1 (.0035, .004, .0045, .0075) under the author-locked versions
(Stim 1.15.0 / ldpc 2.3.6) into results/graphqec-locked-20261215/raw.  Those four
points plus the five previously archived locked points form the nine-point table.
Five points (.0035, .004, .0045, .005, .0075) have both the version-A and the
locked version-B counts and are additionally compared across versions, keeping
the per-seed (per 10000-shot rank) comparison.

Standard library only.  All computation is deterministic; JSON output is finite.

### `lock_source(p)`



### `validate(folder, expected, versions)`

Read one fixed-budget folder; return (result, streams, raw record) per point.

### `schema_row()`



### `locked_row(p, d)`



### `pair_row(p, pa, pb)`



### `lock_stream(p, row, versions)`



### `pair_streams(p, pa, pb)`



### `pair_summary(pairs)`



### `pair_summary.sign(x)`



### `calculate(raw=band.ROOT / 'graphqec-locked-20261215/raw', locked=band.BAND / 'locked', neighbor=band.ROOT / 'graphqec-neighbor-20261215/raw', tail=band.ROOT / 'graphqec-tail-20261215/raw', low=band.BAND / 'raw', table1=band.BAND / 'table1', high=band.HIGH)`



### `main()`



## [graphqec_matching_grid.py](scripts/graphqec_matching_grid.py)

Compare the original np.linspace grid to the rates written in the S1 count table.

### `paired(d, rate, archived)`



### `check(src, d)`



## [graphqec_multichunk.py](scripts/graphqec_multichunk.py)

Offline BB72 low-noise five-point multi-chunk comparison, standard library only.

The host samples the five low-noise BB72 points (p=.001, .0015, .002, .0025, .003)
under the locked Stim 1.15.0 / ldpc 2.3.6 stack as consecutive 10000-shot chunks
per rank and writes them to chunks.json.  This script validates the chunks, forms
the balanced allocation used for the table (first r of eight ranks receive one
extra chunk, where q,r = divmod(shots//10000, 8)), exhausts all C(8,r) balanced
allocations for allocation sensitivity, and merges the five new points with the
archived nine-point locked table into a fourteen-point comparison.

Author per-stream chunk allocation and stopping are not public, so all samples
are fixed and none are filtered.

CLI:
  python3 -B scripts/graphqec_multichunk.py       --raw chunks.json       --locked results/graphqec-locked-20261215/metrics.json       --output dir/metrics.json

### `allocation(p)`

Balanced 8-rank allocation q,r = divmod(shots//10000, 8).

### `load_chunks(path)`

Validate and index chunks by (p, rank, index); reject gaps, extras, duplicates.

### `aggregate(chunks, keys)`



### `compare_point(p, chunks, extra_ranks)`

One balanced allocation: ranks in extra_ranks get q+1 chunks, the rest q.

### `sensitivity(p, chunks)`

Exhaust every balanced allocation; report spread and verdict counts.

### `multichunk_row(p, c)`



### `stream_rows(p, chunks)`

Per-rank aggregates under the main balanced allocation.

### `read_locked(path)`

Reuse the nine archived locked rows and their streams verbatim.

### `summary(rows)`



### `calculate(raw, locked)`



### `main()`



## [graphqec_neighbor.py](scripts/graphqec_neighbor.py)

Offline BB72 whole-stream bootstrap; does not decode or infer author error bars.

### `rate(total, shots)`

q=total/(12*shots), L=(1-(1-2q)**(1/6))/2; real branch 0<=q<=1/2.

### `multisets(n)`



### `distribution(streams)`

Equal-probability resampling of whole (error-bit total, shots) streams.

### `quantile(dist, num)`

Inverse weighted empirical CDF at num/1000, no interpolation.

### `interval(dist)`



### `independent_interval(a, b, dp)`

Exact product weights; locate percentile and snap to actual support.

Eighty floating bisections bracket the CDF jump; final selection uses
integer CDF counts at nearby actual differences, without Monte Carlo.

### `independent_interval.upper(x, av)`



### `independent_interval.count(x)`



### `streams(row)`



### `validate(folder, p, config=None)`



### `calculate(raw, locked=band.BAND / 'locked')`



### `main()`



## [graphqec_networks.py](scripts/graphqec_networks.py)

Combine complete neural prediction blocks with the classical Table 1 columns.

### `manifest()`



### `aggregate(folder, d)`



### `check(d, record)`



### `analyze(data=HERE, cache=None)`



## [graphqec_pooled_fit.py](scripts/graphqec_pooled_fit.py)

Refit the S1 Concat-Matching threshold with every archived d=7 shot.

### `grids(extra)`

Keep denominators paired with their counts before parity conversion.

### `author_fit(source, series)`



### `sensitivity(rows)`



### `compare(series, reference)`



### `main()`



## [graphqec_ranking.py](scripts/graphqec_ranking.py)

Rank and exact-test GraphQEC Table 1 color-code baselines; stdlib only.

### `s11(e, n, r)`



### `binom_two_sided(n, k)`



### `paired_bounds(n, a, b)`



### `fisher_two_sided(n, a, b)`



### `calculate()`



### `write(data, path)`



## [graphqec_statistics.py](scripts/graphqec_statistics.py)

GraphQEC v3 event statistics from fixed archived BB72 histograms (stdlib).

### `read(path)`



### `event(p, rounds=R)`



### `wilson(successes, trials)`



### `square_bounds(b, l)`



### `validate_hist(hist)`



### `statistics(n, b, l, hist=None)`



### `histograms(root, records)`



### `simulation_cells()`

Table 1 of arXiv v2 only. The supplement reports a different statistic.

### `calculate(root=ROOT)`



### `write(result, output)`



### `check_author(m, path)`

Optional check against the unmodified, pinned source module (NumPy).

### `main()`



## [graphqec_streams.py](scripts/graphqec_streams.py)

Replay detector and logical inputs for the five BB72 cross-version comparisons.

### `replay(upstream)`



### `inputs(data, version)`



### `match(folder)`



### `match.hist(*sources)`



## [graphqec_table_errors.py](scripts/graphqec_table_errors.py)

Recompute GraphQEC Table 1 error bars from published counts (stdlib only).

### `transform(q, r)`



### `derivative(q, r)`



### `x2_bounds(b, l, k)`



### `row_stats(row)`



### `archived_hist(row)`



### `calculate()`



### `write(result, output)`



### `main()`



## [graphqec_table_joint.py](scripts/graphqec_table_joint.py)

Joint same-code Table 1 comparison from archived shot counts (stdlib only).

### `rate(bits, shots, k, r)`



### `shot_se(hist, r)`



### `table(include_extension=True)`



### `write(data, output)`



## [graphqec_tail.py](scripts/graphqec_tail.py)

Offline BB72 nine-point fixed-budget comparison, standard library only.

### `finite_tree(x)`



### `archive_name(p)`

Stable logical source, independent of the location of a replay.

### `validate(folder, expected, versions)`



### `summary(rows)`



### `calculate(raw=band.ROOT / 'graphqec-tail-20261215/raw', low=band.BAND / 'raw', locked=band.BAND / 'locked', neighbor=band.ROOT / 'graphqec-neighbor-20261215/raw', high=band.HIGH)`



### `main()`



## [graphqec_threshold_counts.py](scripts/graphqec_threshold_counts.py)

Recompute the four printed thresholds from the original logical failure counts.

### `extract(path)`



### `main()`



## [graphqec_versions.py](scripts/graphqec_versions.py)

Compare TCd3 decoding releases and full-circuit Z readout with Table 1.

### `grid(rows)`



### `probability(row)`

Propagate independent faults over 12 detector bits and 1 logical bit.

### `decode(row)`



### `failure(probs, pred)`



### `changed(probs, a, b)`



### `score(row, value)`



### `analyze(folder=HERE)`



### `analyze.read(f)`



### `main()`



## [gutierrez_cat.py](scripts/gutierrez_cat.py)

Faulty Shor EC for Z-axis channels, Gutiérrez et al. 1605.03604 and 1501.00068.

### `noise(rho, qubits, b, h)`

Z probability b and imaginary I,Z cross term +ih in unnormalized Pauli basis.

### `params(theta, channel)`



### `channel_map(theta, channel='RZC', order='XXXZZZ')`



### `channel_map.measure(state)`



### `channel_map.z_block(state)`



### `decode(retained)`

Apply the reported correction and then perfect recovery, summing actual syndromes.

### `signatures(order)`



### `coefficients(order)`



### `coefficients.decode(word)`



### `coefficients.active(words, last)`



### `metrics(b, h)`

Uniform pure inputs: mean and SD of infidelity and trace distance, half diamond norm.

### `leading(channel, order)`



### `crossing(channel, distance)`

Follow the low-noise advantage out to its first sign change on a geometric mesh.

### `crossing.gap(t)`



### `compare(table, ch, observed, labels, reference, limit)`



### `figure_data(folder)`

Recover Veusz path vertices. Both PDFs share the same top and plot height.

### `figure_check(folder)`



### `run(output, folder=None)`



## [gutierrez_pseudo_thresholds.py](scripts/gutierrez_pseudo_thresholds.py)

Gutierrez, Smith, Lulushi, Janardan & Brown, arXiv:1605.03604 (2016): errors and pseudo-thresholds for incoherent and coherent noise.

### `p_on(qs, ps, n=7)`



### `kraus_to_chi(kraus)`

Normalized Pauli basis, trace(chi) = 2 for trace-preserving channels.

### `unitary_kraus(theta, axis='z')`



### `adc_kraus(gamma)`



### `polarization_kraus(p)`



### `avg_error_rate(chi)`

r = 1 - <F> = (2 - chi_00) / 3 for a qubit channel (exact Bloch-sphere average).

### `bloch_metrics(kraus, n_states=150)`

Average trace distance over Fibonacci-sphere pure states.

### `diamond_distance(kraus)`

Exact half diamond norm for the three channel families used here.

### `steane_setup()`



### `steane_rzc_chi(theta, log_basis, decoders, faulty=True)`

Exact 13-qubit pure-state simulation of Steane [[7,1,3]] EC under R_Z(theta) on data + ancillas.

### `run(output, plot=False)`



## [hhpw_circuits.py](scripts/hhpw_circuits.py)

Haah et al., Quantum 1, 31. Uniform-angle trajectories for Fig. 5.1.

### `original(source)`

Cubic Bezier endpoints, not handles or samples of the fitted power law.

### `original.coords(p)`



### `span(rows)`



### `dot(a, b)`



### `checks()`

Physical supports of stabilizers and logical X/Z representatives.

### `supports(label)`



### `subset_products(a)`

Compute every square-free product of at most 12 columns in each row.

### `projected(label, angles)`

Project product rotations onto code space, retaining coherent signs.

Angles are half-angles. Surviving J=XZ products are grouped by logical coset.
A stabilizer J(s)=X(s)Z(s) acts as +I. Distinct normal logical generators
commute and overlap evenly. Hyperbolic cross signs enter in bell_map.

### `parity(bits)`



### `normal(state, angles, label, wires)`

One logical parity measurement in the magic basis, including both control branches.

### `raw(angles)`



### `tensor_states(states)`



### `bk15(angles)`

15-to-1. Sum the 16 phases on each logical orbit (complement gives conjugate).

### `four_matrices()`

Physical [[4,2,2]] encoding with the logical Paulis of Sec. 1.2.1.

### `four_matrices.op(*ops)`



### `rotate(state, angles)`



### `four(angles)`



### `bell_map(k)`

Each logical pair maps J(a), J(b), J(a+b) to XX, ZZ, -XX ZZ.

### `hyperbolic(state, angles, label, pair)`

Two controlled swaps with common ancilla. Bell basis diagonalizes each half.

### `circuit(label, angles)`

Run one batch. Low-order bits index the earliest input states.

### `circuit.draw(k)`



### `circuit.steane()`



### `estimate(state)`

Use the orthogonal component instead of subtracting a fidelity near 1.

### `sample(label, j, nt, theta, samples, repeat=None)`



### `simulate(points, specs, samples)`



### `write_csv(path, rows)`



### `code_distance(label)`



### `resources()`

Effective order is the lesser of a final logical fault and a masked input.

The outer check incurs two faults per undetected parity violation. For
pipelined pairs, a faulty input block costs at least the four-code distance.
A last-check logical error attains the other bound, since it can be placed
entirely after the last controlled Z layer.

### `additional_checks()`

Vary both added CSS checks with the measured hyperbolic pair fixed.

### `stochastic23(p)`

Exact conditional probability in the independent Y model, for Sec. 5.3.3.

With any nonempty net support, swapping pre/post on one site pairs the
control parities. For empty support count paired faults at common sites.

### `check_outlier(rows)`

Ten fresh replicates, never pooled into the primary comparison.

### `summarize(rows, specs)`



### `plot(rows, dest)`



### `run(output, source=None, draw=False)`



## [hhpw_protocols.py](scripts/hhpw_protocols.py)

HHPW (arXiv:1703.07847v3, QIC 17, 2018): inner codes, prefactors, and uniform-angle runs.

### `gf2_basis(rows)`

Independent binary rows as Python ints (bit j = column j).

### `parse_rows(text)`



### `dual_low_weight(stab_rows, n, max_w)`

Count vectors in S^perp of each weight <= max_w via meet-in-the-middle (w<=6).

### `golay_23_weight7()`

Weight-7 codewords of the cyclic [23,12,7] Golay code (odd coset of [[23,1,7]]).

### `code4_prefactor()`

Exact 16-dim evaluation of all C(18,2)=153 double-fault events for protocol 4.

### `code4_prefactor.P(word)`



### `h_code16_prefactors()`

Weight-4 logical classes of the [16,5,8] Hadamard CSS code for protocols 16 and 20.

### `h_code16_prefactors.logical_class(x)`



### `h_code16_prefactors.bad_weight(v, j)`



### `protocol_table()`

Compute exact leading-order coefficients C for all nine protocols.

### `logical_states(S, n)`



### `simulate_steane_batch(theta, batch, rng)`

Pure-state simulation of the Steane H-measurement with uniform-angle T gates.

### `write_table(path, rows)`



### `run(output, samples=20000, seed=20261219)`



### `plot(path)`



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



## [klz_networks.py](scripts/klz_networks.py)

KLZ v1 conservative threshold accounting, with circuit-level cross-checks.

### `schedule()`

One just-in-time implementation. 0..3 cat, 4 verification, 5..8 data.

Preparations and post-operation faults are locations. Measurements have
no additional location. The verifier checks one qubit from either branch.

### `single_faults()`

Propagate every nonidentity Pauli after each scheduled location.

### `recovery(width)`

Cross halves of first attempt or cross attempts, as defined on p. 8.

### `propagated(width, extra, blocks)`

Remove cross pairs of distinct later extraction groups from each window.

### `calculate(width, memory)`



### `read_source(source)`



### `counts(paper)`



### `recurrence(totals)`



### `control(n, gate, controls, target)`

Wire 0 is the most significant bit.

### `conjugations()`



### `syndromes()`

Six commutation parities of the p. 5 checks on each correctable product.

### `syndromes.space(rows)`



### `syndromes.columns(matrix)`



### `syndromes.parity(supports, error)`



### `rotation(t)`



### `residual(a, b)`



### `examples()`

Evaluate all input amplitudes, including the borrowed qubit in Fig. 1.

### `examples.bottom(g)`



### `write_csv(path, rows)`



### `run(output, source=None)`



## [klz_thresholds.py](scripts/klz_thresholds.py)

Knill, Laflamme & Zurek (Proc. R. Soc. A 454, 365, 1998): threshold counts and overhead.

### `compute_counts()`

Recompute every macro in the TeX preamble from the network location counts.

### `min_levels(n, q, fp)`

Smallest integer h >= 1 with n*(fp)^(2^h) < q (strict inequality).

### `overhead_bound(n, q, fp, log2K=10.0)`

Asymptotic bound K^h > (log_2(n/q)/log_2(1/(fp)))^(log_2 K).

### `check_conjugation()`

Check the 9 identities in Table 2 up to global phase; report exact sign/phase.

### `write_table(path, rows)`



### `run(output)`



### `plot(path)`



## [lahiri_automorphisms.py](scripts/lahiri_automorphisms.py)

Fixed-basis gross-code affine automorphisms; Python standard library only.

### `row_basis(rows)`



### `remainder(row, basis)`



### `indices(mask)`



### `permute(mask, perm)`



### `linear_maps()`

All automorphisms of Z12 x Z6, not GL(2,Z12).

### `physical_perm(linear, swap=0, relative=(0, 0), global_shift=(0, 0))`



### `preserves(perm, rows, basis)`



### `action(perm, lx, lz)`



### `act(columns, word)`



### `enumerate_legal(xs, zs)`



### `evaluate()`



### `main(argv=None)`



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



## [lahiri_commutant.py](scripts/lahiri_commutant.py)

Exact translation-commutant diagnostic for the gross code (standard library).

### `act(rows, vector)`



### `transpose(rows)`



### `multiply(a, b)`



### `combine(rows, mask)`



### `power(a, n)`



### `move(mask, dx, dy)`



### `translation(dx, dy, lx, lz)`



### `equations(tx, ty, source=None, target=None)`

Unknown bit 12*i+j is M[i,j]; RHS occupies bit 144.

### `eliminate(eqs, n)`

RREF with row-combination provenance; exact 0=1 certificate if inconsistent.

### `cyclic(tx, ty, source, target)`

Find a polynomial annihilating source but not target by orbit elimination.

### `digest(value)`



### `evaluate()`



### `main(argv=None)`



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



## [lahiri_gross_basis.py](scripts/lahiri_gross_basis.py)

Lahiri & Marquardt v2 表 I gross 码逻辑基诊断（纯标准库、无 Stim、Py3.9 兼容）。

独立做三件事：
  1. GF(2) 验证附录 30 位 flip 与 Bravyi 式 (16)/表 7 逻辑基的稳定子、辛对偶与读数；
  2. 穷举两物理块共同的 12×6 平移与逻辑位重排，判断能否解释 010101000000；
  3. 在原始固定顺序下，求保持稳定子与逻辑辛对偶关系的最短逻辑 CNOT 基变换
     （给出 M、逆转置 M^{-T} 与核验）。

旧脚本常量用 ast.literal_eval 从 scripts/lahiri_gross.py 读取，不使用 Stim。
运行（在 directions/qec 下）：
    python3 -B scripts/lahiri_gross_basis.py --output results/lahiri-gross-basis-20261215/metrics.json

### `parity(value)`



### `joined_parity(a, b)`



### `bits(items)`



### `bitstring_of(mask, width=W)`



### `bitstring_bits(text)`



### `block(i, j)`



### `make_block(a, b)`



### `make_block.blk(i, j)`



### `checks(blk=None)`



### `logical_basis(blk=None)`

Bravyi 等 arXiv:2308.07915v2 式 (16)+表 7 的十二对逻辑算符。

### `logical_basis.translate(a, b, shifts, sign)`



### `rank_gf2(rows)`



### `invert_matrix(mask_rows, width)`

GF(2) 逆矩阵（rows 为 12 位掩码），返回逆矩阵的 12 行掩码。

### `transpose_matrix(mask_rows, width)`



### `read_flip_literal(path=SCRIPT)`



### `translated_flip(flip, a, b)`



### `syndrome(flip, lz)`



### `verify_code(flip, xs, zs, lx, lz, flip_syndrome)`



### `shortest_cnot(v_mask, t_mask)`



### `build_matrix(gates)`



### `matrix_rows_dict(rows, width=W)`



### `evaluate(script=SCRIPT, baseline=BASELINE)`



### `evaluate.compare(metric, reference, value, source='local')`



### `main(argv=None)`



## [lahiri_incidence.py](scripts/lahiri_incidence.py)

Exact CSS row-set automorphisms via three-color Tanner individualization.

### `tanner(n, xs, zs)`



### `refine(adj, left, right)`

Joint palettes prevent unrelated source/target color IDs from matching.

### `row_sets_preserved(perm, xs, zs)`



### `stabilizer(n, xs, zs, budget=20000)`



### `stabilizer.visit(a, b)`



### `transversal(xs, zs)`

The two previously found affine representatives, with 72 translations.

### `evaluate(budget=20000)`



### `main(argv=None)`



## [lahiri_logical.py](scripts/lahiri_logical.py)

Target-independent ordered CSS quotient bases; Python 3.11 standard library.

### `rref(rows, order)`



### `kernel(rows, order)`



### `remainder(row, reduced, pivots)`



### `quotient(check, stabilizers, order)`



### `combine(coefficients, basis)`



### `pairing(xs, zs)`



### `dualize(xs, zs, keep)`



### `candidates()`



### `canonical(xs, zs, order, keep)`



### `difference(a, b)`



### `evaluate()`



### `main()`



## [lahiri_normalizer.py](scripts/lahiri_normalizer.py)

Exact gross-code torus-normalizer obstruction; Python standard library.

### `image(a, b, c_, d, i, j)`



### `automorphisms()`

Homomorphism iff 6*c=0 mod12; injectivity is tested on all 72 elements.

### `orbit(matrices, v)`



### `evaluate()`



### `main(argv=None)`



## [lahiri_rm_hadamard.py](scripts/lahiri_rm_hadamard.py)

Replay Lahiri and Marquardt v2 Fig. 6, the two-ancilla Reed–Muller Hadamard.

### `circuit()`



## [lahiri_rowspace.py](scripts/lahiri_rowspace.py)

Lahiri gross 表 I：仅保持 CSS 行空间的物理重编号诊断（纯标准库，Py3.9+）。

对 X、Z 校验行空间各枚举全部重量≤6 码字（66 秩行基消元签名 + 全部≤3 元位置
子集分桶的 MITM），每个非零候选在行空间复核。若两行空间最小重量集合都恰为原
生成行，则保持行空间⟺保持行集合，完整归约到 lahiri_incidence 已完备证明的
144 个置换，固定 Bravyi 逻辑基读原 30 位 flip。

运行（在 directions/qec 下）：
    python3 -B scripts/lahiri_rowspace.py         --output results/lahiri-rowspace-20261215/metrics.json

### `low_weight_codewords(rows, n)`

Return {mask: weight} for every nonzero codeword of weight<=MAXW.

签名=单比特向量对行基的消元余项；枚举全部≤3 元位置子集后做零签名与
1+3/2+2/2+3/3+3 碰撞。重量≤6 码字总能拆成两个≤3 元部分，故完备。

### `low_weight_codewords.add(mask)`



### `row_space_preserved(perm, rows)`



### `low_weight_stats(rows, n)`



### `stabilizer_image(n, xrows, zrows, image, budget)`

row-structure 自同构搜索：源位置 0 送到目标位置 image（个体化版本）。

### `stabilizer_image.visit(a, b)`



### `refine_by_low_weight(xs, zs, x_low, z_low, n, budget)`

低重结构完整自同构群（0 的像逐位取并），再按原行空间复核筛选。

### `evaluate(budget=20000)`



### `main(argv=None)`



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

## [lahiri_standard.py](scripts/lahiri_standard.py)

Independent standard-form CSS logical basis for the Lahiri gross code.

### `remap(m, s)`



### `unmap(m, s)`



### `standard_form(primary, secondary, n=N, expect=K)`



### `basis_checks(lx, lz, xs, zs)`



### `relation(lx, lz, rx_, rz_, xr, xp, zr, zp, want_masks=False)`



### `readout_from_masks(word, masks)`



### `evaluate()`



### `evaluate.rowv(metric, ref, calc, delta, source)`



### `main(argv=None)`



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



## [lahiri_tools.py](scripts/lahiri_tools.py)

复算 Lahiri v2 图 3a 的同代配对与图 4 的破纪录率，沿用表 III 的故障仿真。

### `read_curves(path)`

以工具开关、搜索编号和代数定位整条记录，缺值保留为 None。

### `compare(a, b)`

只按图上可见的四项依次判定。高优先级一旦分胜负就停止。

### `analyze(output)`

保存所有配对，另列双方三项全零时的深度差。

## [lahiri_zen_v2.py](scripts/lahiri_zen_v2.py)

Rescore Zen's PRX Appendix M and S circuits under Lahiri v2 Table I.

### `perfect(upstream)`



### `color()`



## [lewenstein_boundaries.py](scripts/lewenstein_boundaries.py)

Lewenstein et al. (2000), Eqs. (19)–(26) and Figs. 1–2.

### `extract(folder)`

Read the four line segments of each marker directly from the original EPS.

### `reflect(w)`

B partial transpose in the tilde basis, expressed in Eq. (23) coordinates.

### `coefficients(w, k)`

e=(1,x), parity k. Diagonals a+d*x², b+h*x+f*x², coupling g*x.

### `determinant(w, k)`



### `minimum(poly)`

Sign and contact of an even-degree homogeneous form on the real projective line.

### `margin(w, contacts)`

An existing zero forces a double factor throughout the subtraction.

### `orbit(w, k, x)`

A new product contact and its C3 orbit, in the original real basis.

### `optimize(beta)`



### `extension(w, rho)`



### `scores(w, t)`



### `limits(w, b)`



### `check_products(w)`

For fixed radius det(W_e - zI) is affine in cos(3 phi). Test both ends.

### `interval(w, bounds)`

At u=t/(1+sqrt(1-t²)), the scaled state is A/u + B + C*u.

### `interval.change(t)`



### `analytical(b)`

VII.C, printed matrices in the unrotated basis.

### `compare(b)`



### `table(path, rows)`



### `plot(path, rows, comparisons)`



### `run(output, source=None)`



## [lewenstein_entanglement_witnesses.py](scripts/lewenstein_entanglement_witnesses.py)

Lewenstein, Kraus, Cirac & Horodecki, PRA 62, 052310 (2000): optimization of entanglement witnesses.

### `horodecki_rho_b(b)`

Eq. (23): 2x4 edge PPT entangled state for 0<b<1 (separable at b=0,1).

### `tilde_rho_b(b)`

Eq. (24): V_B rho_b V_B^dagger with V_B = (1/sqrt2)[(I+i*sx)_{03} + (I+i*sx)_{12}].

### `partial_transpose_b(rho, d_a=2, d_b=4)`



### `als_product_min(W, n_restarts=12, n_iter=60, seed=0)`

Alternating least squares to approximate inf_{|e,f>} <e,f| W |e,f> over unit product vectors.

### `run(output, plot=False)`



## [mek_blocks.py](scripts/mek_blocks.py)

MEK IV/V: positional blocks, full binomial marginals, rational certificate.

### `multiply(a, b)`



### `certificate()`



### `binomial(n, a)`

All n+1 probabilities, mode-centred ratios avoid tail underflow.

### `marginal(previous, m, a)`

Mixture over floor(K/m), retaining every supported count.

### `mean(distribution)`



### `finite(sequence, initial)`



### `build(budgets=(100, 1000, 10000))`



### `main()`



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



## [mek_continuum.py](scripts/mek_continuum.py)

Outward-rounded continuous MEK menu certificates (standard library only).

### `class I()`

Closed interval; each elementary operation rounds outwards.

### `I.__init__(self, lo, hi=None)`



### `I.__add__(self, x)`



### `I.__neg__(self)`



### `I.__sub__(self, x)`



### `I.__rsub__(self, x)`



### `I.__mul__(self, x)`



### `I.__truediv__(self, x)`



### `I.__pow__(self, n)`



### `interval(x)`



### `polynomial(cs, p)`



### `evaluate(s, p)`



### `certify(lo, hi, s)`



### `candidates(p, pool)`



### `run()`



### `main()`



## [mek_cz_location.py](scripts/mek_cz_location.py)

Locate the printed Fig. 8b block-3 CZ endpoint pair by exhaustive enumeration.

### `restricted(a, basis)`



### `phase_error(a, b)`



### `maps(u, code, ancilla_code)`



### `build()`



### `main()`



## [mek_envelope.py](scripts/mek_envelope.py)

Fixed-input MEK target envelopes; Python standard library only.

### `poly(cs, p)`



### `step(p, letter)`



### `schedule(s, p)`



### `best(paths, target)`



### `search(p, low=LOW)`



### `envelope(p, low=LOW, high=Decimal(1))`



### `run()`



### `main()`



## [mek_exponents.py](scripts/mek_exponents.py)

High precision check of MEK small-error asymptotic exponents (standard library).

### `poly(cs, x)`



### `round_data(kind, p)`



### `a_leading(p, rounds)`



### `compute()`



### `evaluate()`



### `main()`



## [mek_fixed_points.py](scripts/mek_fixed_points.py)

Exact-rational MEK fixed-point and printed-circuit interval analysis.

### `trim(a)`



### `add(a, b)`



### `scale(a, k)`



### `mul(a, b)`



### `sign_at(poly, x)`



### `variations(signs)`



### `roots_unit(poly, bits=90)`

Descartes suffices for the fixed data. Return isolated intervals in u=2p.

### `bernstein_to_t(coeff)`



### `fixed_poly(err, acc)`



### `canonical(value)`



### `load_rows()`



### `main()`



## [mek_identities.py](scripts/mek_identities.py)

MEK v1 Figs. 8 and 2: exhaustive complex matrix comparisons, stdlib only.

### `identity(n)`



### `circuit(n, columns)`

Rows top to bottom = most to least significant bit. Columns chronological.
Each gate is (name,target[,control]); controlled target glyph is not a solo gate.

### `multiply(a, b)`



### `dagger(a)`



### `compare(a, b)`

a = phase*b, using one common phase over ALL matrix entries.

### `kraus(u, sign)`

<X=sign| U |+>, leaving all four data inputs unconstrained.

### `code_basis()`



### `row(name, a, b, expected_equal=True)`



### `build()`



### `main()`



## [mek_joint_bound.py](scripts/mek_joint_bound.py)

Exact final-display constraints for the eight prefix edges of MEK Table I.

### `windows(row, cost_mode, err_mode)`



### `joint(letter, previous, following)`



### `evaluate(data)`



### `rectangle(data)`



### `read()`



### `main()`



## [mek_journal.py](scripts/mek_journal.py)

Compare MEK Table 1, curves and circuits in QIC 13, 195–209.

### `extract(pdf, source, reference)`

Match decoded drawing operators, including Fig. 6 inside two wrappers.

### `extract.drawing(page, *names)`



### `check_circuits(columns)`



### `check_circuits.delta(a, b)`



### `section(points, p=0.01)`

Interpolate a log-log plot at the chosen input and bound the readout using the stroke width.

### `section.q(t)`



### `best(paths, target, candidates)`



### `simulate(source, ref)`



### `simulate.solutions(q)`



### `simulate.stats(values, fig)`



### `main()`



## [mek_leading.py](scripts/mek_leading.py)

MEK Table I cross-check: exact polynomials vs leading-error-term models.

arXiv:1204.4221v1, Section III gives u(p)=9p^2-56p^3+... for the 10->2 code
(A) and e=u/a.  The leading-error hypothesis replaces each round's error map
by its leading term (9 p^2 for A, 35 p^3 for the 15->1 code B), keeps the
exact acceptance rates and the shared cost rule, and is compared row by row
against the fixed ten rows of Table I at p=0.01 (baseline: the shortest pure-B
sequence whose output error is <= the row's, as the protocol specifies).

Five pre-specified variants (no per-row rule choice):
  exact        A and B error maps exact.
  lead         A and B error maps replaced by their leading terms.
  a_lead       A leading, B exact.
  b_lead       A exact, B leading.
  err_col_lead only the reported error column uses the unified leading values;
               cost, baseline selection and factor stay exact.

Cross-check of the same hypothesis against the recovered original Fig. 5 and
Fig. 6 curves (archived coordinates): counts how many points fall within the
same half-line-width tolerances under the exact and the leading error maps.

Pure Python 3 standard library.  Writes metrics.json and comparison.csv into
--outdir; no network, no third-party modules.

### `poly(coeffs, x)`



### `bwracc(p)`



### `error_map(letter, model, p)`

Output conditional error of one round given input error p.

### `acceptance(letter, p)`



### `schedule(seq, a_model, b_model)`

Return (final_error, cost).

Cost always uses the exact acceptance evaluated at the input error of each
round; the error stream is exact/lead per the variant.

### `display_error(e)`

One significant figure, round half up (protocol display rule).

### `round_sig(x, n)`



### `half_unit(v)`



### `load_paper()`



### `baseline(error, a_model, b_model)`



### `evaluate(seq, paper, a_model, b_model, err_col=False)`

Row comparison for one variant.

err_col=True (err_col_lead): the reported error column is driven by the
unified leading recursion, while cost, baseline selection and factor stay
on the exact model.  All other variants use one error model throughout.

### `figure_crosscheck()`

Exact vs leading error maps against the archived Fig. 5/6 values.

### `figure_crosscheck.run(fname, logaxis)`



### `decimal_log10(x)`



### `leading_witnesses()`

Leading coefficient of u_A and u_B from the exact polynomials.

### `main()`



## [mek_partial_pairs.py](scripts/mek_partial_pairs.py)

MEK two-round partial sibling matching enumeration.

### `costs(k, a1, a2, target)`



### `costs.account(parents)`



### `partial_matchings(items, k)`



### `block(pair_probs, pairs)`



### `summarize(k, pair_probs, a1)`



### `summarize.record(x)`



### `build()`



### `main()`



## [mek_postselection.py](scripts/mek_postselection.py)

MEK actual encoded inputs, joint postselection, exact error enumeration.

### `gate(state, matrix, target, control=None)`



### `run_block(label, error=0)`



### `run_block.ch(target, bit)`



### `evaluate(sums, n, p)`



### `enumerate_block(label, n)`



### `polynomial(coeffs, p)`



### `build()`



### `main()`



## [mek_precision.py](scripts/mek_precision.py)

High-precision recomputation of Table I (arXiv:1204.4221v1) and a
pre-specified grid of intermediate-rounding hypotheses.

Continuation of results/mek-20261214/protocol.md.  The published numbers are
read from that run's table1.csv (Git kept); every quantity is recomputed here
independently at Decimal precision with the exact polynomial channels.

Pure Python 3 standard library only (argparse, csv, json, decimal).

### `poly(coeffs, x)`



### `a_step(p)`

Single A round: return (single-output wrong, accepted) in p.

### `b_step(p)`

Single B round closed form (15 -> 1) used by the prior protocol.

### `round_sig(x, n, mode)`



### `round_dec(x, d, mode)`



### `display_error(e)`

One significant figure, round half up (the protocol's display rule).

### `half_unit(v)`

Half of the last printed digit of a Decimal like the paper's '3.0'.

### `schedule(seq, p, hyp=None)`

Return (final error, cost) for a sequence, optionally applying hyp.

hyp is a dict with keys target/mode/n/rounder, where rounder is 'sig'
(significant digits) or 'dec' (decimal places); None means exact.

### `pure_baselines(hyp=None, maxlen=4)`



### `row_factor(seq, hyp, baselines)`



### `load_paper()`



### `evaluate(seq, paper, hyp=None)`



### `grid_hypotheses()`



### `inv_monotone(f, target)`

Invert a strictly increasing f on [MIN_P, MAX_P].

### `row_intervals(seq, paper)`

p-intervals permitted by one row's reported cost and error (exact model).

cost in [C-0.05, C+0.05]; error displayed as one significant figure, under
the round-half-up convention and (alternatively) the truncation convention.

### `row_intervals.cost(p)`



### `row_intervals.error(p)`



### `monotone_ok(seq)`

Sample cost and error on a grid as a numerical sanity check.

### `common_p(paper)`



### `separators()`

Rational witnesses for the monotone AA and B rows. See report for proof.

### `separators.step_a(p)`



### `main()`



### `findings(grid)`

Condense the grid scan into the statements used by the report.

## [mek_prefix_cost.py](scripts/mek_prefix_cost.py)

Invert MEK Table I rounding bands to a shared input-p interval.

### `inverse(seq, axis, band)`

Invert a monotone output on p in [0,.5] by double-precision bisection.

### `inverse.value(p)`



### `invert_band(value, band)`



### `root(fn, target, lo, hi)`



### `intersect(intervals)`



### `minimal_empty(rows)`



### `table_rows()`



### `figure_switches()`



### `build()`



### `main()`



## [mek_printed.py](scripts/mek_printed.py)

Exhaustive ten-resource comparison of printed Fig. 8b circuit 3 and Fig. 4.

### `enumerate_weights(circuit)`



### `evaluate(coeff, p)`



### `build()`



### `main()`



## [mek_repaired.py](scripts/mek_repaired.py)

Exhaustive Fig. 4 embedding with only the located Fig. 8b CZ endpoint fixed.

### `to_weight_basis(poly)`

Convert coefficients of p**j to coefficients of p**w*(1-p)**(N-w).

### `to_power_basis(weights)`

Expand the weight basis directly in powers of p.

### `enumerate_circuit(label)`



### `evaluate(coeff, p)`



### `build()`



### `main()`



## [mek_rounds.py](scripts/mek_rounds.py)

Table I free-prefix one-round consistency; Python 3 standard library only.

### `poly(coeffs, p)`



### `step(letter, p)`

Exact (single-output conditional error, acceptance).

### `advance(letter, state)`



### `schedule(seq, state=(F('0.01'), F(1)))`



### `error_bin(text)`



### `factor_bin(text)`



### `overlap(a, b)`



### `inside(x, bounds)`



### `image(letter, error, cost)`

Endpoint image on [0, 1/2]; monotonicity established in report.

### `load()`



### `baseline(state, pure)`



### `record(kind, seq, axis, printed, value, bounds, **extra)`



### `witness(table, pure)`



### `build()`



### `clean(value)`



### `main()`



## [mek_siblings.py](scripts/mek_siblings.py)

Two-round joint-output MEK sibling-block enumeration (Python stdlib only).

### `categories(values)`

Unnormalised [00,01,10,11] from accepted first/second/either events.

### `responses()`



### `first_pair_distribution(p)`



### `shared_parents(pair, table)`

Contract the two responses with a product of sibling-pair laws.

### `pairings(items)`



### `summarize(joint)`



### `paired_block(pair_probs, pairs)`

One 10-input block with five sibling pairs among its input positions.

### `two_block_result(single, accept)`



### `independent_block(pin)`



### `build()`



### `build.pair_record(item)`



### `build.hit(x)`



### `main()`



## [mek_switches.py](scripts/mek_switches.py)

Offline Fig.7 inversion, interval sensitivity and Table I comparison.

### `invert(value, axis, origin=None, span=None)`



### `interval(value, axis, radius=QUANTUM, calibration=False)`



### `overlap(a, b)`



### `error_bin(e)`



### `ratio_interval(a, b)`



### `collect()`



### `analyze(rows)`



### `main()`



## [mek_table_chain.py](scripts/mek_table_chain.py)

Exact shared-prefix Table I replay and a minimum-conflict certificate.

### `states_at(sequences, p)`



### `compare(table, p)`



### `certificate(table)`



### `main()`



## [mek_truncation.py](scripts/mek_truncation.py)

MEK Table I: uniform small-parameter Taylor-truncation approximations.

arXiv:1204.4221v1 Section III (u=9p^2-56p^3+..., e=u/a) and Section V Table I
at p=0.01.  Prior work (mek_leading) showed the leading-error-term hypothesis
explains the error column but leaves the AAAA cost outside 0.05.  This script
exhaustively tests *uniform* Taylor-order truncations of the acceptance rate
(n_acc) and the conditional error rate (n_err), applied to all ten rows.

Two truncation styles per (n_acc, n_err):
  per_round  each round uses Taylor polynomials of that round's acceptance and
             error map in the input error, recursed with Decimal at p=0.01;
  whole      exact E(p)/C(p) formal power series, then C truncated at n_acc and
             E truncated at n_err before evaluating at p=0.01.

Exact-model baseline as primary factor check, same-scheme baseline secondary.
Cost/error/factor against Table I with original tolerances; Fig. 7 menu
cross-check from the archived DistPlot coordinates.

Pure Python 3 standard library; writes metrics.json (--output PATH) and
comparison.csv beside it; no network, no third-party modules.

### `zpow(n, i)`



### `b_polys()`

Return (wrong, accept) polynomials of the 15->1 code B in p.

### `series_mul(a, b, limit)`



### `series_inv(a, limit)`



### `series_compose(f, g, limit)`

f(g(p)) truncated to degree `limit`; requires g[0] == 0.

### `series_div(num, den, n)`

num/den as a power series to degree n; den[0] != 0.

### `map_series()`



### `frac_to_dec(x)`



### `polyval(coeffs, x)`



### `series_for(seq)`

Exact E(p) and C(p) series for a sequence, to degree SERIES_DEG.

### `leading_orders()`



### `per_round(seq, n_acc, n_err, p=P0_DEC)`

Taylor-truncated recursive maps in the per-round input error, Decimal.

### `whole(seq, n_acc, n_err, p=P0_DEC)`

Exact E(p)/C(p) series truncated at n_err/n_acc, evaluated at p.

### `bwracc_dec(p)`



### `exact_rec(seq, n_acc=None, n_err=None, p=P0_DEC)`

Exact model reference recursion (no truncation), Decimal arithmetic.

### `scheme_fn(mode)`



### `load_paper()`



### `round_sig(x, n=1)`



### `display_error(e)`



### `half_unit(v)`



### `exact_baselines()`



### `same_scheme_baseline(fn, n_acc, n_err, row_error)`



### `evaluate_row(fn, seq, n_acc, n_err, paper)`



### `load_fig7()`



### `fig7_crosscheck(fn, n_acc, n_err, fig_cost, fig_err)`



### `to_row(rec, mode, n_acc, n_err, paper)`



### `to_row.g(k)`



### `summarize(recs, paper)`



### `main()`



## [mek_wiring.py](scripts/mek_wiring.py)

Exhaustive one-endpoint rewiring of printed MEK Fig. 8b circuit 3.

### `columns_with_edit(columns, col, gate_i, endpoint, wire)`



### `restrict(a, basis)`



### `maps(u, code, ancilla_code)`



### `build()`



### `main()`



## [nbp_sectors.py](scripts/nbp_sectors.py)

Stratified X/Z BP baseline for Liu–Poulin Fig. 2.

### `logical_checks(graph)`

Select both quotient generators using binary rank.

### `classify(residual, graph, checks)`



### `legacy_checks(graph)`

Parallel loops used by the archived L=8 readout, before binary rank selection.

### `sector(graph, draws, seed, epsilon)`



### `sector_estimate(counts, mass)`

Estimate class probabilities and their multinomial covariance.

### `joint_estimate(x, z, cx, cz)`

Use class priority over independent sectors, propagating sampling error.

### `summary(rates, covariance)`



### `main()`



## [nbp_toric.py](scripts/nbp_toric.py)

Independent simulation of Liu & Poulin, arXiv:1811.07835v2, Fig. 2.

Neural belief-propagation decoding of the toric code: BP message passing
on the error Tanner graph is generalized with per-iteration trainable
weights and biases (paper Eqs. 1-8).  All weights are initialized to 1 and
biases to 0, which reduces NBP to exactly the standard BP algorithm.
Weights are shared by translation G = (2i, 2j): one scalar per
(orientation, x mod 2, y mod 2) edge class per iteration (inferred
sharing; the paper's Fig. 3 uses the same G).

Error model and decoding (paper Sec. "Toric code"): independent X and Z
errors at rate p_err are decoded separately.  X errors are detected by
the plaquette (Z) stabilizers, syndrome s = H_Z e; decoding succeeds when
e + e_inf lies in the span of the star (X) stabilizers, equivalently
H_Z (e + e_inf) = 0 with even overlap on both Z-logical loop strings.
Z errors use the dual graph (checks = stars, stabilizer span =
plaquettes, dual logical strings).

Loss (paper Eq. 8): L = sum_i f(sum_k C_ik (e_k + sigma(mu_k))) with
f(x) = |sin(pi x / 2)| and C = [H_check; logicals], weighted over the
Nc = 25 message cycles.  Training minibatches: 120 patterns drawn from 6
physical error rates uniform in [0.01, 0.05]; learning rate 2e-4; ~10000
minibatches.  Tested at p_err = 0.01 (Fig. 2).

Failure taxonomy (paper Sec. "Toric code"):
* flagged: decoding leaves a non-trivial syndrome;
* unflagged: syndrome-free but a logical string has odd overlap;
* degenerate success: e + e_inf is a non-zero stabilizer (Fig. 2c).

The paper does not publish random seeds; fixed seeds are used.

### `h_var(l_size, d, x, y)`



### `tanner_from_checks(l_size, check_faces, face_offset)`

Build a Tanner-graph dict from a list of check faces.

check_faces: list of (dir, ex, ey) edge triples per check; the check
index is its position.  face_offset (cx0, cy0) gives each check a
geometric centre for the weight-sharing classes.

### `_gf2_rref(M)`

Reduced row echelon form of a binary matrix (rows as equations).

### `_gf2_ker_basis(M)`

Basis of {x : M x = 0} over GF(2).

### `_gf2_in_span(basis_rows, vec)`

True if vec lies in the GF(2) span of basis_rows.

### `_logical_reps(ker_of, independent_of)`

Extend the checks by two independent rows over GF(2).

### `toric_graphs(l_size)`

Return (graph_x, graph_z): Tanner graphs for X- and Z-error decoding.

Both share the same stabilizer/logical data; graph_x has stabilizer span
= stars, graph_z has stabilizer span = plaquettes.  The logical test
vectors are computed by GF(2) linear algebra (any independent pair from
the right quotient spaces characterizes the stabilizer span exactly).

### `class NBP(torch.nn.Module)`

Weighted BP with per-iteration per-class scalar weights and biases.

### `NBP.__init__(self, graph, cycles=CYCLES, n_classes=8)`



### `NBP.forward(self, prior, syndrome)`

prior, syndrome: (batch, n_vars) / (batch, n_checks) float.

Returns soft posteriors sigma(mu) of shape (batch, cycles, n_vars).

### `sample_errors(rng, n, p, n_vars)`



### `decode_stats(graph, posts, errors)`

Classify decoding outcomes from soft posteriors (batch, n_vars).

### `bp_decode(graph, priors, synds, cycles=CYCLES, epsilon=EPSILON)`

Pure-numpy BP (all weights 1, biases 0); returns soft posteriors.

### `run_decoder(graph, model, n_samples, p, seed, batch=4000)`

Decode n_samples error patterns with BP (model=None) or NBP.

### `train(graph, seed=SEED, batches=TRAIN_BATCHES, minibatch=MINIBATCH)`



### `counts_to_rates(c)`



### `add_counts(a, b)`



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



## [plot_graphqec_bb72.py](scripts/plot_graphqec_bb72.py)

Plot per-round comparisons beside the distribution of errors within a shot.

### `plot(folder)`



## [plot_graphqec_d5.py](scripts/plot_graphqec_d5.py)

Plot the five Concat-Matching series and signed deviations in S1.

### `plot(folder)`



## [plot_graphqec_d7.py](scripts/plot_graphqec_d7.py)

Plot all published d=7 markers, showing only the two locally sampled rates.

### `plot(folder)`



## [plot_graphqec_networks.py](scripts/plot_graphqec_networks.py)

Render the Table 1 comparison, showing both the estimates and the sampling test.

### `plot(folder)`



## [plot_graphqec_versions.py](scripts/plot_graphqec_versions.py)

Compare both public count tables against both physical circuits.

### `plot(folder)`



## [plot_neutral_atom_decoding.py](scripts/plot_neutral_atom_decoding.py)

从已有逐记录输出重画作者归档 Fig. 2d；不重新推理或训练。

直接执行 SurfaceCodeAnalysis.ipynb cells 16/19/21/23，保留原分组、
聚合、标准误及图例。图中 Bare ML/ML w loss 对应 Hybridbare/Hybrid。

### `main()`



## [plot_neutral_atom_loss.py](scripts/plot_neutral_atom_loss.py)

Reuse saved author-model predictions for the archive Fig. 2e loss curves.

### `main()`



## [plot_qec_comparison.py](scripts/plot_qec_comparison.py)

Compare the archived BB72 version and surface-code seed studies to their sources.

### `surface(rows)`



### `bb72(rows)`



### `bb72.values(name)`



## [plot_smith_versions.py](scripts/plot_smith_versions.py)

Draw the published-rate comparison and signed errors from the archived CSV.

### `draw(source, destination)`



## [plot_zen_surface_layouts.py](scripts/plot_zen_surface_layouts.py)

Plot paper markers and simulations without filling unreadable points.

### `plot(folder)`



### `plot.rate(name)`



### `plot.rate.poly(key)`



## [prepare_neutral_atom_archive.py](scripts/prepare_neutral_atom_archive.py)

展开固定 Zenodo 作者归档并记录源码、数据和权重的 SHA-256。

先下载 DOI 10.5281/zenodo.15685795 的 Zenodo.zip，再传入本脚本。
只取 Python 源码、NPZ、checkpoint 和主 Notebook，不运行归档中的程序。

### `main()`

确认官方 ZIP 身份后展开需要的文件；默认存入忽略跟踪的上游目录。

## [rahn.py](scripts/rahn.py)

Exact concatenated-code thresholds from Rahn, Doherty, and Mabuchi (2002).

Scope: the ten Table I entries and the in-text lowest-order estimates on
pp. 8-11 of quant-ph/0206061v1.  The channel is the independent symmetric
depolarizing channel with Bloch eigenvalues

    x = y = z = exp(-gamma*t) = 1 - 4*p/3,

where p is the total error probability, so p = 3*(1 - exp(-gamma*t))/4.

Only the Python standard library is used.  The command line writes metrics.json
at --output and comparison.csv in the same directory.  No training, sampling,
or author code is involved.

### `_probability(x, name='x')`

Validate a probability or channel eigenvalue in [0, 1].

### `shor_p(x)`

Shor single-level X recursion P(x) = 3*x**3/2 - x**9/2.

### `shor_r(z)`

Shor single-level Z recursion R(z) = (3*z/2 - z**3/2)**3.

### `shor_prime_xy(x)`

Even-level Shor' X recursion, R(P(x)), after single-level swap.

### `shor_prime_z(z)`

Even-level Shor' Z recursion, P(R(z)), after single-level swap.

### `steane_s(x)`

Steane recursion S(x) = 7*x**3/4 - 3*x**7/4.

### `five_qubit_u(x)`

Five-qubit symmetric-axis recursion U(x) = 5*x**3/2 - 3*x**5/2.

### `interior_fixed_point(fn, samples=4096)`

Find the interior unstable fixed point of an increasing recursion.

The recursion maps the channel eigenvalue x in [0, 1] to the next-level
eigenvalue.  The fixed points x=0 and x=1 are excluded; the required
interior root is where fn(x)-x changes from negative to positive.  A
bracketed bisection then refines it to floating-point resolution.

### `fixed_point_and_gamma(fn)`

Return (x_star, gamma*t*) with x_star = exp(-gamma*t*).

### `p_threshold_from_gamma(gamma_t)`

Convert gamma*t to total error p = 3*(1 - exp(-gamma*t))/4.

### `x_to_p(x)`

Convert a channel eigenvalue x to total depolarizing error p.

### `_comparison(condition, paper, calculated, tolerance, group, source, metric, units)`



### `calculate()`

Compute all selected comparisons without using reference values.

### `write_results(output, result)`

Write metrics.json at output and comparison.csv beside it.

If output has no .json suffix it is treated as a directory containing
metrics.json.  The metrics payload never records the output path.

### `main(argv=None)`



## [rahn_curves.py](scripts/rahn_curves.py)

Recompute Rahn, Doherty and Mabuchi v1 figures 3--6 exactly.

The input is the complete set of integer MATLAB EPS vertices extracted in
references/rahn-v1/curves.csv.  Only plotting needs Matplotlib. There is no
fitting, sampling, translation, point removal, or tolerance adjustment occurs.

### `class ReferencePoint()`



### `_eigenvalue(value)`

Return a finite Pauli eigenvalue in its physical interval [-1, 1].

### `_channel(values)`



### `bit_flip(values)`

Equation (38): the three-bit bit-flip code map bf([x,y,z]).

### `phase_flip(values)`

Equation (39): the three-bit phase-flip code map pf([x,y,z]).

### `shor(values)`

Equations (40)--(41): Shor encoding is pf after bf.

### `z_map(z)`

The symmetric Shor Z-axis map R(z) = (1.5*z - 0.5*z**3)**3.

### `height(figure)`



### `tolerance_units(figure, curve)`

The protocol's original half-line-width tolerance, in EPS units.

### `calculated_value(figure, curve, index)`

Evaluate one named curve at its original, untranslated grid index.

### `load_reference(path=DEFAULT_REFERENCE)`

Read and validate every expected EPS vertex without dropping duplicates.

### `compare(reference_path=DEFAULT_REFERENCE)`

Return compact metrics and all full-precision per-point comparisons.

### `write_results(output, metrics, rows)`

Write compact JSON and a separate complete, round-trippable CSV.

### `plot_results(path, rows)`

Plot each calculation and a legible subset of the original vertices.

### `main()`



## [read_graphqec_matching.py](scripts/read_graphqec_matching.py)

Read the d=5 through d=11 closed markers on the lower left of S1 (Poppler 26.06).

### `extract(svg)`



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



## [read_smith_rates.py](scripts/read_smith_rates.py)

Read Smith & Smolin Fig. 1 from the v2 MATLAB PostScript source.

### `vertices(lines)`



### `extract(eps, dest)`



## [read_smith_versions.py](scripts/read_smith_versions.py)

Extract only the figure coordinates from the authors' sources, without running EPS.

### `source(path, tex)`



### `paths(pdf, page)`



### `segments(path)`



### `extract(v1, v2, pdf)`



## [read_zen_surface_layouts.py](scripts/read_zen_surface_layouts.py)

Read only the cyan circles and magenta triangles in Zen et al. Fig. 21.

### `center(image, x, x0, acceptance, circle)`

Match a marker on its visible area only. Pixel indices denote centers.

### `read(paths)`



## [repetition_exact.py](scripts/repetition_exact.py)

Additional d=3 check for the same five fits. Sum all detector and observable patterns.

### `distribution(p)`



### `check(records)`



### `check.error(pred)`



## [repetition_neural.py](scripts/repetition_neural.py)

Retrain the repetition-code decoders of Jarapla & Gundu (IJSRCSE 14(5), 914).

### `memory(d, p)`



### `sample(d, p, n, seed)`



### `split(y, seed, fit80=False)`



### `class Sequence(nn.Module)`



### `Sequence.__init__(self, name, d)`



### `Sequence.forward(self, x)`



### `network(name, d)`



### `threshold(probs, labels)`

Strict > cut. Sweep groups of tied probabilities together, highest cut first.

### `predict(net, x)`



### `fit_model(name, d, x, y, fit, val, seed)`



### `metrics(y, pred, probs=None)`



### `fingerprint(x, y)`



### `evaluate(x, y, matching, nets, info)`



### `matcher(d, p)`



### `train_case(job)`



### `jobs(work)`



## [repetition_report.py](scripts/repetition_report.py)

Score the saved fits, time warmed-up single-thread decoders, compare with Tables 3/7/9/10 and Figs. 7/8.

### `latency(work, d, run, paired=False)`



### `compare(records, times)`



### `collect(work)`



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



## [sample_ed8a_correlated.py](scripts/sample_ed8a_correlated.py)

Replay fixed ED8a detector batches and decode each shot twice.

### `sample(old, cache=None)`



### `main()`



## [sample_graphqec_bb144.py](scripts/sample_graphqec_bb144.py)

Generate BB144 Z-basis BP-OSD counts for the original Table 1 budget.

### `run(rank, out)`



### `main()`



## [sample_graphqec_bb144_nn.py](scripts/sample_graphqec_bb144_nn.py)

Reproduce the v2 BB144 neural row in 16 fixed, independently resumable streams.

### `load_model(root, weights)`



### `predict(model, detectors, batch)`



### `probe(model, detectors, device)`



### `run(args)`



## [sample_graphqec_bb72.py](scripts/sample_graphqec_bb72.py)

Decode one fixed BB72 release-sized sample. Only prediction is partitioned.

### `network(code, config, checkpoint)`



### `run(root, checkpoint, out, workers, rank)`



### `main()`



## [sample_graphqec_bp.py](scripts/sample_graphqec_bp.py)

Replay the last three Table 1 color-code BP-OSD cells, one fixed stream per rank.

### `corrected(d)`



### `corrected.build(basis)`



### `run(d, rank)`



## [sample_graphqec_color.py](scripts/sample_graphqec_color.py)

Replay the three TCd3 decoders on the initial release's common grid.

### `digest(data)`



### `reference(file, updated=False)`



### `load_network(code, root, path)`



### `decoder(method, code, dem, model)`



### `decoder.decode(s)`



### `sample(method, dem, shots, decode, cache)`

Memoize predictions only. Never collapse the sampled logical truth.

### `main()`



## [sample_graphqec_d5.py](scripts/sample_graphqec_d5.py)

Independent distance-five check of Table 1 with full idle noise.

### `network(zx, folder)`



### `run(method, folder)`



### `run.build(b)`



### `main()`



## [sample_graphqec_idle.py](scripts/sample_graphqec_idle.py)

Keep the full physical TCd3 circuit when reading only Z detectors.

### `fill_idles(circuit)`

Only change idle lists within CX layers. Keep SPAM and readout unchanged.

### `project_z(circuit)`



### `point(row)`



### `point.circuit(b)`



### `main()`



## [sample_graphqec_large.py](scripts/sample_graphqec_large.py)

Frozen Table 1 color-code network inference in restartable contiguous blocks.

### `network(code, path, d)`



### `run(d, folder, out, workers, rank)`



### `main()`



## [sample_graphqec_matching.py](scripts/sample_graphqec_matching.py)

Run Concat-Matching on the S1 grids and the Table 1 subset.

### `simulate(d, p, shots, start=0)`



### `initialize(root)`



### `extend(a, root)`



### `main()`



## [sample_graphqec_multichunk.py](scripts/sample_graphqec_multichunk.py)

Collect the five BB72 multi-chunk histograms with the locked author decoder.

### `decoder_for(upstream, p)`



### `predict(decoder, syndrome)`

Run upstream jobs in rank order without a second layer of process pools.

### `check_decoder(upstream)`



### `collect(job)`



### `main()`



## [sample_graphqec_release.py](scripts/sample_graphqec_release.py)

Compare BB circuits at two revisions and replay the initial BB72 stopping rule.

### `stopping(root, dem)`



### `circuits(root, revision)`



## [sample_graphqec_versions.py](scripts/sample_graphqec_versions.py)

Replay the published BP worker on the full TCd3 syndrome space.

### `evaluate(row, limit, override=None)`



### `main()`



## [shor_bisection.py](scripts/shor_bisection.py)

Shared bisection stopping-rule diagnosis for Shor–Smolin Table II.

### `bisect_states(k, bracket)`



### `rounded(f)`



### `scan(curves)`



### `scan.matching(choose)`



### `main()`



## [shor_branches.py](scripts/shor_branches.py)

Amplitude-level audit of Shor–Smolin eqs. (4)–(7), k=4.

The Bell transfer is derived by applying physical bilateral CNOTs to four
computational-basis amplitudes and projecting the target pair's measurements.

### `amplitude_cnot_mapping(source_name, target_name)`

Return (measurement parity, source Bell label) probabilities by amplitudes.

### `label_prediction(source_name, target_name)`



### `audit_all_inputs()`



### `werner(f)`



### `update(source, f, branch)`

Physical target Bell pair W, bilateral CNOT, measure target parity.

### `entropy(probs)`



### `equations(state, f, b)`

Compare unnormalized probabilities. Eq. 7 is read on the diagonal.

### `run(f=0.8)`



### `run_entropy_only(f)`



### `write_outputs(output_path, result)`



### `main()`



## [shor_chart.py](scripts/shor_chart.py)

Shor & Smolin v2: test a shared rendering grid against Fig. 3 and Table II.

### `extract(eps)`

Pick start and end of each actual stroked path, before frame clipping.

### `step_interval(nodes)`

Assume one segment per f interval and an exact right endpoint.

### `evaluate_nodes(joins)`



### `ordered(k, targets, outside)`



### `compare_paths()`



### `thresholds()`



### `fixed_fraction()`

Exact exclusion for G (first strictly positive sample), Q=G-lambda*h.

### `save_csv(path, rows)`



### `main()`



## [shor_common_roots.py](scripts/shor_common_roots.py)

Reconcile two printed threshold tables and check the claimed gain.

### `sha(blob)`



### `source_info(archives)`



### `gaps(first, second)`



### `rate_interval(k, f)`



### `compare(info)`



## [shor_dashes.py](scripts/shor_dashes.py)

Compare Fig. 3 even-k dash midpoints with the fixed limited-spline polyline.

### `projection(point, a, b)`



### `polyline(k, outside=False)`



### `analyze(line, targets)`



### `compare()`



### `main()`



## [shor_display.py](scripts/shor_display.py)

Recover Table II grids using outer bounds and exact decimal ties.

### `feasible(data)`

Closed relaxation in x=10^6(f−.81). Return all candidate (h,phase) cells.

Use the first and last root as anchors. Let A be the first selected
point. Each other selected point is A+j*h, with the last at j=N.
Eliminate A by comparing every lower bound against every upper bound.
Using closed intervals even at odd last digits can only add candidates.

### `feasible.visit(todo, low, high, lower, upper)`



### `recover(data)`



### `first_positive(k, h, phase)`

Scan in increasing fidelity. Integer units are millionths of f.

### `display(n)`

Round exact integer millionths to four decimal places, ties to even.

### `analyze()`



## [shor_envelope.py](scripts/shor_envelope.py)

Extend the Shor–Smolin Fig. 3 upper-envelope scan to larger block lengths.

### `bisection(a, b, k1, k2)`



### `tail_bound()`



### `calculate()`



### `main()`



## [shor_grid_conflict.py](scripts/shor_grid_conflict.py)

Rational certificates for a common strict-next grid, Shor & Smolin Table II.

### `read()`



### `next_point(root, h, a)`



### `check_grid(data, grid)`



### `exclude(data)`



### `prove(data)`



### `main()`



## [shor_grid_phase.py](scripts/shor_grid_phase.py)

Fixed-grid phase diagnosis for Shor–Smolin Table II.

### `rounded(x)`



### `next_point(r, phase, h)`



### `coverage(roots, papers, h)`



### `main()`



## [shor_nodes.py](scripts/shor_nodes.py)

Replay Fig. 3 and test whether archived EPS knots explain Table II.

### `fidelity(x)`



### `rate(y)`



### `zero(f1, d1, f2, d2)`



### `estimate(k, a, b, method, padding)`



### `analyze(eps=None)`



### `main()`



## [shor_order.py](scripts/shor_order.py)

Find visible Shor–Smolin Fig. 3 yield crossings and compare digitized strokes.

### `x_to_f(x)`



### `f_to_x(f)`



### `y_to_rate(y)`



### `rate_to_y(rate)`



### `bisection(fn, lo, hi)`



### `find_crossings(fs, curves)`



### `top_switches(fs, curves)`



### `digitized()`



### `digitized.band(k, x)`



### `calculate()`



### `main()`



## [shor_rate_brackets.py](scripts/shor_rate_brackets.py)

Strictly compare Shor–Smolin Table II rounding windows and Fig. 3 onset.

### `read_csv(path)`



### `sign_label(k, f)`



### `table_analysis()`



### `figure_analysis()`



### `calculate()`



### `main()`



## [shor_smolin.py](scripts/shor_smolin.py)

Exact high-fidelity thresholds for Shor & Smolin's non-complete-syndrome code.

Reference: P. W. Shor and J. A. Smolin, "Quantum Error-Correcting Codes Need
Not Completely Reveal the Error Syndrome", arXiv:quant-ph/9604006v2, pp. 4-5
(protocol and eqs. 6-7), p. 7 (thresholds), p. 11 (Tables I-II), p. 13 (Fig. 3).

The calculation is deterministic and uses only the Python standard library.
Each of the k input pairs is an independent Werner state with Bell-state
probabilities (f, (1-f)/3, (1-f)/3, (1-f)/3).  The first pair is the source
and pairs 2..k are targets.  The Table I bilateral XOR maps the two-bit Bell
label (x, z), where x is the amplitude bit and z the phase bit, by

    source: x_s' = x_s,              z_s' = z_s XOR z_t
    target: x_t' = x_t XOR x_s,      z_t' = z_t.

Only the target amplitude x_t' ("same" = 0, "different" = 1) is read out;
the target phase z_t is traced out.  For each readout branch, the four
conditional source Bell probabilities are normalized and their Shannon
entropy is computed.  S(k, f) is the branch-probability-weighted average of
those entropies, and the yield is D(k, f) = (1 - S(k, f)) / k.

The paper's eqs. (6)-(7) have subscript/normalization ambiguities.  This
implementation follows the Table I transfer directly rather than copying
those literal formulas.  No sampling, training, fitting, or postselection is
used. See shor_smolin_figure.py for the separate Fig. 3 comparison.

### `entropy(probabilities)`

Shannon entropy in bits; zero-probability terms are omitted.

### `werner_probabilities(fidelity)`

Return (P(Phi+), P(Phi-), P(Psi+), P(Psi-)) for a Werner input.

### `bilateral_xor(source, target)`

Apply the Table I bilateral XOR to two Bell labels.

Each label is (x, z): x is the amplitude bit and z the phase bit.
The returned pair is (new_source, new_target).  Reading out the target
amplitude after this map is the "same/different" readout.

### `_label(label)`



### `_validate_k(k)`



### `branch_probability_and_source_distribution(k, fidelity, weight)`

Return one readout-weight branch and its conditional source state.

``weight`` is the number of "different" readouts among the k-1 targets.
All branches with that Hamming weight have the same conditional source
distribution, so the returned probability includes the binomial
multiplicity C(k-1, weight).

The source probabilities are ordered as (x_s, z_s) =
(0,0), (0,1), (1,0), (1,1).  If the branch has zero probability (possible
at fidelity 1 for weight > 0), its probability is 0 and its conditional
probabilities are all zero.

### `conditional_entropy(k, fidelity)`

Return S(k, f): H(source Bell label | all same/different readouts).

### `yield_rate(k, fidelity)`

Return the per-pair yield D(k, f) = (1 - S(k, f)) / k.

### `threshold(k)`

Return the high-fidelity root S(k, f) = 1 by deterministic bisection.

### `condition(k)`



### `calculate()`



### `write_results(output, result)`

Write metrics.json and the six-column comparison.csv beside it.

### `main()`



## [shor_smolin_figure.py](scripts/shor_smolin_figure.py)

Read the seven paths in Shor & Smolin Fig. 3 and compare the per-pair yield.

### `points(path)`



### `compare(k, x, y)`



### `spline_check(rows)`

Post-hoc geometry diagnostic. A,B,C are knots read from the EPS, not yields.

### `main()`



## [shor_smolin_geometry.py](scripts/shor_smolin_geometry.py)

Post-hoc coordinate sensitivity of Shor & Smolin Fig. 3. Keep the primary test fixed.

### `ordinate(k, x)`



### `vertical_gap(k, x, y, rounding=0.5)`



### `intersects(k, x, y, w)`

Does the curve enter radius 2 of the point's +/-w rounding box?

### `diagnose(points)`



### `main()`



## [shor_spline.py](scripts/shor_spline.py)

Replay shared Catmull–Rom grids for the later Shor–Smolin Fig. 3 vertices.

### `read_csv(path)`



### `knot(k, n)`

One shared-grid control point; all y values come from the yield model.

### `limited_scale(a, b, c, d)`



### `catmull(a, b, c, d, t, scale=0.5)`



### `half_down(value)`



### `quantize(value, rule)`



### `sample_segment(a, b, c, d, rule)`



### `match(targets, candidates, radius)`

Longest strictly increasing sequence of matches, one per target at most.

### `analyze()`



### `main()`



## [shor_tail.py](scripts/shor_tail.py)

Certify Shor & Smolin Table II's omitted zero-yield thresholds.

Only the statement about the continuous S(k,f)=1 roots for k >= 15 is in
scope.  The physical model and full same/different syndrome are identical to
shor_smolin.py.  Deterministic standard-library calculation; no sampling or
training.  Finite roots are proposed in binary64 but accepted only when
outward-rounded rational-endpoint intervals have strict signs.  Central
syndrome branches and separate parity recurrences cover the infinite tail.

### `_validate(k, f)`



### `_abc(f)`



### `fixed(value, upper=False)`

Outward-round a rational to an integer multiple of 1/SCALE.

### `_mul_fraction(value, factor, upper=False)`

Outward-round integer-scaled value times an exact rational.

### `_mul_interval(factor, bounds)`

Multiply a positive rational by a signed scaled interval.

### `_divide_positive(value, denominator, upper=False)`

Divide nonnegative scaled numbers, returning a scaled result.

### `log_bounds(value)`

Bracket each correctly rounded Decimal.ln by its two neighbors.

Subtract the intervals as exact rationals. Round outward at both ends,
with one extra fixed-point unit as a guard.

### `binary_entropy_nats_bounds(a, b)`

Bounds for (a+b)ln(a+b)-a ln(a)-b ln(b), a,b > 0.

### `_nats_to_bits(bounds)`



### `binary_entropy_bits_bounds(a, b)`



### `phase_deficit_bits_bounds(k, f)`

Bounds for D=A^k(1-h2((1+(C/A)^k)/2)).

### `conditional_entropy_bits_bounds(k, f)`

Outward fixed-point bounds for S(k,f), in units of 1/SCALE bit.

S=1+H(X|R)-D.  Every complementary readout-weight branch is summed
separately; no tail or rounded-to-zero residual is used for finite k.

### `_h2(p)`



### `entropy_proposal(k, f)`

Stable binary64 evaluation, independent of the legacy implementation.

### `root_proposal(k)`

Binary64 bisection supplies only a candidate, never a certificate.

### `_scaled_float(value)`



### `_fraction_text(value)`



### `_sign_interval(k, f)`



### `_strict_crossing(k, center, radius)`



### `certified_root(k, proposal, final_radius)`

Refine a proposed crossing with strict interval-sign bisection.

### `central_lower_bound(k, f)`

Scaled lower bound L_k for H(X|R), from central complement branches.

### `phase_upper_bound(k, f)`

Scaled upper bound for D from the complete positive entropy series.

With r=(C/A)^k, J=(1+r)ln(1+r)+(1-r)ln(1-r) has coefficients
1/(n(2n-1)) <= 1 for n>=1.  Thus J <= r^2/(1-r^2), giving
U_k=C^(2k) A^k / (2 ln(2) (A^(2k)-C^(2k))).

### `central_certificate(k, f)`



### `lower_ratio(k, f)`

Exact L_(k+2)/L_k for the same parity.

### `upper_ratio(k, f)`

Exact U_(k+2)/U_k; it is always below the constant C^4/A^2.

### `upper_ratio_limit(f)`



### `parity_certificate(residue, start, f)`



### `calculate()`



### `write_results(output, result)`



### `main()`



## [shor_twirl.py](scripts/shor_twirl.py)

Shor–Smolin (quant-ph/9604006v2), eq. (9) twirl convention audit.

Only Python's standard library is used. The 24 projective single-qubit
Cliffords form an exact unitary 2-design, so their equal average reproduces
the Haar second moment for these density-matrix twirls.

### `mm(a, b)`



### `dagger(a)`



### `kron(a, b)`



### `outer(v)`



### `matadd(a, b)`



### `scale(a, x)`



### `cliffords()`



### `rotate(rho, ua, ub)`



### `twirl(rho, mode, us)`



### `target(g)`



### `maxdiff(a, b)`



### `bell_diag(g, probs)`



### `run()`



### `main()`



## [shor_yield_floor.py](scripts/shor_yield_floor.py)

Invert Shor–Smolin Table II fidelity bands to a common positive yield.

### `row_intervals()`



### `solve(rows, key='yield')`

Maximum overlap for one strictly positive floor, including ties.

### `run()`



### `main()`



## [sivak_allocation.py](scripts/sivak_allocation.py)

Frozen embedded Fig.5c binomial allocation diagnostic; standard library only.

Run: python3 -B scripts/sivak_allocation.py --output /tmp/allocation/metrics.json
All allocations are conditional plug-in shot budgets, not new decoding.

### `read(path)`



### `ler(p)`



### `log_ler_derivative(p)`



### `load(root=ROOT)`



### `load.record(path)`



### `load.add(key, row)`



### `coordinates(q, method)`



### `fit(q, method)`



### `evaluate(prob, method)`



### `allocate(weights, budget, lower)`

Continuous KKT water filling, then exact-budget integer rounding.

Rounding uses largest remainders; continuous optimum and integer variance
are reported separately (integer global optimality is not asserted).

### `analyze(root=ROOT)`



### `main(argv=None)`



## [sivak_archive.py](scripts/sivak_archive.py)

Recompute the bundled S8 trajectory and check the pinned user's project, read-only.

### `load(path)`



### `replay(tmp, directory)`



### `check_grid(tmp)`



### `memory_checks()`



### `rescale(directory, run, metrics, paper_blocks)`

Change only the realized deviations, retaining all pre-update means.

### `compare(directory, output)`



## [sivak_arity_transfer.py](scripts/sivak_arity_transfer.py)

Transfer the Fig. 5b pilot protocol to Fig. 5c at smaller control counts.

### `class Pilot(sim.Memory)`



### `Pilot.__init__(self, d, p)`



### `Pilot.initial_baseline(self, agent)`



### `Pilot.measure(self, rates, epoch, seed, *, shots=None)`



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



## [sivak_cutoff.py](scripts/sivak_cutoff.py)

Offline common-cutoff sensitivity of fixed Sivak v4 figure data (stdlib only).

### `read(path)`



### `fit(rows, x='x', y='y')`



### `span(values)`



### `change(a, b)`



### `states(rows)`

All nonempty prefix states, including ties atomically and final +infinity.

State after value v represents v < c <= next distinct ORIGINAL x.
This exactly represents strict x<c, with no positive-x or y filtering.

### `evaluate(rows, lo)`



### `merge_intervals(items)`



### `paired(b, c)`

Reuse scaling's inferred object-order pairing, never nearest-neighbour.

### `cross_summary(items, pairs, red)`



### `scan(c, b)`



### `local_summary()`



### `analyze()`



### `main()`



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

## [sivak_distances.py](scripts/sivak_distances.py)

Cross-distance trends of fixed Sivak v4 figure 5c data (standard library only).

### `ranks(v)`



### `corr(a, b)`



### `trend(v, ds=DS)`



### `sgn(x)`



### `cts(v)`



### `change(a, b)`



### `pick(v, base)`



### `summarize(recs, bl, br, detail=True)`



### `summarize.worst(k, base)`



### `full_summary(rows)`



### `paper_thresholds(rows, intervals, full, red)`



### `load_intervals()`



### `local_slopes(data, times)`



### `metrics(v)`



### `local_main(data, intervals)`



### `ext_entity(v)`



### `local_extended(data)`



### `compact(obj, nd=7)`



### `analyze()`



### `comparison_rows(r)`



### `main()`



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



## [sivak_extend.py](scripts/sivak_extend.py)

Extend the archived Fig. 5c pilot trainings from 500 to --epochs (default 2000).

Seeds fresh output folders from the archived pilot checkpoints (state.npz plus
training/evaluation/reference CSVs, and rates_*.npy for the P=30 PilotMemory
cache), monkeypatches sivak_static.EPOCHS, and resumes sivak_static.train with
checkpoint=True. The archived 500-epoch results stay untouched.

Resume semantics (sivak_static.train): rows with epoch < 500 are reloaded,
epochs 500..2000 are trained and evaluated. For P=1,10 the epoch-500
evaluation is re-measured with the non-final sample budget SAMPLES[d] (the
archived row used the 2**20 final budget), because sivak_arity_transfer.Pilot
keys the final budget on sim.EPOCHS. For P=30 the PilotMemory cache returns
the archived epoch-500 row (rates_500.npy is copied for validation). The
final evaluation.csv therefore holds epochs 0..2000 without duplicates.

### `source(d, p)`



### `seed(target, d, p)`

Copy the archived pilot checkpoint into target. Idempotent and strict.

Refuses to write through symlinks (target itself or its parent) so an
archived original can never be overwritten, and raises if any archived
source file is missing instead of silently skipping.

### `memory_cls_for(out, p)`



### `extend(job, *, out, epochs)`



### `main()`



## [sivak_extend_analysis.py](scripts/sivak_extend_analysis.py)

Analyze the extended (2000-epoch) Fig. 5c pilot trainings.

For each (d, P) job, fit the learning-speed slope (100 gamma) on the archived
500-epoch prefix and on the full 2000-epoch trajectory, in the reciprocal
(x=1/q-1) and Eq. (8) (x=1-q) coordinates, and compare with the paper red
lines. An epoch-cutoff sweep of the pooled reciprocal-axis slope tests the
undertraining hypothesis behind the 500-epoch gamma gap. Reuses
sivak_static_analysis.speed_points so differencing and window conventions
match the earlier speed analyses (valid = >= 25 failures; reciprocal window
0 < x < 1; Eq. (8) window 0 < x <= 0.5).

### `points_for(ev, d, optimum, reciprocal)`



### `load(folder, p, d, sources=None)`



### `pooled(rows, key, value)`



### `analyze(folder, sources=None)`



### `main()`



## [sivak_fields.py](scripts/sivak_fields.py)

Frozen field contrasts, conditional binomial delta method; Python 3.11 stdlib.

### `field(prob, method, runs)`

Merge shared-count derivatives before forming any variance.

### `covariance(grads, variance, keys)`



### `contrast(cov, i, j)`

Quantity j minus quantity i, in percentage points.

### `analyze(root=ROOT)`



### `main()`



## [sivak_fig5c_schedule.py](scripts/sivak_fig5c_schedule.py)

Infer compatible plotting intervals in Sivak Fig. 5c, not the optimizer budget.

### `last_pair(x, h)`

Scaled negative derivatives of the quadratic through t = -10, 0, h.

### `inspect_trace(rows)`

Test a ten-epoch grid up to the penultimate marker, varying only the last gap.

### `inspect_trace.error(h)`



### `tables()`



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



## [sivak_floor_sweep.py](scripts/sivak_floor_sweep.py)

Controlled floor-noise scan for the Fig. 5c gamma gap.

Single-variable probes on top of the fixed-sensitivity protocol (exact
mean_omega = 4e-3/30, batch key 1e6*d+3e4*p, plain x-axis, fixed decoder):

* level arms: irreducible_error scaled by c in {0.5, 1, 2, 4} (per-gate
  pattern unchanged, mean scaled).
* pattern arm: at c=1, replace the uniform floor with the pilot batch's
  two-level gate-class pattern (1 for the first 2d^2-1 positions, 2 for the
  rest), normalised to the same mean — isolates pattern shape from level.

Saturation failures are recorded in failed.txt and do not abort the scan.

### `class FloorScaled(sim.Memory)`

Fixed-sensitivity memory with a scaled or re-patterned floor.

### `FloorScaled.__init__(self, d, p, floor_scale=1.0, gate_pattern=False)`



### `FloorScaled.measure(self, rates, epoch, seed, *, shots=None)`



### `train_one(job, *, out)`



### `main()`



## [sivak_floor_sweep_analysis.py](scripts/sivak_floor_sweep_analysis.py)

Analyze the controlled floor-noise scan for the Fig. 5c gamma gap.

Fixed-sensitivity protocol (exact mean_omega = 4e-3/30) with floor level
scaled by c in {0.5, 1, 2, 4} and a mean-preserving gate-class pattern arm.
All gammas use the same fixed window as the earlier sweeps (speed_points:
>=25 failures, reciprocal 0<x<1, centred differences, origin fit, pooled
over d=3,5,7). Limited-claims style: report trends and bounded comparisons,
no extrapolation verdicts beyond the sampled range.

### `arm_gamma(root, p, d)`



### `analyze(folder)`



### `analyze.pool_arm(p, arm_name, root_for)`

Per-d rows plus a merge over eligible distances (>=5 valid points
AND a floor reference with >=25 failures), the learning_speed /
velocities convention; starved distances stay in the per-d record.

### `main()`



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



## [sivak_joint_sweep.py](scripts/sivak_joint_sweep.py)

Train the five joint sensitivity and floor settings for Sivak Fig. 5c.

See the protocol for the single-factor predictions and fixed-window fits.

### `class JointArm(sim.Memory)`

Fixed-batch memory with explicit sensitivity mean and floor scale.

### `JointArm.__init__(self, d, p, mean_omega, floor_scale)`



### `JointArm.measure(self, rates, epoch, seed, *, shots=None)`



### `train_one(job, *, out)`



### `main()`



## [sivak_joint_sweep_analysis.py](scripts/sivak_joint_sweep_analysis.py)

Compare joint Fig. 5c runs with the paper and independent-factor predictions.

### `samples(folder, p, d, tag)`



### `fixed_points(ev, ref, d)`

Use the 500-epoch central differences from the two single-factor sweeps.

### `predict(p, w, f, distances)`

All four point clouds must cover the same distances.

### `predict.pooled(folder, tag)`



### `compare(groups, p, w, f, window, red)`

Compare each distance and pool the actual points over eligible distances.

### `analyze(folder)`



### `main()`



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



## [sivak_nonlinear.py](scripts/sivak_nonlinear.py)

Joint fixed-centre conditional binomial resampling; Python 3.11 stdlib.

### `binomial_cdf(n, p, tol=1e-15)`

Mode-relative recurrence; geometric bound on omitted exact-arithmetic mass.

### `refit(prob)`

All 32 fits share exactly the same probability dictionary.

### `quantile(sorted_values, p)`



### `summary(values)`



### `analyze(root=ROOT, draws=DRAWS, seed=SEED)`



### `main()`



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



## [sivak_pairs.py](scripts/sivak_pairs.py)

Offline paired Fig.5c fits, Python 3.9 standard library.

### `slope(points)`



### `ratio(pairs)`



### `quantile(values, p)`



### `inference(pairs)`



### `load(path)`



### `calculate(cells)`



### `main(argv=None)`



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



## [sivak_sensitivity.py](scripts/sivak_sensitivity.py)

Controlled Fig. 5c training with the upstream per-parameter sensitivity.

### `class FixedSensitivity(sim.Memory)`



### `FixedSensitivity.__init__(self, d, p)`



### `FixedSensitivity.measure(self, rates, epoch, seed, *, shots=None)`



### `train_one(job, *, environment)`



### `run(environment, description)`



## [sivak_sensitivity_analysis.py](scripts/sivak_sensitivity_analysis.py)

Contrast Fig. 5c velocity estimates at fixed per-gate and per-control sensitivity.

### `derivative(x)`

Return -100 dx/dt on the original unfiltered ten-epoch grid.

### `check_paper(b, c)`



### `inferred_ler(b, c)`

The missing d=5, t=390 value from Fig. 5c, not a direct Fig. 5b reading.

### `fit(x, y, keep)`

Origin-constrained fit; a negative speed is still an observation.

### `eligible(counts, floor)`

A derivative needs the two adjacent samples, or all three edge samples.

### `gap(ler, ref, d, coordinate)`



### `series(ev, floor, d, coordinate)`



### `summarize(ev, floor, paper, d, coordinate)`



### `check_run(folder, d, p, *, reference_dir=None)`



### `support_check(folder, b, c, points)`

Post hoc: compare the same upper gap and reconstruct Eq. (8) from the PDF.

### `support_row(p, model, axis, d, cap, x, y, use, common, u, v, ref)`



### `plot(c, points, support, dest)`

Plot the same reciprocal-coordinate sample selection as the fit.

### `analyze(folder, output)`



## [sivak_sensitivity_sweep.py](scripts/sivak_sensitivity_sweep.py)

Controlled sensitivity-mean sweep for the Fig. 5c gamma gap.

Single-variable probe: everything follows the fixed-sensitivity batch
(sivak_sensitivity.FixedSensitivity: MultiParamError default irreducible
noise, plain x-axis, shared floors), only the per-parameter sensitivity mean
mean_omega changes. The omega random pattern (seed 100+d) is identical
across scales, and every scale reuses the batch key 1e6*d+3e4*p so initial
controls and perturbation streams coincide across scales.

Existing anchor points (same pattern, different means):
  pilot batch P=1:  mean 0.004     (sivak-arity-transfer Pilot protocol)
  pilot batch P=10: mean 4e-4
  fixed batch P=1,10: mean 4e-3/30 ~= 1.333e-4
The paper red lines are 8.0197 (P=1) and 3.0309 (P=10). Note the pilot batch's
nominal means carry the calibration factor 1.32227 (pilot P=10: 5.29e-4), so
cross-batch comparisons are not same-mean.

### `class ScaledSensitivity(sim.Memory)`

Fixed-sensitivity batch memory with a scaled omega mean.

### `ScaledSensitivity.__init__(self, d, p, mean_omega)`



### `ScaledSensitivity.measure(self, rates, epoch, seed, *, shots=None)`



### `train_one(job, *, out)`



### `main()`



## [sivak_sensitivity_sweep_analysis.py](scripts/sivak_sensitivity_sweep_analysis.py)

Analyze the controlled sensitivity-mean sweep for the Fig. 5c gamma gap.

Combines the sweep runs (single-variable mean_omega scales, fixed-sensitivity
batch protocol) with two anchors from earlier batches and asks whether a
plausible per-parameter sensitivity mean can reproduce the paper red lines
(gamma = 8.0197 at P=1, 3.0309 at P=10). All gammas use the same fixed
window (speed_points: >=25 failures, reciprocal 0<x<1, centred differences,
origin fit, pooled over d=3,5,7).

### `gamma_for(folder, p, d)`



### `pooled_slope(folder_map, p)`



### `analyze(sweep_folder)`



### `analyze._pooled(p)`



### `main()`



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



## [sivak_speed_order.py](scripts/sivak_speed_order.py)

Compare Fig. 5c speed ordering by parameter count using archived points only.

### `read_csv(path)`



### `fit(rows)`



### `truth(value)`



### `paper_points(paper, axis, reference)`

Clip using the original x and visibility, but take differences before filtering.

### `calculate(points, paper, axis, reference=None)`

Fit each distance and refit the pooled point cloud after leaving out a distance.

### `calculate.selected(rows)`



### `fixed_comparison(points, axis)`

Separate sensitivity setting. Only P=1 and P=10 have matching runs.

### `analyze(points_path=DEFAULT_POINTS, paper_path=DEFAULT_PAPER)`



### `main()`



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



## [sivak_transfer.py](scripts/sivak_transfer.py)

Transfer existing common cutoffs to saved SPEED trajectories; stdlib only.

### `load(path)`



### `intervals(data, tol)`



### `probes(bounds, xs)`

For (a,b], test each allowed singleton and each intervening open cell.

### `common(data, distances, cutoff=None)`



### `slope(data, axis, source, d, times)`



### `evaluate(data, times, distances)`



### `limits(values)`



### `summarize(data, bounds=None)`



### `analyze()`



### `analyze.compact(obj)`



### `main()`



## [sivak_windows.py](scripts/sivak_windows.py)

Fig. 5c, d13 to d15. Overlapping windows describe sensitivity, not independent runs.

### `observations(path)`

Use one pooled ideal per distance and the individual shot budget at every epoch.

### `windows(path)`



### `plot(rows, path)`



### `main(argv=None)`



## [smith_asymptotic.py](scripts/smith_asymptotic.py)

Finite scans of the near-pure-flip asymptotic claim in Smith--Smolin.

### `h2(p)`



### `binom_logpmf(m, k, p)`



### `hx(m, qx)`

Average the posterior uncertainty of paired complementary strings.

### `hx.term(k)`



### `solve_qx(qz)`



### `values(qz, m, qx)`



### `calculate(qzs=QZS)`



### `write(output, data)`



## [smith_best_rate.py](scripts/smith_best_rate.py)

Scan 5-in-m signed rates at the fixed Smith--Smolin two-Pauli noise.

### `hashing_rate(p)`



### `rate(outer, p=SINGLE_AXIS_P, step=fern.INTEGRATION_STEP, cutoff=fern.INTEGRATION_CUTOFF)`



### `scan(p)`



### `calculate()`



### `write_results(output, result)`



### `main()`



## [smith_biased_tail.py](scripts/smith_biased_tail.py)

Exclude longer repetitions by bounding paired entropy at a fixed qx.

### `scaled_log(n)`



### `entropy_mass(a, b)`

Enclose (a+b)*h(a/(a+b)) in nats times SCALE for integer masses.

### `gap_mass(gap, a, b)`



### `paired_bounds(m, qx, layers=None)`

Sum complementary pairs from the central weight outwards.

### `defect_bounds(m, qz)`



### `signed_bounds(m, qx, qz)`



### `central_ratio(m, qx, qz, layers=1)`



### `growth(m, qx, qz)`



### `analyze(qz, champion_qx, winner)`



### `calculate()`



### `write(path, data)`



## [smith_biased_zero.py](scripts/smith_biased_zero.py)

Finite zero-rate length scan on fixed-qz asymmetric bit-flip paths.

### `rate(qz, m, qx)`



### `solve_zero(qz, m, hashing_qx)`

Solve the upper crossing between hashing_qx and the symmetric point.

### `calculate(qzs=QZS, m_max=M_MAX)`



### `write(output, data)`



## [smith_choi.py](scripts/smith_choi.py)

Smith–Smolin p.4 two-Pauli degradability matrix calculation.

### `solve(a, b, tol=1e-14)`



### `build(p)`



### `value(x, p)`



### `calculate()`



### `main()`



## [smith_dual_axes.py](scripts/smith_dual_axes.py)

Pauli enumeration and dual-basis comparison for Smith--Smolin Fig. 1.

### `h2(p)`



### `q_rates(p, ratio)`



### `entropy(values)`



### `enumerate_paulis(m, qx, qz, basis)`

Return P(syndrome, logical X, logical Z) from all 4**m strings.

### `conditional_logical_entropy(joint, bit)`



### `pauli_rate(m, p, ratio, basis)`



### `hashing(p, ratio)`



### `bisect(fn)`



### `calculate()`



### `calculate.fast_rate(m, p, ratio, basis)`



### `write(output, result)`



### `main()`



## [smith_fig1_bias.py](scripts/smith_fig1_bias.py)

Infer a common Fig. 1 noise bias from the hashing curve alone.

### `probabilities(p, r)`

Solve q_hi/q_lo=r and q_hi+q_lo-q_hi*q_lo=p.

### `hash_at(p, r)`



### `repetition_rate_r(m, p, r, reverse=False)`



### `rate_axes(m, qx, qz)`



### `r_at_hash(p, target)`

Invert on r>=1; the entropy sum falls as the axes become unequal.

### `fit_bias(rows)`



### `rate_bounds(p, low, high, reverse)`



### `rate_bounds.envelope(a, b)`



### `enclosing_axes(p, r)`



### `enclosing_axes.bounds(factor)`



### `exact_rate(m, x, z)`



### `exact_envelope(p, low, high, rev)`



### `exact_envelope.at(a, b, d)`



### `check_window(points, half)`



### `calculate()`



### `calculate.optimum(reverse)`



### `main()`



## [smith_joint_law.py](scripts/smith_joint_law.py)

Exhaustive check of Smith--Smolin's CatCodeProbs joint law.

### `syndrome(word)`



### `polynomial_probability(word, probabilities)`



### `formula_probability(m, r, u, v, probabilities)`



### `distribution(m, probabilities)`



### `shannon_entropy(probabilities)`



### `coefficients(m)`

Check the integer coefficient of every monomial for each syndrome.

### `coherent(dist, m, merge=False)`



### `run()`



### `write_results(path, result)`



### `main()`



## [smith_length_bound.py](scripts/smith_length_bound.py)

Four-layer rational certificate for Smith--Smolin repetition-code lengths.

### `check_scan(scan)`

Check finite numerical brackets before using the winning lower endpoint.

### `ln_bounds(x)`

Rational lower/upper bounds for ln(x), using 18 positive atanh terms.

### `ln_bounds.series(v)`



### `entropy_lower(r)`

Lower bound for binary entropy in nats, divided by ln(2) upper bound.

### `four_layer_lower(m, qx)`

Four central complementary-pair contributions to H(X|syndrome).

### `display(value)`



### `make_case(name, nx, nz, scan)`



### `calculate()`



### `main()`



## [smith_lengths.py](scripts/smith_lengths.py)

High precision finite length check for Smith--Smolin Fig. 1.

### `h2(x)`



### `probabilities(p, ratio_name)`



### `multiplicities(m)`



### `repetition_rate(m, p, ratio_name)`



### `direct_rate(m, p, ratio_name)`



### `hashing_rate(p, ratio_name)`



### `root_for(m, ratio_name)`



### `fmt(x)`



### `calculate()`



### `main()`



## [smith_outer.py](scripts/smith_outer.py)

Smith and Smolin Fig. 2: compare the two inner codes over all outer lengths.

### `channels_exact(n, total)`

Rational version of fern_depolarizing.inner_channels; keep zero contrasts exact.

### `channels_exact.mass(k)`



### `fixed(x, upper)`

Directed rounding to a multiple of 1/SCALE, stored as an integer.

### `log_bounds(x)`

Enclose natural log of a positive rational with integer arguments.

### `entropy_weights(t, u, limit)`

Combine opposite displacements. For d>0 the lighter mass is (u/t)^d times the heavier.

### `bit_bounds(t, u, maximum, limit=64)`

Bounds in nats on H(X|S) for each m. Beyond the band, only the lower bound is used.

### `phase_bounds(channels, maximum, terms)`

Enclose ln(2)-H(Z|X,S) by even moments. Upper tail uses monotonicity.

### `enclose(n, total, maximum, terms=256)`

Return per-block coherent information intervals in units of 1e-90 nats.

### `tail(n, total, start)`

Sufficient condition from central ambiguous words, checked by integer comparisons.

### `certificate(n, winner, total, start)`



### `root_intervals()`

Verify signs near the archived roots, in total probability units.

### `calibration(points)`

All feasible slopes b for |a-b*x-y|<=1/2, by eliminating a.

### `drawing(rows)`

Post-hoc rounding hypotheses. The admissible positions come from EPS, not the PDF.

### `drawing.x(p)`



### `calculate()`



### `plot(result, output)`

Distinguish the reported range from the longer codes and resolve the peak.

### `main()`



## [smith_plot_lengths.py](scripts/smith_plot_lengths.py)

Infer repetition lengths compatible with Smith--Smolin Fig. 1 vertices.

### `interval_cover(allowed, max_m=rates.MAX_M)`

Return an exact minimum hitting set for point-wise length sets.

### `interval_cover.search(covered, chosen)`



### `calculate()`



### `write_results(output, result)`



### `main()`



## [smith_rates.py](scripts/smith_rates.py)

Recompute Smith--Smolin Fig. 1 for both readings of its noise ratio.

### `h2(p)`



### `probabilities(total_p, ratio_name)`

Return independent X/Z flip rates for the named ratio convention.

### `repetition_rate(m, total_p, ratio_name)`

Coherent information per physical bit, retaining every X syndrome.

### `hashing_rate(total_p, ratio_name)`



### `bisect_zero(function, lo=0.0, hi=0.3)`



### `fit_x_ticks()`



### `paper_coordinates()`



### `calculate()`



### `write_results(output, result)`



### `small_code_crosscheck()`

Independent enumeration of all X strings and syndrome classes.

### `main()`



## [smith_smolin.py](scripts/smith_smolin.py)

Smith--Smolin Fig. 2 thresholds; exact, standard-library calculation.

### `paper_probability(y)`

Convert the supplied Fig. 2 SVG y coordinate to depolarizing p.

### `compositions(total, parts)`

Yield nonnegative ordered compositions, with the last part implied.

### `layout(inner, outer)`

Multiplicities and exponents for all distinct joint distributions.

Complementary nonzero inner weights differ by a known logical Pauli.
Relabeling that frame preserves entropy, so weights w and n-w
combine with total multiplicity C(n,w). Complementing
every outer bit only permutes logical labels, hence the final factor 1/2.

### `fast_flags(inner, outer, fidelity)`

Entropy representatives in the frame of the lower inner weight.

### `concatenated_rate(inner, outer, p)`



### `root_p(rate)`

Bisect a sign change without using any paper value as an initializer.

### `comparison(method, paper, calculated, tolerance, source, **extra)`



### `small_scale_cross_check()`



### `calculate()`



### `write_results(output, result)`



### `plot(rows, output)`

Overlay the 44 vertices and show the two readings of the same code.

### `main()`



## [smith_transitions.py](scripts/smith_transitions.py)

Locate Smith--Smolin Fig. 1 optimal repetition-length transitions.

### `analyze(ratio)`



### `analyze.value(m, p)`



### `analyze.winner(p)`



### `analyze.heuristic(p)`



### `main()`



## [smith_two_pauli.py](scripts/smith_two_pauli.py)

Evaluate the later 5-in-74 code against the Smith--Smolin hashing guess.

### `h2(p)`



### `hashing_root()`



### `calculate()`



### `write_results(output, result)`



### `main()`



## [smith_versions.py](scripts/smith_versions.py)

Compare Smith and Smolin's rate and threshold figures across three editions.

### `record(rows, group, x, source, value, limit, m=None)`



### `scale(ticks, start, step)`



### `rate(m, p, direction)`



### `envelope(p, direction, maximum)`



### `crossings(direction, maximum)`



### `first_figure(ref, rows)`



### `second_figure(ref, rows)`



### `second_figure.read_p(y)`



### `summarize(rows)`



### `calculate()`



## [smith_window.py](scripts/smith_window.py)

Numerically locate the 5-in-27 strict-advantage interval.

### `h2(p)`



### `hashing(p)`



### `rate(p)`



### `bisection(function, lo, hi)`



### `crossings(function, grid)`



### `calculate()`



### `calculate.advantage(p)`



### `calculate.endpoint(label, root, intersects)`



### `write_results(output, result)`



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



## [train_yan_large.py](scripts/train_yan_large.py)

Yan et al. Fig. 3a, d=3, Large CNN. Retain one atomic epoch checkpoint per seed.

### `sha(path)`



### `large(q, circuit)`



### `save_state(path, model, opt, step, best, history, device)`



### `restore(path, model, opt, device)`



### `train(q, circuit, config, sets, mwpm, seed, device, job)`



### `train.to_device(batch)`



### `main()`



## [train_yan_scale.py](scripts/train_yan_scale.py)

Yan Fig. 3a, d=3 and d=5. Matched full batches at both MLP training sizes.

### `batches(pair, size, device, shuffle=False)`



### `train(q, cfg, sets, baseline, seed, device, job)`



### `train.evaluate(name)`



### `main()`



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



## [yan_bp.py](scripts/yan_bp.py)

Table 18 classical baselines; fixed local interpretation, no training or selection.

python3 -B yan_bp.py --source AUTHOR_CHECKOUT --output NEW/metrics.json
Requires the author's dependencies plus stim==1.16.0 and ldpc==2.4.1.

### `new_counts()`



### `count_shot(c, bp_error, osd_error, bp_residual, osd_residual, converged, zero, disagreement)`



### `summarize(d, repeats)`



### `decode_one(decoder, syndrome, n_errors, np)`



### `run_repeat(circuit, matrices, d, seed, shots=SHOTS)`



### `write_outputs(output, payload)`



### `main()`



## [yan_bp_edges.py](scripts/yan_bp_edges.py)

Compare the Table 18 BP baselines on the same shots with marginal edge priors.

### `sha(data)`



### `columns(m)`



### `columns.key(a, i)`



### `marginal(m)`



### `simulate(src, d)`



### `compare(records)`



### `main()`



## [yan_cnn.py](scripts/yan_cnn.py)

Offline dimension/resource audit; no weights, training or author masks.

### `ceildiv(a, b)`



### `model(d, divisor=4)`



### `clocks(counts, layers)`



### `audit(d, divisor)`



### `audit.mac(counts)`



### `generate()`



### `main()`



## [yan_cnn_spread.py](scripts/yan_cnn_spread.py)

Post-hoc checks of the Yan Large CNN error bars with fixed models and shared shots.

### `joint_counts(folder, split)`



### `validate(counts, records, split)`



### `statistics(counts)`



### `diagnostic(hist, folder=y.HERE)`



## [yan_coverage.py](scripts/yan_coverage.py)

Partition the selected Yan MLP predictions by exact detector-vector overlap.

### `read(path)`



### `archive(d)`



### `count(folder, d)`



### `analyze(d, counts)`



### `main()`



## [yan_coverage_shift.py](scripts/yan_coverage_shift.py)

Invert a shared seen/novel mixture for Yan Fig. 3a Large MLP.

### `linear_band(a, b, low, high)`

Return p in [0,1] where a+p*(b-a) lies in [low,high].

### `intersect(bands)`



### `rate(group, field, seed=None)`



### `derive(d, counts)`



### `main()`



## [yan_decoder_tables.py](scripts/yan_decoder_tables.py)

Reproduce the FP32 parameter counts (Table 9) and uniform MWPM column (Table 19).

### `parameter_counts(author)`



### `decode(circuit, matching, shots, seed)`



### `main()`



## [yan_figure3_mwpm.py](scripts/yan_figure3_mwpm.py)

Fig. 3 MWPM benchmark. Reuse the two archived selection sets, simulate d=7,9.

### `read_axis(panel, y)`



### `compare(panel, errors)`



### `archived(d)`



### `circuit(d)`



### `sample(d)`



### `main()`



## [yan_frozen.py](scripts/yan_frozen.py)

Score fixed Yan d=3 classifiers by summing over the complete circuit distribution.

### `inputs()`



### `predict(model, count, batch)`



### `infer(source, folder, records, samples, dest)`



### `score(joint, decision, seen, base)`



### `main()`



## [yan_incremental.py](scripts/yan_incremental.py)

Published Yan D.4 arithmetic and explicitly local serial frame timing.

### `frequency_interval(cycles, printed_us)`

Closed conservative rounding interval in MHz; no floating point.

### `frequency_analysis(rows)`



### `simulate_frames(count=8)`

Local serial service trace; published incremental latency is fixed.

### `compute(frames=8)`



### `compute.compare(name, original, computed, tolerance, unit, relation='equal')`



### `main()`



## [yan_joint_cycles.py](scripts/yan_joint_cycles.py)

Joint integer feasibility for Yan et al. Table 2 MAC and cycle counts.

### `ceildiv(a, b)`



### `cycle_sum_range(cycles)`

Integer sum of layer ceilings compatible with ±0.5 published cycle.

### `allocation_search(caps, total, uses, targets, final)`

Search exact retained-weight allocations and return a joint witness if found.

### `cases(trace)`



### `main()`



## [yan_large_compare.py](scripts/yan_large_compare.py)

Compare Yan Fig. 3a only after all three Large training runs have stopped.

### `read(path)`



### `percentage(y)`



### `compare(metric, local)`



### `check_signature(sig)`



### `evaluate_history(rows, seed, complete=True)`



### `validate_counts(row, baseline)`



### `check_raw(folder, records)`

Audit the actual archived binary predictions before exporting small JSON totals.

### `summarize(folder, raw=False)`



### `main()`



## [yan_layer_clocks.py](scripts/yan_layer_clocks.py)

Yan et al. Table 2: layerwise MAC and clock accounting from archived masks.

### `ceildiv(a, b)`



### `layer_macs(layers, s)`



### `cycle_count(values, pe)`



### `row_for(trace, variant, s)`



### `compare(trace)`



### `main()`



## [yan_lookup.py](scripts/yan_lookup.py)

Population error of exact-syndrome memorization on Yan Fig. 3a's d=3 channel.

### `events(dem)`

One independent event per instruction, even when graph edges are separated by ^.

### `walsh(a)`

In-place, unnormalized, with the same bit order as cat_concatenated.fwht.

### `distribution(bits, rates)`

A parity gets a factor 1-2p for each fault that flips it.

### `pack(x)`



### `all_matching(matcher)`



### `vote(keys, labels, size)`



### `evaluate(joint, base, seen, votes, samples)`



### `run()`



### `run.sample(name, n, seed)`



## [yan_mlp_d5.py](scripts/yan_mlp_d5.py)

Yan et al. Fig. 3a, Large MLP at d=5 with 100k training shots.

### `percentage(y)`



### `compare(metric, local)`



### `check_signature(sig)`



### `check_raw(folder, records, source)`

Rebuild d=5 predictions from weights and the fixed author source/data.

### `summarize(folder, source=None)`



## [yan_mlp_large_compare.py](scripts/yan_mlp_large_compare.py)

Yan et al. Fig. 3a, leftmost Large MLP diamond. Only compare completed runs.

### `percentage(y)`



### `compare(metric, local)`



### `check_signature(sig)`



### `evaluate(rows, seed, complete=True)`



### `check_raw(folder, records, source)`

Recompute predictions from the selected weights, labels and the shared circuit.

### `check_raw.digest(content)`



### `summarize(folder, source=None)`



## [yan_mlp_ptq.py](scripts/yan_mlp_ptq.py)

Post-hoc W8/W4 weight PTQ and magnitude-pruning diagnostic for Yan MLP.

The script loads already-trained author MLP weights (``best.pt``), never trains,
and evaluates the saved ``final.npz`` test split on CPU with one thread.  It is
a post-processing diagnostic on locally trained FP32 weights, not the paper's
W4A4 QAT training and not a reproduction of paper compression tables.

All torch/numpy imports are lazy so pure helpers and unit tests run with only
the Python standard library in an offline Git snapshot.

### `recorded_command(args)`

Record numerical options and path placeholders, never the caller's raw argv.

### `save_json(path: Path, value) -> None`



### `sha256_file(path: Path) -> str`



### `wilson(errors: int, shots: int, z: float=1.959963984540054)`

Wilson score interval for a binomial proportion (same convention as archives).

### `symmetric_quantize_rows(rows, bits: int)`

Symmetric per-output-channel fake quant in pure Python.

Each row is one output channel.  ``scale = max|row|/(2**(bits-1)-1)`` and
values are rounded to nearest, clamped to ``[-qmax, qmax]``.  This mirrors
the torch implementation used by the script.

### `global_magnitude_prune_rows(rows, ratio: float, protect_last: bool=True)`

Global unstructured magnitude pruning in pure Python.

Rows (or the flattened weights of all rows) are pooled; the smallest
``round(total * ratio)`` absolute values are zeroed.  ``protect_last``
leaves the final row (output layer) untouched.  Returns
``(pruned_rows, removed_count, pooled_count)``.

### `per_shot_bad(pred, labels)`

Boolean array marking shots where any logical observable differs.

### `make_csv_row(distance, seed, condition, *, bits=None, prune_ratio=None, shots=None, errors=None, mwpm_errors=None, paper_value_pct=None, status='passed', source='recomputed')`



### `condition_specs(prune_ratio: float)`



### `missing_inputs(args)`

Report every expected input absent from the current snapshot.

### `archived_rows_for_blocked(archive: Path, seeds)`

Read archived FP32/MWPM final counts without pretending to re-evaluate.

### `write_blocked_outputs(args, missing, started)`

Write explicit blocked artifacts; never invent numerical PTQ results.

### `verify_author_source(source: Path, archive: Path)`



### `import_runtime()`



### `make_model_and_loader(args, q, torch, nn, DataLoader)`



### `iter_weight_modules(model, nn)`



### `fake_quantize_weight_(weight, bits: int, torch)`



### `quantize_model_weights_(model, bits: int, torch, nn)`



### `apply_global_magnitude_pruning_(model, ratio: float, protect_last: bool, torch, nn)`



### `predict_bad(model, loader, labels, np, torch)`



### `load_archive_baseline(args, seed, circuit, dataset, np, pymatching=None)`

Load same-batch archive predictions, or fall back to PyMatching.

### `paired_stats(neural_bad, mwpm_bad)`



### `evaluate_seed(args, seed, runtime, q, circuit, template, dataset, loader, state, baseline_bad, baseline_errors, archive_neural_bad)`



### `summarize(records, condition_names)`



### `load_paper_reference(path)`



### `csv_rows(records, distance, paper_reference)`



### `write_outputs(args, result, rows)`



### `main(argv=None)`



## [yan_prefix.py](scripts/yan_prefix.py)

Pair four nested training sizes within each lookup trial on the d=3 channel.

### `paired_votes(keys, labels, joint, base, sizes=SIZES)`



### `main()`



### `main.evaluate(seed, sizes)`



## [yan_resources.py](scripts/yan_resources.py)

Yan et al., PMLR 306, Table 2. Count retained TCN MACs, bound layerwise clocks.

### `measure(source)`

Trace a single inference. No trained weights are needed for dimensions.

### `ceildiv(a, b)`



### `cycles(n, layers, final, parallel)`

Bounds valid even when the layerwise sparsities differ.

### `compare(trace)`



### `main()`



## [yan_scale.py](scripts/yan_scale.py)

Yan Fig. 3a. Compare both training sizes, keeping selection and final tests separate.

### `selected(history, size, seed)`



### `differences(errors)`

Per-shot mean over fixed seeds, then pair methods on the same 50,000 shots.

### `crossover(paired)`



### `above_matching(paired)`



### `compare(size, actual, mwpm, distance=3)`



### `replay(source, folder, size, sig)`

Verify the actual best weights and all saved predictions on the training device.

### `summarize(root, source=None, distance=3)`



## [yan_scale_overlap.py](scripts/yan_scale_overlap.py)

On fixed detector inputs, split the LER change by membership in BOTH training sets.

### `samples(c, ref)`



### `keys(x)`



### `membership(inputs, small, large)`



### `contributions(group, wrong, mwpm)`



### `population(c, trains, tests)`

Use the complete d=3 channel, checking all six predictions on the sampled inputs.

### `analyze(distance, root)`



## [yan_scale_population.py](scripts/yan_scale_population.py)

Full-channel evaluation for both completed matched MLP training sizes.

### `infer(source, root, dest)`



### `summarize(dest)`



## [yan_selection_bound.py](scripts/yan_selection_bound.py)

Exhaustive 100-epoch selection check for Yan Fig. 3a Large MLP.

### `pct(y, d)`



### `tol(y, d)`



### `load_histories(d)`



### `analyze(d)`



### `main()`



## [yan_shared_coverage.py](scripts/yan_shared_coverage.py)

Joint shared-coverage feasibility for Yan Fig. 3a Large MLP.

### `read_pct(y, bounds)`



### `band_for_rate(a, b, low, high)`

p interval for a + p*(b-a) in [low, high].

### `common_band(bands)`



### `error_rate(groups, key, seed=None)`



### `scalar_rate(groups, field)`



### `endpoint_band(y, bounds, extra_pp=0.0)`



### `analyze_split(d, groups, extra_endpoint_pp=0.0, calculate_extra=True)`



### `intersection(a, b)`



### `main()`



## [yan_si1000.py](scripts/yan_si1000.py)

Yan et al., Table 20. Test the four Stim noise slots specified in protocol.md.

### `circuit(distance, p)`



### `trial(code, decoder, seed, shots)`



### `summary(d, k, trials)`



### `run()`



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



## [zen_all_p.py](scripts/zen_all_p.py)

Certify continuous Fig. 9b stabilizer-baseline quadratic-fit bounds.

### `_power_to_bernstein(poly, lo, hi)`

Bernstein coefficients of polynomial in t on p=lo+(hi-lo)t.

### `certify(poly, lo=Fraction(0), hi=P_MAX, depth=0)`

Return a Bernstein certificate for poly<0, subdividing as needed.

### `certify.value(x)`



### `_bound(curve)`



### `run()`



### `main()`



## [zen_channels.py](scripts/zen_channels.py)

Exact independent Pauli-channel sensitivity scan of Zen Fig. 8e/9a.

Only the all-after/joint rule is the saved Eq. (1) baseline. Other rules
are explicit alternatives, never fitted per point. Python standard library.

### `signature(x, z, checks)`



### `channels(row, mode, zs, start, end, cx)`

Return one offset counter per independent elementary noise channel.

Offsets include identity if a nontrivial physical fault is invisible.
Before-H noise is conjugated through that H, then the remaining suffix.

### `distribution(offsets, p, nbits)`

XOR convolution; positive masses avoid cancellation at low p.

### `evaluate(offsets, p, mode, lut)`



### `run()`



### `write_output(result, output)`



### `main()`



## [zen_coefficients.py](scripts/zen_coefficients.py)

Compare Zen Fig. 9b fit labels with exact low-noise and common-weight curves.

### `_low_order(values)`



### `_strict_coefficient(curve)`



### `_values(curve, pvals)`



### `_hull(points)`



### `_hull.cross(o, a, b)`



### `_segment_box(a, b, box)`



### `_intersects_box(hull, box)`



### `_curves_by_class()`



### `run()`



### `main()`



## [zen_concatenation.py](scripts/zen_concatenation.py)

GF(2) check of Zen et al. PRX 15, 041012 Fig. 24: [[49,1,9]] Steane |0>_L.

Standard library only. Paulis are (x mask, z mask, i^phase). Eight inner Steane
blocks use the Fig. 8(a) circuit (seven data wires plus its flag); the outer
transversal gates use the same 14 gates, with block 7 as the outer alarm block.

### `load_base()`



### `syn(v)`



### `log(v)`



### `build_gates()`



### `conj(p, op, q)`



### `evolve(gens, gates)`



### `pmul(a, b)`



### `make_basis(gens, n=64)`



### `expect(gens, bas, p, n=64)`



### `pl(x, z)`



### `rank(vs)`



### `block_index(x, z)`



### `min_weight(bases, state=False)`



### `conj_err(x, z, op, q)`



### `after_hamming(v)`

Each nonzero Steane syndrome is the binary index of a bit (1..7).

### `two_level(v)`



### `single_fault(gates)`



### `invisible_flip(gates, checks)`

Minimum order through four for a logical X and no other state change.

Use ALL state checks (data, flag bits and encoded alarm). Single fault
signatures add by XOR. Two faults sharing a gate can be merged into
one Pauli at that gate, so we look for shortest disjoint witnesses.

### `invisible_flip.signature(x, z)`



### `compute()`



### `write_outputs(m, out_path)`



### `main()`



## [zen_curve_classes.py](scripts/zen_curve_classes.py)

Exact polynomial identity classes among archived Zen Fig. 9 candidates.

### `_expanded(values)`

Expand sum_k values[k] p^k (1-p)^(N-k), in integer monomials.

### `_poly_by_order(values)`



### `_mul(a, b)`



### `_mass(gates, mode)`



### `_curves(gates, mode, table)`



### `_same_ratio(a, b)`



### `_same_poly(a, b)`



### `_paper_rows()`



### `_probabilities(curve, p)`



### `_check_points(curves, rows, expected, printed=False)`



### `run()`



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



## [zen_distinguish.py](scripts/zen_distinguish.py)

Quantify Fig. 9b curve separation at the paper's finite per-point budget.

### `evaluate(accepted, failed, p)`



### `sigma(q, acceptance)`



### `main()`



## [zen_fault_orders.py](scripts/zen_fault_orders.py)

Fault-order decomposition of the Zen et al. Fig. 9b Surface-17 comparison.

Independent pure-Python 3.9 replay of scripts/zen_surface17.py (no Stim, no
NumPy).  For each of the two published circuits (Fig. 8e flag-assisted and
Fig. 9a stabilizer-measurement) it propagates every gate-fault Pauli through
the remaining gates and decomposes, by the total number of faulty gates k,
the acceptance mass and the accepted-and-logically-failed mass:

    Q(p) = sum_k p^k (1-p)^(N-k) * Fail_k / sum_k p^k (1-p)^(N-k) * Acc_k

where Acc_k counts accepted events with exactly k faulty gates and Fail_k the
accepted ones that also flip the logical value under the minimum-weight Z
recovery.  The scaled integer counters follow scripts/zen_steane_ordering.py;
the model (gate order, per-gate depolarization, four-all-zero flag
acceptance, minimum-weight recovery) reproduces scripts/zen_surface17.py.

Output: the directory of --output receives metrics.json and comparison.csv.
The old exact solution (results/zen-surface17-20261211/metrics.json) is
checked point by point.  For the seven flag points that miss the figure
tolerance the script reports how much single-, double- and higher-order
(k>=3) failures contribute, and whether removing *all* third-order-and-above
failures while keeping every originally accepted event would bring the paper
reading back inside the original tolerance band.

### `popcount(x)`

Python 3.9 compatible bit count (int.bit_count needs 3.10+).

### `gate_faults(kind, sites)`

Equiprobable non-trivial Pauli labels on a gate: (xbits, zbits).

### `hadamard(x, z, q)`



### `cnot(x, z, c, t)`



### `propagate(x, z, gates)`



### `anticommutes(x, z, cx, cz)`



### `build_checks(mode, zs)`



### `decoder_lut(zs)`

Minimum-weight X recovery on the published Z checks (reproduces the
decision table used by scripts/zen_surface17.py for both circuits).

### `build_circuit(row)`



### `fault_offsets(gates, checks)`

For each gate, Counter of signature offsets produced by its labels.

### `decompose(gates, mode, zs)`

Integer path counts split by faulty-gate order k and final signature.

### `weights(p, N)`



### `normalised(decomp)`



### `_div(num, den)`



### `tolerance_band(q, acceptance)`

Same 10^0.06 reading band and 4 sigma sampling tolerance as the run.

### `point_analysis(p, N, decomp)`



### `point_analysis.buckets(shares)`



### `retained_interval(q_min, q_max, acceptance, target)`

Allowed fraction of high-order failures retained, with acceptance fixed.

### `retained_interval.roots(a)`



### `shared_interval(points, indices)`



### `run()`



### `write_output(result, output)`



### `main()`



## [zen_fits.py](scripts/zen_fits.py)

Offline finite-window fits of Zen Fig.21; Python 3.11 standard library.

### `load(path)`



### `forward(a, b, p)`

Positive Bernstein-form path weights, not ordinary power coefficients.

### `forward.mass(weights)`



### `fit(points, rule)`



### `compatible(value, target, tolerance)`



### `inputs()`



### `run()`



### `main(output)`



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



## [zen_grid.py](scripts/zen_grid.py)

Replay all public 2D Surface-17 flag circuits against PRX Fig. 9b.

### `compact(text)`

Relabel only active ancillas. Never reorder simultaneous CX pairs.

### `inputs()`



### `kernels(ops, checks)`

For each gate, count its faults by final syndrome, Z and flag signature.

### `align(row, target)`

Match four flags by data neighbours, never by the measured error rate.

### `align.neighbors(circuit, q)`



### `exchange(row)`



### `crosscheck(row, mode, zs, grid, acc, rates)`



### `replay(sample=False)`



### `main()`



## [zen_grid_plot.py](scripts/zen_grid_plot.py)

Plot Fig. 9b and residuals from an existing zen_grid.py CSV.

### `plot(source)`



## [zen_joint_recovery.py](scripts/zen_joint_recovery.py)

Jointly search Zen Fig. 8e order classes and fixed recovery tables.

### `table_fail(per, table)`



### `curve_bundle(gates, mode, papers)`



### `table_result(bundle, probes, table)`



### `run()`



### `main()`



## [zen_layout_hulls.py](scripts/zen_layout_hulls.py)

Test paired Fig. 21 fit-label compatibility for five archived circuits.

### `_bernstein(coefficients, p)`



### `load_points()`



### `_point(index, p, a, q)`



### `analyze(points)`



### `run()`



### `main()`



## [zen_layouts.py](scripts/zen_layouts.py)

Recompute 20 archived and two printed seven-qubit Steane |0> layout candidates against PRX Fig. 10.

Stdlib-only. Reuses the Clifford/scoring core in zen_shor.py (parse_circuit,
Pauli, State, evaluate_axis).  The Steane generators come from
references/zen-table1.json; the 20 candidate circuits and physical placements
come from references/zen-layouts.json (fixed GitHub commit 849341f5, MIT).

Usage: python3.11 -B scripts/zen_layouts.py --output DIR/metrics.json
writes comparison.csv (LF) into DIR.

### `adjacent(a, b)`



### `layout_dir(path)`



### `parse_place(item)`



### `load_inputs()`



### `resources(ops)`



### `process_file(f, table1, places)`



### `layout_key(row, place)`



### `build()`



### `main()`



## [zen_orders.py](scripts/zen_orders.py)

Classify ideal-equivalent CX schedules for Zen Fig. 8e by wire order and fault counts.

### `ideal(gates)`



### `wires(gates)`



### `schedules(a, b, order)`



### `schedules.available(mask)`



### `schedules.count(mask)`



### `decompose(gates)`



### `evaluate(d, points, base)`



### `main()`



## [zen_recovery_space.py](scripts/zen_recovery_space.py)

Exhaust all fixed 4-check binary recovery tables for Zen Fig. 9b.

### `run()`



### `main()`



## [zen_shared_fit.py](scripts/zen_shared_fit.py)

Jointly test Zen Fig. 21 grid acceptance and conditional-error labels.

### `hull(points)`



### `hull.cross(o, a, b)`



### `_segment_box(a, b, box)`



### `intersects(h, box)`



### `x_slice_bounds(h, interval)`



### `_mass(paths, p)`



### `witness(data, scale, box)`

Try the printed center, then interior points in the rounding band.

### `all_joint()`



### `run()`



### `main()`



## [zen_shor.py](scripts/zen_shor.py)

Recompute the 18 Shor archive circuits from Zen et al. on both logical axes.

Stdlib-only port of scripts/zen_table1.py scoring, runnable without Stim.  Targets
and Table I resources come from references/zen-table1.json; circuits come from
references/zen-shor.json.  Usage: python3 scripts/zen_shor.py --output DIR/metrics.json
writes comparison.csv (LF) into DIR.

### `class Pauli()`

i**ph X^x Z^z (int bitmasks).

### `Pauli.__init__(self, n, x=0, z=0, ph=0)`



### `Pauli.copy(self)`



### `Pauli.set_axis(self, q, axis)`



### `Pauli.get_axis(self, q)`



### `Pauli.from_word(cls, n, word)`



### `Pauli.restrict(self, nn)`



### `Pauli.extended(self, nn)`



### `Pauli.mul(self, other)`



### `Pauli.commutes(self, other)`



### `Pauli.conjugate_gate(self, name, targets)`



### `Pauli.after(self, ops)`



### `class State()`

Stabilizer state: +1 generators with exact phases.

### `State.__init__(self, gens)`



### `State.zero(cls, n)`



### `State.copy(self)`



### `State.apply(self, name, targets)`



### `State.apply_pauli(self, p)`



### `solve_linear(vectors, target)`

GF(2) coeff mask of target in row span, or None.

### `expectation(state, obs)`

Expectation of obs on a +1 stabilizer state: 0, 1 or -1.

### `parse_circuit(text)`



### `signature(error, checks)`



### `possible_faults(size, sites)`



### `light_signatures(checks, n)`



### `target_control(n, checks, logical_axis)`



### `evaluate_axis(ops, code_words, logical_axis, n, css=True)`



### `classify(path)`



### `process_file(item, table1)`



### `main()`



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

## [zen_surface17_lookup.py](scripts/zen_surface17_lookup.py)

Audit Zen et al. Fig. 9b lookup/recovery rules and diagnostic tie-breaks.

Pure Python standard library.  Exact integer-path propagation of every gate
Pauli fault reproduces scripts/zen_surface17.py without Stim or NumPy.  The
primary result keeps the original minimum-weight X recovery (ascending
lexicographic tie-break on the nine-bit X pattern).  Diagnostic variants test
reverse-lexicographic, 3x3 column-major, random-tie-break expectation, and an
unrestricted per-syndrome four-Z-check lookup floor.  None of the diagnostics
replace the original pass/fail judgment.

### `tolerance_band(q, acceptance)`



### `column_major_key(bits)`

3x3 row-major data qubit q=3r+c mapped to column-major bit order.

### `data_masks(zs)`



### `recovery_analysis(zs)`

Enumerate minimum-weight X patterns and build all fixed lookup variants.

### `signature_mass(gates, mode, zs)`

Integer path counts by faulty-gate order k and final check signature.

### `weighted_syndrome(mass, mode, p, total_labels)`

Acceptance and weighted (syndrome, logical-bit) masses at one p.

### `evaluate_luts(mode, mass, total_labels, p, luts, odd_fraction)`



### `scan_upstream(path)`



### `cached_archive_audit()`



### `compute(upstream=None)`



### `metrics_view(result)`

Compact metrics view; full bounds and saved values stay in CSV.

### `write_outputs(result, output_path)`



### `main()`



## [zen_surface_layouts.py](scripts/zen_surface_layouts.py)

Surface-17 logical zero on the two layouts in Zen et al. Fig. 21.

### `load(name)`



### `all_to_all(ref)`

Check the published temporal order on each wire, allowing disjoint swaps.

### `all_to_all.order(p)`



### `archived_grid()`



### `scores(a, q, mc)`



### `sensitivity(visible, label)`

Inclusive lower/upper counts if each y-center can move by one pixel.

### `compare_layouts(grid, full, numerator, denominator)`

Sign of grid - full on 0 < p < 1/3, by exact integer coefficients.

### `compare_layouts.product(a, b)`



### `compare_layouts.value(i)`



### `run()`



### `main(out)`



## [zen_syndromes.py](scripts/zen_syndromes.py)

Check uniqueness of an X correction class for accepted Steane state preparations.

### `signature(x)`

Pack flag bits above three auxiliary checks, 24 data checks and logical Z.

### `singles(gates)`



### `summarize(labels)`



### `summarize.counts(a)`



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



## [zen_weights.py](scripts/zen_weights.py)

Replay all 160 Zen Fig. 21 points and certify shared log-fit weights.

### `signature(x, z, checks)`



### `masks(word)`



### `pullback(gate, x, z)`

Conjugate a Pauli by a self-inverse Clifford, ignoring its sign.

### `five_points(gates, words, recovery)`

Port the XOR convolution in zen_surface17 to the standard library.

### `replay()`



### `inequalities(block, panel)`

Return nearest integer coefficients of SCALE * G, where G w <= 0.

### `packing(rows)`

Exact simplex: maximize sum(x), with (shift + rows) x <= shift.

### `weighted_fit(points, weights)`



### `certify(rows)`



### `groups(blocks)`



### `run()`



### `run.compare(group, sample, key, panel, current)`



### `main(output)`
