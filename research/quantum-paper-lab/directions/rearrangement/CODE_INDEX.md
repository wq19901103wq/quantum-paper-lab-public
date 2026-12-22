# 原子重排：代码目录

![原子重排的计算模块如何从输入得到指标](figures/code-index.svg)

由总仓库 `scripts/render_code_index.py` 生成；不包含第三方源码和测试。

[方向说明](README.md) · [论文清单](PAPERS.md) · [运行记录](RESULTS.md)

## [assignment.py](scripts/assignment.py)

二维原子分配的共用输入、SciPy 求解和距离统计，不生成物理搬运轨迹。

MMH 来自 Yan et al., AAAI 2026, DOI:10.1609/aaai.v40i32.39967，
pp.27487–27488：先最小化最长欧氏距离，再最小化该约束下的距离平方和。
这里只组合 SciPy 的 Hopcroft–Karp 和 Jonker–Volgenant，不重写匹配器。

### `occupancy_points(case)`

把二值 occupancy 和半开矩形 target 转为 (原子坐标, 目标坐标)。

坐标为行、列，单位为格点；各行为一个点。沿用 HiPARS/smoke 的输入格式，
不抽样、不移除目标内已有原子，也不丢掉原子不足的输入。

### `minimax_assignment(squared_distances)`

返回 (目标索引, 原子索引, 最优距离平方阈值)。

输入为非空、有限的 (目标数, 原子数) 平方欧氏距离，原子数不少于目标数。
在排序去重的距离平方上二分，与正文对距离阈值二分等价，避免容差停机。
阈值图用布尔邻接矩阵，零距离同样是有效边；HK 覆盖每个目标即为可行。
第二阶段只允许阈值以内的边，复用 SciPy 最小费用分配。
原文定义等数量匹配；多余原子时覆盖全部目标的矩形形式是本地扩展。

### `solve_assignment(atoms, targets, method='sqeuclidean')`

分配所有二维目标，返回状态、逐对坐标、费用、几何距离和规划秒数。

method 为 cityblock、euclidean、sqeuclidean 或 mmh。前三者最小化对应
费用和；mmh 按 (最长距离, 距离平方和) 依次优化，其 objective 为第二级
平方和，bottleneck_distance 为第一级最优值。距离沿用输入单位。
计时包括距离矩阵与匹配，不含输入生成、逐对记录和文件写入。
不足原子返回 insufficient_atoms；空目标返回零费用。这里没有碰撞规避、
多余原子清除、运动学或损耗模型，assigned 只表示找到一一分配。

## [astra_atomflow_review.py](scripts/astra_atomflow_review.py)

Offline AtomFlow timing sensitivity review. All costs are scenario cycles.

### `timing()`



### `costs(moves, cols)`



### `review()`



### `dump(path, data)`



### `digest(path)`



### `main(out)`



## [atomflow_100mhz_cycles.py](scripts/atomflow_100mhz_cycles.py)

Theoretical 100 MHz cycle interval for the AtomFlow 16x16 rearrangement kernel.

Source-visible loop bounds come from references/atomflow-hls/atomflow_controller.cpp
and references/atomflow-hls/paper-sec4.txt.  This is a transparent loop-count model,
not HLS synthesis, RTL simulation, or a board measurement.  Python 3 standard library
only; deterministic output (no timestamps or private paths).

### `_ms(cycles)`



### `compute_case(rows, cols, zone_rows, zone_cols, atoms, targets, moves, s1_moves_central=5)`

Return source-visible loop-count bounds for one geometry/move count.

### `evaluate()`



### `comparison_rows(data)`



### `comparison_rows.add(item, scenario, lower, upper, paper_cycles=None, formula='')`



### `write(output, data=None)`



### `main()`



## [atomflow_arrivals.py](scripts/atomflow_arrivals.py)

Invert AtomFlow Fig. 8 arrivals under shared stamps and FIFO constraints.

### `load()`



### `fixed_arrivals(stamps)`



### `replay(arrivals, moves, overhead, speed)`



### `boundaries(arrivals, moves, chart, scale, tag)`



### `solve(packets, moves, chart, scale)`



### `main()`



## [atomflow_clock.py](scripts/atomflow_clock.py)

Exact shared packet-period interval for the digitized AtomFlow Fig. 8.

### `load()`



### `exact_interval(packets, moves, chart, scale)`



### `replay(arrivals, moves, overhead, speed)`



### `evaluate(arrivals, moves, chart, scale, label, stamps)`



### `summarize(rows)`



### `finite_json(value)`



### `main()`



## [atomflow_decisions.py](scripts/atomflow_decisions.py)

Replay the Fig. 7 discard and parking decisions in the original row sorter.

### `trace(src, ap, images, original)`



### `ends(cols, n)`



### `discard(cols, n)`



### `analyze(original, inner, events)`



### `analyze.mirrored(cols)`



### `main()`



## [atomflow_edges.py](scripts/atomflow_edges.py)

Replay the two archived Fig. 7 operation sequences and audit outer parking.

### `run_sequence(initial, moves)`



### `balanced(row, state)`

Counterfactual final packing only. Preserve the number left by the moves.

### `analyze(data, inner)`



### `main()`



## [atomflow_grid.py](scripts/atomflow_grid.py)

Replay the streamed AtomFlow sorter on Fig. 7a and 7c, then compare to 7b.

### `check(path, sha)`



### `grid(images, name)`



### `simulate(src, ap, images, version)`



### `occupied(bits, rows=24, cols=24)`



### `apply_move(state, flags, steps)`

Pair tones in order. All pickup sites are cleared before any placement.

### `compare(data)`



### `main()`



## [atomflow_pacing.py](scripts/atomflow_pacing.py)

Replay AtomFlow Fig. 8 from predicted packet stamps and fixed FIFO models.

### `load()`



### `replay(arrivals, distances, overhead, speed)`



### `evaluate(packet_rows, moves, chart, scale, t0, delta, tag, explicit_arrivals=None)`



### `summarize(rows, scale)`



### `uncertainty(packet_rows, moves, chart, scale)`



### `main()`



## [atomflow_packets.py](scripts/atomflow_packets.py)

Test AtomFlow Fig. 8 timestamp alignment and Fig. 7 parking priority, separately.

### `read_notebook(path)`

Read the historical PNG and text only. Never execute notebook cells.

### `read_notebook.blue(x, y)`



### `packets(raw)`



### `timing(raw, trace)`



### `parking(inner)`



### `main()`



## [atomflow_parking.py](scripts/atomflow_parking.py)

Run the Fig. 7 sorter with reversed parking priority in a temporary source copy.

### `simulate(src, ap, images)`



## [atomflow_queue.py](scripts/atomflow_queue.py)

AtomFlow Fig. 8 queue replay and public Table I output recalculation.

Python 3.11 standard library only. No notebook execution or network access.

### `validate(source)`



### `fifo(arrivals, durations)`

Direct FIFO recursion; idle excludes time before the first arrival.

### `prefix_queue(arrivals, durations)`

Independent closed form: F_i=P_(i+1)+max_(j<=i)(a_j-P_j).

### `threshold(arrivals, durations)`

Largest interval multiplier r yielding zero post-first idle.

### `scaled(arrivals, r)`



### `summary(arrivals, durations)`



### `public_table()`

Notebook cell 31, five cleaned runs; never includes cell 29.

### `calculate(source)`



### `serialize(metrics, rows)`



### `main()`



## [atomflow_routing.py](scripts/atomflow_routing.py)

Trace labeled atoms through the archived AtomFlow Fig. 7 actions.

### `trace(data, moves)`



### `analyze(data, inner)`



### `main()`



## [atomflow_storage.py](scripts/atomflow_storage.py)

Exhaustive test of a shared priority order for AtomFlow Fig. 7 side storage.

### `prefix_errors(rows, field)`



### `analyze(source)`



### `main()`



## [atomflow_table_bounds.py](scripts/atomflow_table_bounds.py)

Bounds for whether AtomFlow's public five timings could be a subset of Table I.

### `summarize(values, sample=False)`



### `continuous_bounds(mean)`



### `enumerate_grid()`



### `run()`



### `main()`



## [atomflow_table_steps.py](scripts/atomflow_table_steps.py)

Exact conditional 0.1 ms grid diagnosis for AtomFlow Table I timings.

### `window(center, quantum)`



### `summary(full_ticks, ddof)`



### `enumerate_grid(route, ddof)`



### `describe(rows)`



### `run()`



### `main()`



## [atomflow_timeline.py](scripts/atomflow_timeline.py)

Replay AtomFlow Fig. 8 from saved author outputs, without running notebook code.

### `check(path, expected)`



### `distance(steps)`

Each leg is axial. Parallel traps finish when the last one arrives.

### `read_moves(path)`



### `read_chart(path)`



### `replay(moves, overhead, speed)`



### `compare(source)`



### `plot(rows, dest)`



### `main()`



## [atommovr_axis.py](scripts/atommovr_axis.py)

Offline 100-shot compatibility check for AtomMovr Fig. 3 lower-bound sizes.

Uses only the Python 3 standard library.  The primary input is the archived
paired shots (Euclidean and grid bottleneck distances from each initial state).

### `sha256_file(path)`



### `mean_and_sd(values, ddof=1)`



### `read_paper(path)`



### `read_metrics_rows(path)`



### `read_paired_zip(path)`



### `load_inputs(base=BASE, zip_path=None, metrics_path=None, author_path=None)`



### `check_original_means(paired, metrics_rows)`



### `quantile(sorted_values, probability)`



### `bootstrap_critical(paired, two_batch_se, resamples, seed)`

Two independent 100-shot resamples per stratum, preserving distance pairs.

### `analyze_mapping(mapping, label, paired, metrics_rows, paper, resamples, seed)`



### `analyze(paper, metrics_rows, paired, resamples=RESAMPLES, seed=SEED)`



### `compact_for_json(metrics, source)`

Keep detailed per-cell values in CSV; JSON keeps concise evidence.

### `format_csv_rows(rows)`



### `main()`



## [atommovr_order.py](scripts/atommovr_order.py)

Offline Fig.3 algorithm order; Python standard library only.

### `fit(x, y)`

Profile the weighted nonlinear objective; covariance scaled by RSS/(n-2).

### `fit.profile(b)`



### `load()`



### `percentile(a, p)`



### `interval(a)`



### `summarize(draws)`



### `analyze(reps=REPS)`



### `main()`



## [atommovr_pairs.py](scripts/atommovr_pairs.py)

Offline Fig.5c analysis; Python standard library, no pickle or simulation.

### `require(condition, message)`



### `read_npy(raw)`

Read only primitive C-order NPY v1/v2/v3 with exact payload length.

### `transition_bounds(small, large, shots)`

Sharp Frechet bounds from success marginal counts.

### `transitions(left, right)`



### `read_endpoints(path, wrong, shots)`



### `analyze(local=LOCAL, author_path=AUTHOR)`



### `main()`



## [atommovr_paper.py](scripts/atommovr_paper.py)

Offline AtomMovr Fig. 4 contours and Fig. 5 common setting.

### `folder(fig, author=False)`



### `metrics(fig, author)`



### `smooth(grid)`



### `roots(x, y)`

Keep both ends of exact unity intervals and every intermediate tie.

### `figure4(author)`



### `filled()`



### `figure5(author)`



### `analyze()`



### `analyze.compare(kind, coordinate, x, u, v)`



## [atommovr_regions.py](scripts/atommovr_regions.py)

Fig.5c central-square supply, offline and standard-library only.

### `region(pool, shot, side)`

SEPARATE: channel order [Rb, Cs], Cs left of column 10.

### `summarize(records)`



### `mixed_strata(records, match_wrong=False)`



### `adjacent(left, right)`



### `analyze()`



### `check_author(metrics)`

Optional independent reconstruction with upstream SEPARATE arrays.

### `main()`



## [atommovr_rounds.py](scripts/atommovr_rounds.py)

AtomMovr Fig. 5c. Diagnose stalling while keeping the 30-round data intact.

### `classify(record, endpoint)`



### `analyze()`



## [atommovr_scale.py](scripts/atommovr_scale.py)

Offline Fig.5c scale comparison.

### `fisher_two_sided(a, b, n=SHOTS)`



### `holm(pvals)`



### `pair_bounds(a, b, n=SHOTS)`



### `paired_table(left, right)`



### `change_counts(t)`



### `permutation_p(c1, c2)`



### `patterns(columns)`



### `extract(source)`



### `transitions(counts)`



### `analyze(summary=None)`



### `analyze.flag(a, p)`



### `main()`



## [atommovr_supply.py](scripts/atommovr_supply.py)



### `pmf(n, p)`



### `joint(p, n=400, t=50)`



### `direct(p, n=400, t=50)`



### `interval(q, alpha=0.05)`



### `interval.quantile(x)`



### `split(a, b, u, v)`



### `calculate()`



### `main()`



## [atommovr_time.py](scripts/atommovr_time.py)

Offline Fig. 5e conditional mean curve comparison (standard library).

### `visible(a, l, p)`



### `validate(d)`



### `crossings(points)`



### `stats(points)`



### `optimum(d, a, l, indices)`



### `analyze(author, fresh)`



### `main()`



## [atommovr_transport.py](scripts/atommovr_transport.py)

Archived Fig.5c transport relaxation; Python 3.11 standard library.

### `transport(sources, targets)`

Nearest-source bound and exact injective bottleneck, in lattice steps.

Incremental integer thresholds retain the matching. Breadth-first
augmenting paths avoid recursion limits and revisit all unmatched targets
whenever an augmentation can change the alternating graph.

### `transport.augment(root)`



### `targets(side, species)`



### `summarize(records, key)`



### `threshold_check(records, key)`

Success must be exactly equivalent to distance <= T.

### `analyze()`



### `main()`



## [build_hipars.py](scripts/build_hipars.py)

Build the pinned upstream sources; only a standard-library portability patch is applied.

### `run(args, **kwargs)`

将 Path 等参数转为字符串后执行子进程；非零返回码立即抛错。

### `git_output(path, *args)`

读取指定源码仓库的 Git 输出；用于校验提交和本地修改。

### `main()`

按 upstream.lock.json 获取或核验源码，在构建副本内打可移植性补丁。

校验 Python/OpenMP 架构，编译并安装本地扩展，导入成功后保存构建记录；
不修改原作者 checkout，也不将平台二进制当作通用 wheel 发布。

## [cnn_assignment.py](scripts/cnn_assignment.py)

CNN 分配参考实现：数据生成、按论文编码、小型 CNN 与评估。

按 Applied Sciences 14, 7877 (2024) §2–§4 实现：n×n 网格上恰好 m² 个原子，
目标为居中 m×m 方块；代价为欧氏距离平方（α=2，越界用大罚 M），用 SciPy
Hungarian 求最优分配作为监督标签。标签按论文做数位拆分（10×10 拆 2 位，
更大网格拆 3 位），CNN 以 MSE 回归训练，统计单位置准确率与整阵列
（98%/99%/100% 正确）比例，并计时对比 SciPy 求解。

论文未给出网络各层通道数与训练轮数，本地采用明确记录的小模型默认值；
数据集规模也小于论文（200k–1M），只作口径明确的有限对照。

### `target_block(n, m)`

返回居中 m×m 目标的布尔矩阵；n、m 同奇偶时完全居中。

### `make_sample(n, m, rng)`

生成一个样本：恰好 m² 个原子的随机初态（行优先坐标列表）。

### `optimal_labels(n, m, atoms)`

返回长度 n² 的标签数组：空格为 0，原子格为其分配的目标格序号。

代价为欧氏距离平方（论文 α=2）。只在原子行 × 目标列的子矩阵上求
Hungarian（与论文带 M 罚的全矩阵 formulation 等价：M 只是禁止非法
源/终点）；原子数多于目标数时抛 ValueError。

### `digit_count(n)`

输出编码位数：10×10 用 2 位，更大网格用 3 位（按论文）。

### `encode_digits(labels, n)`

标签 (n²,) → (digits, n²)：百/十/个位各占 n² 维，'0' 记作 000。

### `decode_digits(pred, n)`

(digits, n²) 预测 → (n²,) 格序号；按位四舍五入后加权求和。

### `input_grid(atoms, n)`

原子序号列表 → (1, n, n) 初态图。

### `class AssignmentCNN(nn.Module)`

论文 §3 的小型参考网络：3×3 卷积（pad 1）+ ReLU + Dropout + 线性。

通道数 [16, 32, 16] 与训练轮数是本地默认（论文只说明随规模增减、
dropout 概率 0.005，未给具体数）；输出 digits×n²，与 encode_digits 对齐。

### `AssignmentCNN.__init__(self, n, channels=(16, 32, 16), dropout=0.005)`



### `AssignmentCNN.forward(self, x)`



### `train(model, inputs, targets, epochs=60, batch=64, lr=0.001, seed=0)`

MSE + Adam 训练；返回每轮末损失列表。数据已在 CPU 上。

### `position_stats(pred_labels, true_labels, atoms_mask)`

返回 (单位置准确率, 每个样本的原子正确比例数组)。

只统计初态为原子的格子（空格标签恒为 0，不计入分母）。

### `summarize(per_sample)`

论文 Table 1 口径：≥98%、≥99%、100% 正确各自占的样本比例（%）。

## [cnn_consistency.py](scripts/cnn_consistency.py)

CNN 分配论文 Table 1 指标与整数错位数分布的一致性诊断（仅标准库）。

### `count_range(N, q)`

两位小数 half-up 的百分比 q/100 所允许的整数计数区间 [lo, hi]。

### `sum_range(N, denom, p)`

N*denom 个位置上的总体正确率 p/100 所允许的整数错位和区间。

### `thresholds(denom)`



### `tier_names(ks)`



### `analyze(source, grid, m, N, acc, q, zero_tiers)`



### `joint(n, m, N, accuracy, perfect, mode)`

All four columns must come from the same histogram of wrong positions.

### `compare_archive()`



### `build_payload()`



### `write_outputs(output, payload)`



### `main(argv=None)`



## [cnn_label_ties.py](scripts/cnn_label_ties.py)

CNN 分配标签歧义诊断（仅标准库）。

对 Applied Sciences 14, 7877 (2024)（DOI 10.3390/app14177877）CNN 分配论文的
Table 1 三组规模 (n, m) = (10,7)、(13,9)、(21,13)，各固定生成 ≥20 个随机初态：

- 代价与 scripts/cnn_assignment.py 一致：整数平方欧氏距离（α=2），原子行 ×
  目标列子矩阵，目标是居中的 m×m 方块。
- 用纯 Python 整数 Hungarian 求一组最优解 L1（首解）。
- 再用 (m²+1)*cost + [目标格 == 该位置原标签] 做二级最小化：因为罚项至多 m²
  而系数是 m²+1，找出的解 L2 仍是最优代价，且在所有最优解中与原标签一致数
  最少，即与首解差异最大的最优标签。验证 L2 原代价不变、标签一一对应。
- 报告与首解的最小一致率、位置差异数与非唯一比例。
- 输出 --output 指定 metrics.json，并在同目录写 comparison.csv（LF）。

本脚本只作标签歧义诊断，不代替训练，也不宣称作者选了哪一个解。
仅使用 Python 3.11 标准库。

### `target_block_coords(n, m)`

居中 m×m 目标方块的格序号（行优先），与 target_block().ravel() 一致。

### `make_atoms(n, m, rng)`

无放回均匀抽取 m² 个格子并升序排序（确定性顺序），不按效果挑选。

### `squared_euclidean_cost(n, atoms, targets)`

返回 len(atoms) × len(targets) 的整数平方欧氏距离代价矩阵。

### `hungarian(cost)`

纯 Python 整数 Hungarian，求最小和指派。

返回 (rows_to_cols, min_cost)。cost 为 n×m 整数矩阵，n ≤ m。
O(n²m)，算术全为整数，无浮点容差。

### `second_level_matrix(cost, targets, original_labels)`

(m²+1)*cost + [目标格 == 该位置原标签]，整数。

original_labels[i] 是原子 i 在原（首个）最优解中获得的目标格序号。
该矩阵的最小化先保证最优代价不变，再在最优解中最小化与首解的一致数。

### `analyze_sample(n, m, atoms, sample_index)`

对一个初态做两次整数 Hungarian，返回该样本的标签歧义记录。

### `summarize(n, m, records)`

把一组的样本记录汇总成按规模的聚合指标。

### `read_existing_metrics(path=None)`

读旧训练的 metrics.json；找不到则返回 found=False，不中断。

### `build_differences(paper_rows, existing)`

论文 Table 1 与旧训练对应规模相减（百分点），旧数据缺失时为 None。

### `run_diagnosis(seed=19100, samples_per_size=20, existing_path=None)`

生成初态并逐样本分析，返回 (aggregates, per_sample, existing, diffs)。

### `write_outputs(output_path, payload)`

写 metrics.json 与同目录 comparison.csv（LF 行尾）。

### `build_payload(args, aggregates, per_sample, existing, diffs)`



### `main(argv=None)`



## [compare_atommovr_fig2a.py](scripts/compare_atommovr_fig2a.py)

Reconstruct the archived AtomMovr Fig. 2a, then compare the fresh simulation.

### `sigmoid(sites, threshold, slope)`



### `log_curve(t, a, b, c)`



### `metrics(successes, identity)`



### `author_data(source, out)`



### `plot(paper, fresh, out)`



### `compare(author_dir, out)`



### `main()`



## [compare_atommovr_fig2b.py](scripts/compare_atommovr_fig2b.py)

Compare the published and independently simulated final-filling distributions.

### `summarize(fractions, targets)`



### `extract(args)`



### `plot(author, fresh, output)`



### `compare(args)`



## [compare_atommovr_fig3.py](scripts/compare_atommovr_fig3.py)

Compare AtomMovr Fig. 3 times and Table 1 exponents with independent simulations.

### `read_figure(path)`

Recover arithmetic centers of the paper's ±10% bars on log axes.

### `read_figure.ms(y)`



### `read_reference(folder)`



### `read_shots(folder, method, i)`



### `compare_times(fresh, ref)`



### `fit(rows, xfield)`



### `plot(rows, out)`



### `main()`



## [compare_atommovr_fig4.py](scripts/compare_atommovr_fig4.py)

Compare completed Fig. 4 runs without drawing new samples.

### `compare(author_dir, fresh_dir, out)`



### `plot(delta, author, fresh, out)`



## [compare_atommovr_fig5de.py](scripts/compare_atommovr_fig5de.py)

Compare AtomMovr Fig. 5d/e on the author notebook's exact display slices.

### `metrics(identity, count, mean_ms, sufficient)`



### `author_data(source, out)`



### `time_slice(algo, layout)`



### `draw(paper, fresh, out)`



### `compare(author, out)`



### `main()`



## [diagnose_qrm.py](scripts/diagnose_qrm.py)

Inspect saved QRM failures without replacing the four-pass experiment.

### `main()`



## [fast_imports.py](scripts/fast_imports.py)

Lower bound on assignment distances for arXiv:2604.08669v1 Fig. 3.

The distance h to the complement of the target is 1-Lipschitz. The sum
of h at distinct starting sites cannot exceed the sum at all occupied
sites. Subtracting this from the total at the endpoints leaves at least
the sum over vacant targets. Both mean and maximum displacement are
therefore bounded below by this sum divided by the target count.

### `flat_potential(init_side, target_side)`

全阵列一维势；目标区 min(i+1,j+1,side-i,side-j)，区外 0。

### `potential_site(init_side, target_side, x, y)`

单个格点势：目标内到外沿最短欧氏步数，目标外 0。

### `log_binom(k, n, p)`

ln C(n,k) p^k (1-p)^(n-k)。

### `feasible_dist(p, n, s_min=N_TARGET)`

S >= s_min 的二项分布；logpmf 减最大值归一。返回 (S, 权重, P(S>=s_min))。

### `cond_moments(S, n, n_target, s1, s2)`

固定已装载总数 S 时 L 的期望与方差（不放回抽样，有限总体修正）。

### `marginal_moments(p, n, n_target, s1, s2, s_min=N_TARGET)`

对 S 的条件二项（截断到 >= s_min）用全方差公式求 E[L]、Var[L]。

### `cantelli_upper_bound(mu, var, a)`

下尾 Cantelli：若均值 mu>a，Pr[W(1024 平均)<=a]<=vw/(vw+(mu-a)^2)。

### `simulate(p, seed, n=N_INSTANCES, h=H, n_sites=N_SITES, n_target=N_TARGET)`

固定种子：先按条件二项抽装载总数，再不放回抽空格，计算 L。

### `half_last_digit(decimals)`



### `level_entries(p)`



### `monte_carlo_runs()`



### `build()`



### `csv_rows(levels)`



### `main(argv=None)`



## [fast_loading.py](scripts/fast_loading.py)

arXiv:2604.08669 Fig. 3. Supply and local geometry for i.i.d. loading.

Supply counts all draws. Displacement bounds condition on adequate supply.
Only the local nearest-source distance is floored and capped. Its expected
value cannot be used as a simulation of either assignment algorithm.

### `_betacf(a, b, x)`

Numerical Recipes Lentz 续分式；返回 I_x(a,b) 的比值部分。

### `_betai_log(a, b, x)`

I_x(a,b)。返回 (log 自然值, 双精度值)；极小时值可下溢为 0.0，log 仍准。

### `binom_le(k, n, p)`

P[Bin(n,p) <= k]。

### `binom_le_log10(k, n, p)`

P[Bin(n,p) <= k]，返回 (log10, 值)。尾极小时值可下溢、log10 仍准。

### `binom_ge(k, n, p)`

P[Bin(n,p) >= k]。

### `binom_ge_log10(k, n, p)`

P[Bin(n,p) >= k]，返回 (log10, 值)。

### `circle_counts(r_max)`

C_r = #格点 (dx,dy)，欧氏距离严格小于 r（r 为正整数阈值）。

### `disjoint_subsets(r, target_side=TARGET_SIDE)`

间距 2r 的互不相交目标子集大小（空球半径 <r 互不相交）。

目标边长 target_side，取 0,2r,4r,... < target_side，两轴各
floor((target_side-1)/(2r)) + 1 个位置；Chebyshev 间距 2r 保证欧氏
距离 >=2r，开球（半径 <r）两两不相交，对应事件在独立装载下独立。

### `_ball_offset_list(m)`

返回半径 < m 的格点偏移表 [(dx,dy), ...]。

### `second_moment_pmf(m)`

m 的空球事件的 N_m 的二阶矩所需几何量。

对偏移 δ=(i,j)，返回 overlap(δ)=|B∩(B+δ)| 的字典 {δ: overlap}；
由三角形不等式，|δ|>=2m 时 overlap=0，不进表；这里枚举行 |i|,|j| < 2m。

### `_site_pairs_offset_sum(target_side, i, j)`

矩形 target_side×target_side 中偏移 (i,j) 的点对数（有序对）。

### `supply_prob(p)`

q(p)=P[Bin(16129,p)<=10200]（即 <10201），附对数与生存尾。

### `avg_distance_lb(p, C)`

不筛样时的局部统计，最近原子距离取整后截到 13。

每个空目标格点 v 的指派原子至少位移 d_v（最近原子距），总位移 >=
sum_v d_v；E[d_v] >= sum_{m>=1} P(B_m(v) 全空) = sum (1-p)^{C_m}。

### `max_distance_lb_disjoint(p, C, K)`

不筛样时，局部最近距离最大值的期望下界。

M 为各目标到最近原子的最大距离，下取整后截到 13。
P(M>=1)=1-p^10201（至少一个目标空位）；对 m>=2，互不相交子集上
出现一个半径<m 空球（概率 (1-p)^{C_m}）则 P(M>=m) 至少为
1-(1-(1-p)^{C_m})^{K_m}。累计求和得 E[floor(M)] 的下界。

### `max_distance_lb_second_moment(p, C, m, target_side=TARGET_SIDE, n_target=N_TARGET, empty=None)`

P(M>=m) 的二阶矩下界：P(N_m>=1) >= E[N_m]^2 / E[N_m^2]。

其中 N_m 为目标内出现半径<m 空球的目标格点数。E[N_m^2] 用平移不变
的重叠表精确计算（目标矩形距阵列边界足够远，空球不越界）。
target_side/n_target 供测试传入小目标以独立核对。

### `max_distance_lb_combined(p, C, K)`

组合下界：m=1 用精确 P(M>=1)，m=2,3 用二阶矩，其余用互不相交子集。

### `max_distance_upper_tails(p, C)`

最近原子距离最大值的联合界 P(M>=m) <= min(1, 10201 (1-p)^{C_m})。

### `conditional_empty(count, p, n=N_SITES, k=N_TARGET)`

Probability a fixed set is empty given at least k atoms in n sites.

### `conditional_bounds(p, C)`



### `solve_bisect(f, target, lo, hi, iters=60)`

二分求 f(p)=target 的根；f 单调不减，域 (lo, hi)。

### `thresholds()`

反解装载率：整批可行概率到 0.5/0.9/0.99 及 q=1e-4 的 p。

### `thresholds.batch(p)`



### `coarse_loading_grid()`

metrics.json 用的装载率表（覆盖论文 50-80% 范围并含 P0）。

### `fine_loading_grid()`

comparison.csv 用的细装载率表（0.01 步长覆盖 50-80%，外加 P0）。

### `_supply_row(p)`



### `_distance_row(p, C, K)`



### `_merged_row(p, C, K)`



### `build()`



### `_csv_rows()`



### `write_output(result, out)`



### `main(argv=None)`



## [fast_matching.py](scripts/fast_matching.py)

FAST Fig. 3 conditional Hungarian baseline, no GNN or optical transport.

### `build(folder)`



### `build.array(dtype)`



### `grid(side, pitch)`



### `assignment(solve, n, sites, radius=200)`



### `run(solve, i, p=0.8)`



### `summarize(rows)`



### `evaluate(out, workers)`



## [fast_spacing.py](scripts/fast_spacing.py)

Geometry-only lower bounds for FAST Fig.3; Python standard library.

### `layer_expectation(distances, p=P, k=K)`

E[min(nearest occupied distance,d[k-1])]; exact truncated layers.

Ties can be processed separately: their geometric masses telescope.
If all sites are empty this finite surrogate equals the truncation radius.

### `local_distances(x, y, side=127)`

A 17x17 patch contains the global nearest 32, including boundaries.

From the nearest lattice site, choose six inward coordinates per axis.
These 36 sites are within sqrt(2)*5.5 < 8.5 of the target. Every
omitted site is >=8.5 away in at least one coordinate. Targets must
lie inside the initial square, as they do throughout this scan.

### `nearest_bound(spacing)`



### `potential(spacing, a)`



### `potential_bound(spacing)`



### `merge_intervals(intervals)`



### `excluded_intervals(rows, threshold, field='lower_bound')`

Every returned point has a Lipschitz-certified bound > threshold.

Endpoints themselves can be equality; intervals are open there except
physical endpoints whose sampled lower bounds strictly exceed threshold.

### `build(step=0.001)`



### `main()`



## [fetch_openmp.py](scripts/fetch_openmp.py)

Fetch a checksum-pinned x86_64 macOS OpenMP runtime into this project only.

### `main()`

下载固定 SHA256 的 macOS x86_64 OpenMP 包，仅提取指定普通文件。

拒绝架构不符与已有目录，不提取任意路径或链接；不写系统依赖目录。

## [fourier_hologram.py](scripts/fourier_hologram.py)

AAAI 39967 Eqs. 3–4: phase-only U-Net and Fourier bottleneck.

This is a local reconstruction, not author code. Width, depth, modes, activation,
grid resolution and sampling are unpublished and must be recorded by the runner.
The two-corner rFFT implementation follows the public neuraloperator FNO guide:
https://neuraloperator.github.io/dev/theory_guide/fno.html

### `farfield_intensity(phase)`



### `npcc_loss(intensity, target)`

Eq. 3, per image then batch mean; use all pixels, not only traps.

### `class FourierBlock(nn.Module)`



### `FourierBlock.__init__(self, channels, modes)`



### `FourierBlock.forward(self, x)`



### `conv_pair(inputs, outputs)`



### `class PhaseUNet(nn.Module)`

Common encoder/decoder; only the bottleneck differs in the ablation.

### `PhaseUNet.__init__(self, width=8, depth=2, modes=4, fourier=True)`



### `PhaseUNet.forward(self, target)`



### `static_targets(count, image, spots, seed)`

Equal unit-intensity traps on a randomly occupied, two-pixel grid.

Local sampling convention: draw without replacement from the central 80%
square grid, so every image has the requested number of distinct traps.

### `optical_metrics(intensity, target)`

Paper e/u/s: unitless efficiency and uniformity, percent SD.

## [hologram_ai.py](scripts/hologram_ai.py)

Fig. 3 reference pipeline: slmsuite WGS, full-grid phases, central crop, CNN.

The paper's CNN widths, optimizer and dataset budget are unpublished. Those settings
remain local choices. Fourier transforms use centered, orthonormal conventions.

### `splat_bilinear(grid, rows, cols, values)`

把 values 以双线性权重累加到连续坐标 (rows, cols) 处；原地修改。

### `sample_bilinear(grid, rows, cols)`

在连续坐标 (rows, cols) 处双线性采样，返回与输入同形的数组。

### `make_targets(n_spots, rng, image, off_probability=0.15, min_spacing=4.0)`

随机光镸阵列：位置均匀分布于 80% 中心区且两两间距不小于
min_spacing（模拟像素，与光镸阵列晶格间距同阶），相位均匀 [0,2π)，
权重 [0.3,1] 且以 off_probability 置 0（关闭的光镸，对应重排中未匹配
陷阱）。返回 (ys, xs, weights, phases)。

### `encode_input(weights, phases, ys, xs, image)`

论文输入编码：A_input 为权重双线性插值图，φ_input 为相位按最近格
映射（权重为 0 处相位无定义，置 0）。返回 (2, image, image) float32。

### `fft_field(hologram)`

Centered unitary Fourier propagation, matching slmsuite for even sizes.

### `ifft_field(field)`



### `wgs_field(weights, ys, xs, slm, iterations=100, seed=0, expand=8)`

Run public WGS-Leonardo on the *full* expanded nearfield, then crop.

Fig. 3a specifies an expanded hologram, not a small SLM zero-padded during
optimization. Extract input phases from its full-grid farfield; the FFT of
its central SLM-sized crop is the supervised target. Positions are rounded
to the expanded frequency grid (maximum 0.5/expand SLM-image pixel error).
Weights denote target intensity; slmsuite takes its square root as amplitude.
The exponent 0.8 and uniform illumination are explicit local defaults.

### `class ResidualBlock(nn.Module)`

两个 3×3 卷积 + BatchNorm + ReLU，带跳跃连接（论文 Fig.3 残差块）。

### `ResidualBlock.__init__(self, channels)`



### `ResidualBlock.forward(self, x)`



### `class HologramCNN(nn.Module)`

论文结构：3 个输入卷积 + 3 个残差块 + 1 个输出卷积。

输入 2 通道（A_input, φ_input），输出 2 通道（A_pred, φ_pred），
均为位置域 image×image 图。宽度 16/32 为本地默认（论文未公布），
按 CPU 预算选取。

### `HologramCNN.__init__(self, image, width=(16, 32))`



### `HologramCNN.forward(self, x)`



### `hologram_loss(pred, target)`

振幅 L1 + 相位 L2（按论文损失约定）。

### `train(model, inputs, targets, epochs=40, batch=16, lr=0.001, seed=0)`

Adam 训练，返回每轮末损失列表。

### `phase_error(pred, target)`

包裹相位差（-π, π]，弧度）。

### `sample_farfield(hologram, ys, xs)`

Evaluate the same centered DFT at real-valued tweezer coordinates.

### `evaluate_prediction(a_pred, phi_pred, weights, phases, ys, xs, project_phase_only=True)`

Physical phase-only SLM metrics, or explicitly unprojected diagnostics.

The global centroid distance is relative to the image centre, not a local
tweezer position error. Off-grid fields use the continuous DFT. Phase std is a reduced-grid
comparison; the image centroid is not calibrated in nm.

## [hologram_phase.py](scripts/hologram_phase.py)

Archived Fig.3 phase diagnostics; standard library only.

### `quantile(xs, p)`



### `analyze(data, repeats=10000)`



### `main()`



## [lin_complex.py](scripts/lin_complex.py)

Fig. 3 paired loss comparison: L1 amplitude + L2 phase vs third-party complex loss.

Paper: PRL 135, 060602 (2025) / arXiv:2412.14647v1, Fig. 3 AI hologram
generation.  The local reconstruction is fixed exactly as in
HOLOGRAM_AI_COMPARISON.md (network, initialization order, data order, seed,
30 epochs, batch 16, fixed first-102 / last-26 split).  This script reruns that
fixed condition twice on the archived dataset, changing only the training loss:

  * paper-described : amplitude L1 + phase L2 (hologram_ai.hologram_loss)
  * third-party     : loss = mean( w |A_pred exp(i phi_pred) - A_t exp(i phi_t)|^2 )
                      with w = 200 where A_t > 0.1, else 1.

The complex loss is an independent implementation of the formula reported in
ahouharuka/ai-hologram-rearrangement (AI/AI_10.py L34-55, commit
b8344d0678df520e3eb45677b5177522d35ed7a0).  Only the loss form is reused; that
repo's U-Net, 90/10 split, batch 32 and 50 epochs are deliberately NOT used so
the two losses stay paired under the identical local configuration.

Output (`--outdir`) is `metrics.json` and `comparison.csv`.  Per-sample phase
error std uses the phase-only-SLM projected evaluation
(hologram_ai.evaluate_prediction), compared column-by-column with the ~0.2 rad
Fig. 3 reference.  No hyper-parameter tuning and no model selection.

Run example (research/quantum-paper-lab):
  python directions/rearrangement/scripts/lin_complex.py \
      --data directions/rearrangement/results/hologram-ai-corrected-20261102/metrics.dataset.npz \
      --outdir replay/lin-single

### `compute_split(n)`

Fixed first-80% / last-20% split; 128 samples -> 102/26 (archived run).

### `compute_loss_weights(target_amp, threshold=THRESHOLD, value=WEIGHT_HIGH)`

w = value where A_t > threshold and 1 otherwise (strict >, per L34-55).

### `complex_loss(pred, target, threshold=THRESHOLD, value=WEIGHT_HIGH)`

mean( w |A_pred exp(i phi_pred) - A_t exp(i phi_t)|^2 ).

Expanded in real/imag parts (same value as the complex modulus squared but
avoids complex autograd): |z|^2 = (A_p cos phi_p - A_t cos phi_t)^2
                                   + (A_p sin phi_p - A_t sin phi_t)^2.
The exp(i phi) form makes the phase naturally 2*pi-periodic.

### `train_model(model, inputs, targets, loss_fn, epochs=30, batch=16, lr=0.001, seed=DEFAULT_SEED, verbose=True)`

Adam training with the same seed/order semantics as run_hologram_ai.train.

`torch.manual_seed(seed)` followed by a separately seeded generator for
randperm give the two arms the same initialization and batch order.

### `sibling_samples_path(data_path)`



### `load_dataset(data_path)`



### `evaluate_model(model, inputs, samples, split)`

Projected phase-only-SLM per-sample physics metrics (Fig. 3 reference).

### `aggregate(metrics)`



### `threshold_diagnostics(targets, threshold=THRESHOLD, value=WEIGHT_HIGH)`

Coverage of the A_t > 0.1 mask on the raw local teacher amplitudes.

### `quantile(xs, p)`



### `paired_bootstrap(deltas, seed=19100, repeats=10000)`

Resample the fixed held-out rows (with replacement); percentiles only
describe this 26-sample held-out set, not training seeds or the paper.

### `reference_summary(values, reference=REFERENCE_PHASE_STD_RAD)`



### `_clean(value, path, nonfinite)`

Recursively replace non-finite floats with None and record their paths.

Keeps the JSON dump alive when a loss diverges (NaN), so a failed training
attempt is still reported instead of crashing the whole run.

### `_write_csv(path, split, phase_l1l2, phase_complex, reference=REFERENCE_PHASE_STD_RAD)`



### `summarize_seeds(folder)`



### `main(argv=None)`



## [mmh_center.py](scripts/mmh_center.py)

Exact rational target geometry; MMH bottleneck only, standard library.

### `geometry(width, target, layout)`

Return denominator and scaled integer targets (source lattice units).

### `adjacency(atoms, targets, scale, q)`

Enumerate nearby source lattice points, never the dense distance matrix.

### `matching(adj)`



### `bottleneck(atoms, targets, scale)`



### `bottleneck.match(q)`



### `frames(q, scale)`



### `run()`



### `main()`



## [mmh_cost.py](scripts/mmh_cost.py)

Exact sparse integer assignment, with rectangular primal/dual certificates.

### `allowed_edges(atoms, targets, q)`



### `certify(adj, n, chosen, u, v)`



### `solve(adj, n)`



### `run()`



### `main()`



## [mmh_lattice.py](scripts/mmh_lattice.py)

Independent integer-lattice bottleneck and printed Table 1 consistency.

### `frames(q)`



### `matching(atoms, targets, q)`



### `bottleneck(atoms, targets)`



### `feasibility(distance, time, n=20)`



### `feasibility.search(c, s, acc)`



### `run()`



### `main()`



## [mmh_loading.py](scripts/mmh_loading.py)

Exact conservative inversion of full-target supply bounds; Python 3.11.

### `binomial_tail(n, k, a, b=GRID)`

Exact numerator over b**n for p=a/b.

### `neighborhoods(w, h)`



### `conditional_cdf(w, h, ns, a)`

E_q implies acceptance; ratio is exact before outward quantization.

### `frames(q)`



### `distribution(cdf, cost)`



### `convolution(pmf, cap, trials=20)`



### `budgets(d, t)`



### `bounds(w, h, d, t, a, ns=None)`



### `fraction(num, den)`



### `invert(w, h, d, t)`



### `invert.evaluate(a)`



### `invert.excluded(a)`



### `run()`



### `main()`



## [mmh_supply.py](scripts/mmh_supply.py)

Hall supply bounds for the archived centered Bernoulli lattice (stdlib).

### `tail(n, k)`

Exact P(Bin(n,3/4)>=k), as integer numerator / 4**n.

### `frames(q)`



### `subsets(w, h)`

One nested square per inward layer, including the full target.

### `square_distance(x, y, lo, hi)`



### `neighborhoods(w, h)`



### `cdf_bounds(w, h, groups)`

Upper CDF conditional on acceptance; never multiply subset tails.

### `distribution(cdf, cost)`



### `convolve(pmf, cap, n=20)`

Exact integer convolution truncated above a nonnegative total budget.

### `probability(num, den)`



### `archived_bound(x, groups)`



### `run()`



### `main()`



## [mmh_ties.py](scripts/mmh_ties.py)

Minimize the bottleneck among archived unconstrained squared-cost optima.

### `tie_optimum(atoms, targets, cost, lower, upper)`

Integer lattice costs; no atom or reassignment is removed.

### `tie_optimum.evaluate(q)`



### `run()`



### `write_results(result, outdir)`



### `main()`



## [paper_1d.py](scripts/paper_1d.py)

Evaluation helpers for arXiv:2401.04893v1; reuse SciPy assignment and SB3.

The assignment baseline is NOT the paper's unspecified A* implementation.
Directed reachability comes from Algorithm 1. Costs count single-site moves.

### `seeded_inputs(sites, episodes, *, first_seed=19100, loading_probability=0.6)`

生成各算法共用的初态列表 [(seed, occupancy)]。

sites 为位点数（至少 20 且为 10 的倍数），episodes 可为零；每个 seed
独立使用 NumPy Generator，以概率 loading_probability 装载。返回 int8
二值一维数组，不改变全局 RNG，也不筛掉原子不足或方向不可达的初态。

### `destinations(sites)`

返回每个源位点的唯一相邻目标索引：左半向右、右半向左（Algorithm 1）。

### `valid_actions(state)`

输入二值占据向量，返回源有原子且目标为空的动作索引；不修改状态。

### `assignment_plan(occupancy)`

Minimum feasible transport, followed by collision-free adjacent moves.

Each source can reach towards the centre, including the opposite central
site, but no further. Minimum-cost matching on this line can be uncrossed
without raising its cost. The scheduler moves only matched particles into
empty neighbours. No optimizer is reimplemented here.

### `evaluate_episode(occupancy, action_fn, *, max_steps=10000, deterministic=False)`

Count attempted actions and actual moves; never discard failed episodes.

For a frozen deterministic policy, a repeated occupancy implies an exact
cycle. Fast-forward complete cycles to the time limit, preserving counts,
rewards and final state. This does not mask actions or rescue the policy.

### `summarize(records)`

汇总回合记录，同时保留全部回合与成功回合的搬运次数。

标准差使用 ddof=1；不足两个样本时 std=None。零步回合的有效动作比例
为 None，空样本均值为 None；成功比例仍以全部回合为分母。

### `summarize.stats(values)`

返回非空数值序列的均值与样本标准差；单例标准差和空序列返回值均显式为空。

### `sha256(path)`

计算 Path 指向文件的 SHA256，用于关联配置和权重；文件不存在时抛错。

## [plot_atomflow_grid.py](scripts/plot_atomflow_grid.py)

Draw new binary grids and the signed occupancy residual from the cell table.

### `plot(folder)`



## [plot_ppm_markers.py](scripts/plot_ppm_markers.py)

Plot Li Fig.5 marker means and standard deviations against replayed counts.

## [ppm.py](scripts/ppm.py)

PPM（position matching, path planning, move in parallel）参考实现。

按 Optics Express 33, 50034 (2025) §2 实现三个环节：

1. 位置匹配：reduced（α=目标区外已填原子 → β=目标区内未填位置）或 global
   （全部原子 → 全部目标），代价为 Manhattan 距离；对角匹配（行列都不同）
   加惩罚 L≥静态阵列最大边长，压制 AOD 无法并行的斜向移动；rect 模式改用
   0.01 系数偏爱同行匹配。用 SciPy linear_sum_assignment 求最小权和匹配。
2. 路径规划：同行/同列直达，否则单个转角（先竖后横或先横后竖），要求走廊
   在静态障碍（未激活的已填/多余原子）中无障碍；不允许更多转弯的绕行，
   受阻时交给环节 3 的轨迹修正逐轮打开。
3. 并行移动：按剩余 Manhattan 距离取最远的待定原子优先规划（障碍为其余
   原子的当前位置与未激活静态原子），路径先单转角、绕障用 BFS；其下
   一段与同线相容、目的地不在其剩余路径上的其他待定原子同批执行（同向
   保序、反向区间不相交、扫掠不得穿过静止或未被接受原子的位置）。暂时
   无路者跳过、板面变化后重试；全部待定都无路时判死锁。被静态封死的
   配对在规划期按轨迹修正级联激活最近的阻挡原子（Cases 1–6 未公开
   细节的本地实现）。

调度细则是论文未公开部分的本地明确约定；不模拟连续波形、损耗或清除。
坐标为 (row, col) 整数格点，每个格点至多一个原子。

### `class InsufficientAtoms(ValueError)`

可分配给目标的原子数量不足；与目标区内分布无关。

### `class UnreachableTarget(ValueError)`

轨迹修正后仍找不到单转角无静态障碍路径；视为规划失败。

### `build_cost(sources, targets, side, mode='penalty')`

返回 |α|×|β| 代价矩阵；mode='penalty' 加对角惩罚，'rect' 偏爱同行。

penalty：C = |Δr| + |Δc|，Δr、Δc 均非零时再加 L（L=side，不小于静态
阵列最大行列数，取源阵列边长）。rect：C = |Δr| + 0.01|Δc|，沿行方向
（列差）代价极小化，优先同行匹配；这是 §3.3 矩形光镊阵列的公式，系数
0.01 按论文原文。

### `match_positions(sources, targets, side, mode='penalty')`

返回 (源索引, 目标索引) 对列表；原子不足抛 InsufficientAtoms。

sources 与 targets 数量可不同；源多于目标时每个目标分到不同源。

### `_corridor_free(start, waypoints, obstacles)`

途经点各段走廊是否都不含 obstacles；起点本身除外。

### `plan_path(start, target, obstacles)`

返回途经点列表（不含起点、含终点）：直达或单转角，走廊无静态障碍。

同行/同列直达；否则依次尝试先竖后横、先横后竖两个单转角路径，要求
整条走廊避开 obstacles（未激活的已填/多余原子）。两个转角都受阻时
返回 None，由轨迹修正（激活阻挡原子或交换目标）解决；不做多转弯
绕行，因为竖直-水平两阶段调度只支持单转角路径。起点==终点返回 []。

### `_bfs_path(start, target, obstacles, shape)`

绕障最短路（4 邻接 BFS，多转弯）；起点可通过、终点视为可达。

只避开不会再动的原子（已完成/未激活静态）；等待中的原子可能移动，
交给调度逐轮重试。找不到返回 None。多转弯路径由外层多轮相位循环
逐段执行。

### `_nearest_free(start, obstacles)`

从 start 扩散找最近的不含障碍的格点（不含 start 自身）；O(格点数)。

### `_range_hits(sorted_cells, lo, hi)`

sorted_cells 中落在闭区间 [lo, hi] 的元素是否存在；O(log n)。

### `feasible_batch(movers, stationary)`

从同线候选中选出可并行执行的子集；返回 [(atom, s, t), ...]。

movers 为 (atom, s, t)，s/t 为沿该线的一维坐标；stationary 为该线上
非本组原子坐标的有序列表。规则：闭区间不得含静止格点，也不得含本组
未被接受成员的当前位置（它们本步不动）；同向对目的地严格保序；反向
对闭区间不相交。按位移从大到小贪心接受。

### `schedule_parallel(starts, targets, paths, occupied, shape)`

按优先级串行规划、同线可并行的调度；返回 (状态, 步列表, 0)。

每轮取剩余 Manhattan 距离最大的待定原子 a，按其当前位置重新算路
（先单转角、后 BFS 绕障；障碍为所有其他原子的当前位置与永久静止格
点），执行其下一段；同线且与其相容、目的地不在 a 剩余路径上的其他
待定原子可加入同一批（feasible_batch 规则，全部其余原子视为静止）。
由于任意时刻只有相容原子移动，碰撞不可能发生；目标被已完成原子
动态封死时返回 'deadlock'（罕见，如实记录）。

### `_activate_blocker(source, target, obstacles, target_set)`

为路径被静态封死的对 (source, target) 找一个可激活的阻挡原子。

在 obstacles（不再移动的原子）中按 Manhattan 距离从近到远尝试激活者
c：c 改去 target 的单转角走廊在 obstacles−{c} 中无障碍即接受。返回
(c, c_is_target_cell)；source 的去留在调用方处理（c 的原格是目标则
source 改去该格，否则 source 原地转为静止）。级联打开的配对由外层
迭代继续处理。这是论文 Cases 1–6 未公开细节的本地“轨迹修正”实现。

### `plan_ppm(source_sites, target_sites, side, matching='reduced', cost_mode='penalty')`

执行完整 PPM 流程；返回 (状态, 匹配对, 步列表, 交换次数, 统计)。

reduced 匹配保持目标区内已填原子不动，只用区外原子填补未填目标；
未匹配的区外原子（多余原子）保留原位。若某对被已填/多余原子封死
（两个单转角走廊都有静态障碍），按轨迹修正激活最近的阻挡原子：它改
去该目标，原配对原子改去它的原格；逐轮迭代直到全部有路或无可激活者
（抛 UnreachableTarget）。side 为对角惩罚 L（不小于静态阵列最大行列
数），方形阵列即边长。任何时刻每格点至多一个原子由 feasible_batch
与守恒检查保证。

## [ppm_budget.py](scripts/ppm_budget.py)

Li Fig.5 local scheduler budget; replay requires only the standard library.

### `packed(x)`



### `digest(x)`



### `key(r)`



### `generated_case(dataset, size, trial)`



### `validate(records, trials=1000, datasets=DATASETS, sizes=SIZES)`



### `evaluate(task)`



### `load_reused(root=ROOT, generator=generated_case)`



### `mean_sd(values)`



### `summarize(records)`



### `write_outputs(output, records, provenance)`



### `main(argv=None)`



## [ppm_columns.py](scripts/ppm_columns.py)

Local column deficit filling; standard library only, not author PPM.

### `class ColumnsScheduler(RectScheduler)`



### `ColumnsScheduler.__init__(self, *args)`



### `ColumnsScheduler.run_batch(self, kind, line, moves)`



### `ColumnsScheduler.row_counts(self)`



### `ColumnsScheduler.column_plan(self, col, counts)`

DP includes stationary atoms, so order also constrains blockers.

State: last destination -> (negative filled deficits, distance, endpoints).
For a fixed endpoint the lexicographically best prefix dominates every
other prefix: future options depend only on that endpoint.

### `ColumnsScheduler.build(self)`



### `evaluate(case, scheduler)`



### `digest(value)`



### `evaluate_pair(case)`



### `summarize(records)`



### `replay_full(old)`



### `full_budget(workers)`



### `write_outputs(outdir, records, archive, full=False)`



### `main(argv=None)`



## [ppm_markers.py](scripts/ppm_markers.py)

Compare Li et al. Fig. 5 means and error bars at the actual marker positions.

### `samples(old=OLD, fresh=SOURCE / 'new.jsonl.gz')`



### `compare(rows, reference)`



### `run(output)`



## [ppm_rectangular.py](scripts/ppm_rectangular.py)

矩形源 PPM 高密度调度仿真（可回放、可复跑）。

按 Optics Express 33, 50034 (2025)（DOI 10.1364/OE.578094）Fig.5 矩形源条件
做一个**本地约定**的搬运仿真：

- 几何：L 行 × M=ceil(2.5L) 列；目标为居中 L×L 块（列 [c0, c0+L-1]）。
- 装载：50% 独立 Bernoulli；目标约占源格数的 40%。
- 位置匹配含义：还原到"同排优先"，代价形式取论文 §3.3 的
  C' = |Δr| + 0.01|Δc|；本实现用逐行保序压实 + 少量按列转运的自洽构造，
  不是论文未公开的全局匹配求解器，也不声称与作者调度一致。
- 调度阶段（本地扩展，未公开部分）：
  0. 走廊清空：把第 0 列（左走廊）沿途做清理，作为竖直转运通道；
  1. 行缺额重平衡：满行把*最左端*原子捐到缺额行（列 0 走廊竖直移动，
     缺额行左缘逐格停靠，列中其他原子保持次序联动）；
  2. 逐行保序压实：每一行一次批，把该行原子保序填进目标块，剩余留在外侧。
- 每批限一行或一列；行/列内保序、不穿透；同时执行性用回放逐批验证。

指标定义（口径与 PPM_COMPARISON.md 一致，不与"总路程"混淆）：
- steps            = 线移动批次数（每批限一行或一列）；
- parallel_displacement = 各批最大位移之和（并行口径）；
- total_displacement    = 各原子移动路程之和（格点）；
- longest_path          = 单原子最大总路程。

输出：--output 指定 metrics.json 路径，并在同目录生成 comparison.csv。
结果确定性可复跑，不含机器路径或时间戳。

### `mix64(x)`



### `derive_seed(parts)`

把 (数据集号, L, trial, ...) 稳定派生为一个 64 位整型种子（可复跑）。

### `source_shape(L)`

矩形源：(行数=L, 列数=ceil(2.5L))，返回 (M, c0)。

### `target_block(L, M, c0)`



### `make_board(L, seed)`

50% 独立装载的矩形源；返回 (source_sites, target_sites)。

### `budget_cases(n_seeds)`

按论文预算 L=30、32 各 n_seeds 个独立种子（种子方案 [20261215,0,L,trial]）。

### `load_archived_cases(path)`

读取 cases.jsonl.gz（run_ppm.py 格式），取 paper-rect 的初态/目标。

### `check_archive(cases)`



### `class LocalInfeasible(Exception)`

本地构造无法继续（守护性失败，正常样本不应触发）。

### `class RectScheduler()`

矩形源搬运调度：Clear-corridor → transfer → row-compact。

### `RectScheduler.__init__(self, L, source_sites, target_sites)`



### `RectScheduler._first_empty_ge(self, r, lo)`



### `RectScheduler._atom_disp(self, s, t)`



### `RectScheduler.verify_batch(self, kind, line, raw_moves)`



### `RectScheduler.run_batch(self, kind, line, raw_moves)`



### `RectScheduler._clear_col0(self, r)`

若 (r,0) 有原子，靠最左连续块右移一格把它清成空位。

### `RectScheduler.transfer_left(self, s, d)`

把满行 s 的最左端原子经第 0 列转运到缺额行 d 的左缘。

### `RectScheduler._nearest_supplier(self, d, supply)`



### `RectScheduler.compact_row(self, r)`



### `RectScheduler.build(self)`



### `RectScheduler.metrics(self)`



### `evaluate_case(case)`



### `mean_std(values)`



### `summarize(records)`



### `fit_scaling(records, dataset, field)`



### `linreg(xs, ys)`



### `load_old_summary(path)`



### `write_outputs(records, out_path, old_metrics, archive_name, n_budget)`



### `main(argv=None)`



## [ppm_shortage.py](scripts/ppm_shortage.py)

Conditional shortage moments for Li Fig.5a; Python 3.11 standard library.

### `binomial(n)`



### `convolution(a, b)`



### `summarize(raw)`



### `exact(L)`

Exchangeability + <=4 distinguished rows; no tail truncation.

### `exact.moment(kind, order)`



### `simulate(L, attempts, seed)`



### `sd_se(stats, n)`



### `iid_bound(L, stats, paper_mean, paper_sd, margin)`

Var(sum_i^D Y_i)=ED Var(Y)+Var(D) E(Y)^2, Y independent of D.

### `run(output)`



## [ppm_square.py](scripts/ppm_square.py)

归档方形源的确定性保序调度；本地补充分析，非作者 PPM。

### `load_cases()`



### `class SquareScheduler(RectScheduler)`

列均衡→行分配→目标列压实；复用逐批碰撞回放。

### `SquareScheduler.__init__(self, case)`



### `SquareScheduler.line(self, kind, i)`



### `SquareScheduler.place(self, kind, i, destinations)`



### `SquareScheduler.build(self)`



### `calculate()`



### `main(argv=None)`



## [ppo_astar.py](scripts/ppo_astar.py)

Local lazy A* shortest paths, not the author's implementation; stdlib only.

### `successors(state)`



### `replay(initial, actions)`



### `astar(initial, max_expansions=100000)`



### `stats(values)`



### `run(sizes, episodes, budget)`



### `main()`



## [ppo_environment.py](scripts/ppo_environment.py)

Gymnasium adapter for the 1D task in arXiv:2401.04893v1, Algorithm 1.

Only the task and CNN feature adapter are implemented here; PPO comes from SB3.
The paper does not specify reward precedence: this adapter adds all reward terms.

### `class Rearrangement1D(gym.Env)`

一维占据重排 Gymnasium 环境，共用于 PPO、随机策略和相邻调度评估。

观测 shape=(2, sites)，动作为源位点索引；中央 40% 是目标区。奖励采用
占据、完成、无效动作、步成本相加的本地解释，原文优先级尚未明确。

### `Rearrangement1D.__init__(self, sites=50, max_steps=10000)`

设置位点数与每回合最大尝试动作数；sites 至少 20 且为 10 的倍数。

### `Rearrangement1D.observation(self)`

返回 float32 的完整占据和目标区占据两通道；目标区外第二通道为零。

### `Rearrangement1D.info(self)`

返回目标占据数、目标大小、原子数及是否填满；不改变环境。

### `Rearrangement1D.reset(self, *, seed=None, options=None)`

按 seed 以 0.6 概率生成初态，或复制 options[occupancy] 二值向量。

返回 (observation, info)，计步清零；初态已满由 info.success 标记。

### `Rearrangement1D.step(self, action)`

执行一次向中心的相邻尝试，返回 Gymnasium 五元组。

空源或被占目标不移动但仍计步；填满优先于超时终止。奖励无物理单位，
原子总数守恒；已结束后需 reset，非法动作索引会报错。

### `class PaperCNN(BaseFeaturesExtractor)`

Paper's 2→4→8→12 channels, kernels 7/5/3, BN/ReLU; separate actor/critic.

### `PaperCNN.__init__(self, observation_space)`

按正文卷积尺寸建立 SB3 特征提取器，输出维数为 12*(sites-12)。

### `PaperCNN.forward(self, observations)`

将 (batch, 2, sites) 张量编码为展平特征，训练/推理模式由 SB3 控制。

## [ppo_exact.py](scripts/ppo_exact.py)

Exact shortest-move statistics for arXiv:2401.04893v1 Table 3 (1D rearrangement).

Model (shared with configs/ppo-paper-v1.json, scripts/paper_1d.py):
  * N sites; each site independently occupied with probability p=0.6.
  * Left half atoms move right (+1), right half atoms move left (-1). The two
    central sites can exchange (one step across the centre), but no atom passes
    beyond the opposite central site.
  * Goal: fill the central 40%, positions [3N/10, 7N/10).

This module computes EXACTLY (combinatorial counting, no sampling)
  * the reachable rate,
  * the mean and population std of the shortest legal move count, reported
    both success-conditionally and over all episodes with failures counted as 0.

Every half has distinct distances from its centre (each site is one distance
level), so the k-th nearest atom always has distance >= k-1.  Consequences used
below (and cross-checked against exhaustive BFS in --verify for N=10 and N=20):

  * balanced feasible  <=>  c >= m atoms in the half,
  * lender feasible    <=>  c >= m+1 atoms,
  * exactly-(m-1)-atom short side is feasible iff the centre site is empty.

Half quantities (m = N/5 targets per half, C = m(m-1)/2 = target-distance sum):
  B   = sum of the m nearest distances - C            (balanced cost)
  V   = 0 if the centre site is occupied else the m-th nearest distance
        (B - short-cost; the wasted atom when the half skips its centre target)
  U   = (m+1)-th nearest distance + 1, or infinity if c < m+1
        (extra cost when this half supplies the crossing target)

For two halves with cL,cR >= m the true minimum equals
  B_L + B_R - max(0, V_L - U_R, V_R - U_L)
(the best of the three target splits: balanced, left-short+right-lender, or
right-short+left-lender).  When exactly one half has c = m-1 (centre empty) and
the other has c >= m+1 the minimum is S_short + Lend.  All other configurations
are unreachable.  Only the per-half joint distribution of (V, U) is needed for
the correction term; it has a closed form in terms of binomial coefficients.

The combinatorial identities for the order statistics of non-centre distances
b_1 < ... < b_k of the N = H-1 non-centre sites are
  P(b_k = v)            = C(v-1, k-1) p^k q^(v-k)
  P(b_k=x, b_{k+1}=y)   = C(x-1, k-1) p^(k+1) q^(y-k-1)
  E[sum b_1..b_k | b_k=v]            = v(k+1)/2
  E[(sum b_1..b_k)^2 | b_k=v]        = v^2 + 2v E[w] + Var(w) + E[w]^2,
with w a uniformly random (k-1)-subset of {1..v-1},
E[w]=(k-1)v/2, Var(w)=(k-1)v(v-k)/12.

CLI:  python3 scripts/ppo_exact.py --output <dir>/metrics.json [--verify]
Writes metrics.json and a sibling comparison.csv.  Stdlib only; rerunnable;
no machine paths or timestamps.

### `plan_cost(initial)`

Minimize over the three ways of filling the central pair, or return None.

### `archive()`



### `half_distrib(n, p)`

Closed-form per-half joint distribution of (V, U) for balanced halves.

Returns (mass, bsum): dicts keyed by (V, U) with U=None meaning infinity.
mass[k] = P(state k), bsum[k] = P(state k) * E[B | state k].
Only balanced-feasible halves (c >= m) appear.

### `half_distrib.add(key, mm, bs)`



### `partA_correction(mass, bsum)`

Expectations of M, M^2 and B*M over both-halves-balanced episodes.

M = max(0, V_L - U_R, V_R - U_L) with U=infinity for states that cannot
lend.  Returns (EM, EM2, EBM) where EBM = E[B_L * M * 1[both balanced]].

### `balanced_moments(n, p)`

Single-half balanced moments.

Returns (Pb, EB, EB2) with Pb = P(c>=m), EB = E[B*1[balanced]],
EB2 = E[B^2*1[balanced]].

### `balanced_moments.pbin(k)`



### `short_moments(n, p)`

Exactly-(m-1)-atom short side (centre empty, always feasible).

Returns (Pc, ES, ES2): probability and E[S], E[S^2] for the short side with
S = sum b_1..b_{m-1} - C.

### `lender_moments(n, p)`

Lender side (c >= m+1): Lend = sum first m+1 distances - C + 1.

Returns (Pl, EL, EL2).

### `lender_moments.pbin(k)`



### `exact_stats(n, p=LOADING_PROBABILITY)`

Exact reachable rate and move mean/std for one Table-3 size.

Returns a dict with 'reachable_rate', 'succ' and 'all' mean/std (population
std, ddof=0) where 'all' counts unreachable episodes as 0 moves.

### `brute_bfs(n)`

Reverse multi-source BFS over all 2^N states; shortest move counts.

Only for small N (exhaustive cross-check).  Returns dict state_bits -> cost.
Correctly handles the two central targets (a left atom can move into H, a
right atom into H-1): a predecessor of state with occupied site i is either
i-1 (when i-1 is in the left half and empty) or i+1 (when i+1 is in the
right half and empty).

### `verify()`

Exhaustive BFS cross-check for N=10 and N=20. Returns list of reports.

### `build_series()`

Compute exact statistics for all eight Table-3 sizes.

### `main(argv)`



## [ppo_loading.py](scripts/ppo_loading.py)

Finite-population shortest legal moves; stdlib only, no sampling.

### `choose(n, k)`



### `order(h, c, k)`

(last position, probability, mean sum, variance sum), positions 1..h.

### `half(n, c)`



### `half.moments(name, z, k, shift)`



### `correction(a, b)`

E[M], E[M²], E[(B_left+B_right)M] for V_a > U_b.

### `pair(a, b)`



### `finish(r, e, q)`



### `statistics(n, fixed=True)`



### `build()`



### `main()`



## [ppo_long.py](scripts/ppo_long.py)

Summarize the 139,264-step PPO 2x2 continuation against paper Table 3.

Reads archived metrics.json from run_ppo_method_comparison.py (no retraining).
Uses only the Python standard library.

### `summarize_run(metrics_path)`



### `main()`



## [ppo_method.py](scripts/ppo_method.py)

Small SB3 extensions for explicit statements in arXiv:2401.04893v1.

These isolate two interpretations, not a claim of the unavailable author code.
Argmax collection is literal Section 3 behavior; it is not standard on-policy
categorical PPO sampling. PPO losses, optimizer and collection remain SB3 code.

### `class OneStepCriticBuffer(RolloutBuffer)`

Keep actor GAE (Eq. 5); use a detached, rollout-time TD target (Eq. 7).

True termination has zero bootstrap. SB3 already adds timeout bootstrap
to rewards, so a reset boundary must not bootstrap a second time. The paper
does not specify detachment, per-epoch recomputation or terminal handling.

### `OneStepCriticBuffer.compute_returns_and_advantage(self, last_values, dones)`

先复用 SB3 计算 actor GAE，再将 critic returns 替为 rollout 时固定的一步 TD。

真终态不 bootstrap；TimeLimit 的补值已在 SB3 reward 内，reset 边界不再补一次。

### `class CollectionPolicy(ActorCriticPolicy)`

只控制采集 forward 的 argmax 开关；predict 的随机/确定性评估接口保持 SB3 行为。

### `CollectionPolicy.__init__(self, *args, argmax_collection=False, **kwargs)`

保存 argmax_collection，再将其余参数原样交给 SB3 ActorCriticPolicy。

### `CollectionPolicy.forward(self, obs, deterministic=False)`

返回采集动作、value、log_prob；开关为真时按原文字面选概率最大的动作。

### `load_branch(checkpoint, env, *, argmax_collection=False, one_step_critic=False)`

从 checkpoint 恢复 SB3 权重与 Adam，注入采集和 critic 两个可选差异。

env 为新训练环境，固定 CPU；加载会重置随机数与轨迹，不能称为逐位无缝续训。

### `state_digest(value)`

Stable digest of weights AND Adam tensors, independent of zip timestamps.

### `state_digest.visit(item)`

递归按稳定顺序写入张量 dtype/shape/字节、字典键与标量，忽略压缩包时间戳。

### `mode_diagnostic(model)`

Compare a real rollout batch before any optimizer step; restore BN state.

## [ppo_policy.py](scripts/ppo_policy.py)

Replay four frozen 50-site PPO actors with and without categorical sampling.

### `actor(file, *, checkpoint=None, archive=None)`

Export only inference tensors from a verified local SB3 archive, or load them.

### `draw(prob, legal, u, v, horizon)`

Sample attempts until a move and its index. A wait past the horizon times out.

### `sample(states, net=None, *, limit=LIMIT, seed=SEED)`

Keep the original time limit including invalid attempts; do not reject initial states.

### `replay(net, inputs, records)`

Check every deterministic episode against the original SB3 outcomes.

### `replay.policy(obs)`



### `stats(x)`



### `summarize(arrays, reference, optimum, paper)`

Compare motion counts on all episodes and only on joint successes.

### `summarize.difference(data)`



### `run(output, weights=DATA, export=None)`

Re-evaluate the full held-out set and write one row per policy and initial seed.

## [ppo_sampling.py](scripts/ppo_sampling.py)

Table 3: deterministic Chernoff bounds; Python 3.11 standard library only.

### `half_mgf(n, t, p=0.6)`

Positive order-statistic DP, returning B mass, V/U marginals, short/lender.

dp[k] sums exp(t*sum first min(k,m) distances) over prefixes with k
atoms; k=m is retained until the next atom arrives. After that arrival
the suffix integrates to one, so no occupied-site tail is enumerated.
B=sum first m distances-C; short=sum all m-1 distances-C;
lender=sum first m+1 distances-C+1.

### `reachable_mgf(n, t, p=0.6)`

Unnormalised E[exp(t*D) 1[reachable]].

In balanced halves, correction=max(0,Vl-Ur,Vr-Ul).
U>V within each half, hence the two strictly positive events are disjoint.
Independent V and U marginals suffice; their positive correction terms
replace the corresponding uncorrected terms in Bmass**2.

### `mgf(n, t, conditional=False, p=0.6)`



### `chernoff(n, threshold, conditional=False, episodes=1000)`

Any evaluated t>=0 is valid; golden search affects tightness only.

### `chernoff.objective(t)`



### `build()`



### `main()`



## [ppo_training.py](scripts/ppo_training.py)

PPO 训练记录与诊断，共用于续训和论文方法对照。

复用 SB3 的 callback、策略分布与权重接口。奖励反例只解释本地相加约定；
不把这个约定标作作者实现。所有诊断量均保留失败样本。

### `class TrainingRecord(BaseCallback)`

SB3 callback：记录 Monitor 回合与每 4096 次采集调用的进度，不更新策略。

### `TrainingRecord.__init__(self, output)`

指定已存在的输出目录并初始化本次续训回合列表；旧训练历史不混入。

### `TrainingRecord._on_step(self)`

读取 infos 中已完成的回合并定期写进度；返回 True 让 SB3 继续训练。

### `diagnose(model, inputs)`

对 (seed, occupancy) 初态列表测量 argmax 合法性与合法动作总概率。

固定 BatchNorm 推理模式且不求梯度；返回动作分布和逐例记录，不掩码或重选动作。

### `reward_check()`

构造 19/20 已满的固定初态，比较立即完成与等待一步再完成的折扣回报。

只核对本地相加奖励在 gamma=0.98 下的激励，不能据此断定所有学习失败的原因。

## [qrm.py](scripts/qrm.py)

QRM functional reconstruction, arXiv:2411.12401v1 §III–IV.

The unpublished s_en schedule is replaced by an explicit local policy: scan
target slots from the quadrant corner outward, shift a vacant slot's prefix
ONCE per pass, horizontal then vertical. This is not the author's HLS kernel.
Coordinates are (row, column); all atoms, including surplus atoms, are retained.

### `transform(array, quadrant)`

Normalize a quadrant's center-facing corner to bottom right (Fig.4).

Each reflection is its own inverse. §III-B instead says bottom left;
choose Fig.4 explicitly, rather than interpreting it as author code.

### `global_site(site, quadrant, width)`



### `shift_prefix(row, slot, enabled=True)`

Move all occupied sites strictly left of a vacancy one lattice step.

Returns new row and (atom id, source index, destination index) records.
Adjacent moving atoms translate together; no particle is deleted.

### `replay(initial, batches)`

Execute physical unit-step batches independently of quadrant buffers.

Fails on stale atom identities, collisions, repeated sources/destinations,
non-unit or inconsistent motion. All positions update simultaneously.

### `plan(occupancy, target_side, iterations=4)`



## [qrm_cycles.py](scripts/qrm_cycles.py)

Fixed clock-count hypotheses for QRM; not an HLS implementation.

### `decode(y)`



### `graph_interval(y)`



### `integer_cycles(interval)`



### `intersect(intervals)`



### `conflicts(constraints)`

All minimum-cardinality infeasible subsets, deterministic order.

### `schedule(width, latency)`



### `constraint(label, interval, kernel)`



### `evaluate()`



### `write(output)`



## [qrm_inverse.py](scripts/qrm_inverse.py)

Inverse two-move search for QRM Fig.4 under Fig.6 slot/enable semantics.

### `load_schedule()`



### `pack(q)`



### `bit(x, r, c)`



### `encode(x)`



### `stage(x, axis, slot, mask)`



### `stages(order, slots)`



### `sweep_map(start, order, slots)`



### `replay_step(x, axis, slot, mask)`



### `replay(start, order, slots, masks)`



### `solve_quadrant(flip, move1, move2, order1, order2, slots)`



### `solve_quadrant.finish(i, st)`



### `compute()`



### `write_outputs(output, data)`



### `main()`



## [qrm_parallel.py](scripts/qrm_parallel.py)

QRM 4x4 single-quadrant parallel-stage enumeration (arXiv:2411.12401v1).

Extension of scripts/qrm_reachable.py: the fixed four-round sweep (H then V,
slots from the target outward) is re-expressed in *parallel stages*, where one
stage is one (axis, slot) command applied to all four lines at once.  That is
the row/column concurrency the paper's AOD batches use in scripts/qrm.py, and
moving a whole line either does nothing or strictly increases the occupancy
bitmask, so the state DAG is exact and the shortest-stage values below are
exact (backward DP over integer-ordered states).  The serial line-action model
(24 actions, one line-slot move at a time) is kept as the no-parallelism
extreme and reproduces the existing arbitrarily-serial upper bound.

Local conventions (the paper does not define these):
  * 4x4 quadrant, target = bottom-right 2x2 (Fig.4 normalisation).
  * Parallel stage = (axis, slot) with slot >= n-t = 2; the fixed rule never
    applies slot-1 moves, so slot-1 stages are excluded from the primary
    parallel model (a slot-1 sensitivity is reported separately).
  * One round = H3,H2 then V3,V2 (4 stages); four rounds = 16 stages.
  * "alternating" = the pass order inside each round alternates H-led /
    V-led rounds. This is a local baseline, not the author's schedule.
  * No training, no sampling, no latency or resource extrapolation.
Deterministic, Python 3 standard library only.

### `build_actions(n)`

All serial line-slot prefix actions for an n x n quadrant.

Returns tuples (axis, slot, line, prefix_mask, hole_bit, step).
axis 0 = horizontal (move right, step 1), axis 1 = vertical (step n).

### `stage_map(n)`

Group line actions by (axis, slot).

### `stage_types(n, t)`

Stages of the fixed rule for an n x n quadrant with target side t.

### `line_move(s, act)`



### `stage_move(s, stage, table)`



### `target_of(n, t)`



### `shortest_dist(n, t, successors)`

Backward DP over the integer-ordered DAG.

Every non-trivial move increases the bitmask, so all successors y > s and
are already resolved when scanning s downward.  Returns a list of minimum
stage/action counts, or None when the target is unreachable.

### `apply_rounds(s, rounds, order, table)`



### `fixed_point(s, order, table)`



### `alternating_order(round_index)`

H-led / V-led pass order alternating by round (local baseline).

### `histogram(dist)`



### `compute()`



### `main()`



## [qrm_pipeline.py](scripts/qrm_pipeline.py)

Exact finite diagnosis of the visible two-stage Fig.6 projection.

### `observations()`



### `simulate(row, initial, enables, mode, command)`

Boundary k completes row-index + stage == k; snapshot t follows k<t-1.

### `solve(mode, command, choices=(0, 1))`



### `forward_frame()`

Advance the first snapshot without guessing any invisible original row.

### `run()`



### `main()`



## [qrm_reachable.py](scripts/qrm_reachable.py)



### `model(n=4, t=2)`



### `move(s, a)`



### `sweep(s, actions, n=4, t=2)`



### `reachable(n=4, t=2)`



### `compute()`



### `main()`



## [qrm_schedule.py](scripts/qrm_schedule.py)

Fixed Fig.4 transcription and conservative schedule diagnostics (stdlib).

### `parse(text, n=4)`



### `encode(q, n=4)`



### `split(board)`



### `reflect(q, index)`



### `restore(parts)`



### `distance(a, b)`



### `target(q)`



### `sweep(q, order='HV')`



### `line_stage(q, axis, shifts)`

Translate every atom in each complete line, retaining all atoms.

### `successors(q, axis)`



### `explain(a, b)`



### `compute()`



### `write_outputs(output, data)`



### `main()`



## [qrm_supply.py](scripts/qrm_supply.py)

Monotone assignment upper bound; no path or scheduling claim. Standard library.

### `validate(rows, target)`



### `max_fill(rows, target)`

Maximum distinct atoms assigned to bottom-right target, i<=r and j<=c.

Sweep target rows and columns increasingly. Among available columns <=c,
take the largest. Counts retain all as-yet-unused atoms from earlier rows.

### `bipartite_fill(rows, target)`

Independent augmenting-path maximum matching (no greedy reuse).

### `bipartite_fill.augment(s, seen)`



### `rows_from_mask(s, n=4)`



### `exhaustive()`



### `wilson(k, n)`



### `quadrants(board)`



### `sample()`



### `sample.rate(k)`



### `paired()`

Return to the fixed schedule's actual inputs, including deficient boards.

### `compute()`



### `main()`



## [read_ppm_markers.py](scripts/read_ppm_markers.py)

Read Li et al. Optics Express 33 p.50040, Fig.5 paths (pdftocairo 26.06.0).

### `read(svg)`



## [read_qrm_schedule.py](scripts/read_qrm_schedule.py)

Cross-check 320 disk centres from the Fig. 4 crop documented in the report.

### `read(crop)`



### `read.disk(x, y)`



### `read.panel(x, y, n=4, dx=22.1, dy=22.1)`



## [replay_atommovr_pairs.py](scripts/replay_atommovr_pairs.py)

Observe the final target after the fixed Fig. 5c baseline moves, without new draws.

### `replay(task)`



### `main(output, workers)`



## [replay_atommovr_rounds.py](scripts/replay_atommovr_rounds.py)

Trace failed NaiveParHung inputs through the original 30 rounds and 30 more.

### `batch(job)`



## [run_assignment.py](scripts/run_assignment.py)

Use SciPy's rectangular assignment solver; this does not schedule atom paths.

### `checks()`

用小规模穷举独立核对 SciPy 矩形分配最优值；返回检查项目名称。

### `main()`

读取二维占据套件，分别做 cityblock 与平方欧氏费用匹配并保存所有样本。

费用单位为格点距离或其平方；不足原子保留失败行，不生成路径或 AOD 波形。

## [run_atomflow_cpu.py](scripts/run_atomflow_cpu.py)

Run unchanged author C++ tests using Xilinx AP types and functional FIFOs.

This is neither HLS synthesis nor a clock/DDR/AXI latency simulation.
Third-party source is supplied separately; no author code is redistributed.

### `parse_results(content)`

Keep functional counts, including the expected partial-fill case.

### `main()`



## [run_atommovr_fig2a.py](scripts/run_atommovr_fig2a.py)

AtomMovr Fig. 2a. Run the public BCv2 sweep with a shared loading pool.

### `benchmark(side, lifetime, shots, seed, batch_id)`



### `simulate(pool, side, lifetime, seed, batch_id)`



### `run_batch(pool_path, side, lifetime, seed, first, count)`



### `main()`



### `main.collect(result, key)`



## [run_atommovr_fig2b.py](scripts/run_atommovr_fig2b.py)

Rerun the three round limits of AtomMovr Fig. 2b with a common loading pool.

### `run_batch(pool, seed, start, rounds)`



### `main()`



## [run_atommovr_fig3.py](scripts/run_atommovr_fig3.py)

AtomMovr Fig. 3, independent shots at the paper's full budget.

### `setup()`



### `heuristic(pool, method, index, first)`



### `distances(array, crosscheck)`



### `lower(method, index, first)`



### `simulate(method, index, first, pool_file)`



### `main()`



## [run_atommovr_fig4.py](scripts/run_atommovr_fig4.py)

Fig. 4 with fixed upstream atommovr; author data and fresh shots stay separate.

### `now()`



### `sha(path)`



### `dump(path, data)`

Atomic JSON replacement; non-finite means become explicit nulls.

### `dump.clean(v)`



### `seeded_loading(seed, point)`

Supply upstream's missing default resampling RNG, without changing physics.

### `make_benchmark(shots, seed, point)`



### `simulate_point(pool, seed, point)`



### `environment()`



### `summarize(rates, times, shots, identity)`



### `plot(rates, output, title, shots)`



### `author_data(args)`



### `simulate(args)`



### `aggregate(out)`



### `main()`



## [run_atommovr_fig5c.py](scripts/run_atommovr_fig5c.py)

Reproduce Fig. 5c using the fixed author implementation and all shots.

Only the sweep scheduler and random stream injection are local. Shared initial
states, target construction, planning, move evaluation and statistics are upstream.
Author archive recalculation is a separate command and never adds fresh shots.

### `make_benchmark(shots, points)`



### `random_streams(seed, point, batch=0)`

Also seed Python's dual-occupancy resolver used during reloading.

### `simulate_point(pool, seed, point, batch=0)`



### `summarize(fills, times, identity)`



### `plot(metrics, path, author=None)`



### `author_data(args)`



### `aggregate(out, tasks, shots, author_path=None)`



### `simulate(args)`



### `main()`



## [run_atommovr_fig5de.py](scripts/run_atommovr_fig5de.py)

AtomMovr Fig. 5d/e. Share each loading pool across the six author curves.

### `benchmark(prob, shots)`



### `run_batch(pool_path, point, start, stop)`



### `main()`



### `main.collect(row, key)`



## [run_baseline.py](scripts/run_baseline.py)

Run existing HiPARS planners on fixed occupancy inputs, without training or hardware access.

### `validate_case(case)`

校验最多 4096 位点的二维二值占据及半开目标框，返回独立 C 连续布尔副本。

### `run_case(case, method, sorter)`

用既有 HiPARS 顺序/并行规划器运行一例，返回状态、耗时和搬运对象。

原子不足或目标已满不调用 C++；保留异常与结束占据。这里只检查最终填满
和守恒，顺序搬运数与并行批次数不能互换，也未核对真实器件时序。

### `run_suite(suite_path, config_path, methods)`

校验套件、配置、构建锁与二进制哈希，再运行全部 case×method 并汇总。

### `main()`

运行 HiPARS 套件并排他创建输出文件；规划失败或结果无效时返回非零状态。

## [run_cnn_assignment.py](scripts/run_cnn_assignment.py)

CNN 分配参考实现的一次运行：生成数据、训练、评估并计时对照。

对 (n, m) = (10,7)、(13,9)、(21,13) 三组分别：生成带 SciPy Hungarian
最优标签的数据集（本地规模小于论文，见 metrics 的 dataset_size），80:20
划分，训练小型 CNN（MSE + Adam），在测试集上按论文口径统计单位置准确率
与整阵列比例，并计时对比 SciPy 求解与 CNN 前向。数据集可用 seed 复现，
不压缩归档原始样本。

### `build_dataset(n, m, count, seed)`

生成 count 个样本的输入、标签与原子掩码；标签由 SciPy Hungarian 求得。

### `main()`



## [run_fourier_hologram.py](scripts/run_fourier_hologram.py)

Train AAAI Fourier U-Net/standard U-Net and compare shared targets with WGS.

Paper budgets are defaults; image size and architecture are local choices.
Checkpoint selection is the final epoch, never the test set. --resume restores
optimizer, epoch and permutation RNG; existing final results are never replaced.

### `dump(path, value)`



### `fit(name, model, train, args, config)`



### `evaluate(model, test)`



### `wgs_baseline(test, iterations, seed)`



### `main()`



## [run_hologram_ai.py](scripts/run_hologram_ai.py)

Reduced-grid Fig. 3 run with public WGS and physically projected evaluation.

### `build_dataset(count, n_spots, image, iterations, seed, expand=8)`

生成 (inputs, targets, wgs_seconds_per_sample, raw samples)。

### `main()`



## [run_minimax.py](scripts/run_minimax.py)

AAAI 2026 MMH 两阶段分配，与欧氏距离和、距离平方和在同输入上比较。

复用 assignment.py 和既有 smoke 输入；三组论文规模使用明确标注的本地随机
装载。输出指标 JSON 以及每条分配的压缩坐标，不运行全息网络或硬件。

### `build_cases(config, smoke, samples)`

返回原文两点反例、原有 smoke 及三组尺度的完整输入，不丢弃失败初态。

原文反例和 smoke 单位为任意长度/格点；论文规模组通过 scale 转成微米。
每个场景的第 i 个初态单独使用 first_seed + 场景序号*1000 + i，修改
样本数量不会改变之前的初态。完整 occupancy 和 seed 随结果保存。

### `summarize(records)`

按场景和方法统计全部/已分配/原子不足数量，以及已分配样本的均值。

距离单位继承场景；规划时间为秒。失败没有虚构零距离，也不移出分母。
几何步数只对使用微米坐标的三组阵列统计，不与规划时间混用。

### `main()`

运行三种目标；--samples-per-scenario 可用于先做小样本，默认每组 20 个。

metrics.json 保存输入、全部结果和均值；assignments.npz 的每个 key 是
(目标数, 2, 2) 数组，第二维依次为 source/target，坐标单位见对应记录。
原子不足的行保留空 assignments。输出文件存在时拒绝覆盖。

## [run_minimax_transport.py](scripts/run_minimax_transport.py)

复用已归档分配，补算三种方法的同步直线间距与论文损耗预测，不重新匹配。

默认读取 minimax-20261027；只处理单位为 μm 的规模组，smoke/任意单位反例
保留在原结果中，不把格点误当微米。新目录保存汇总、逐原子指标和源文件哈希。

### `summarize(records)`

按场景/方法统计总数、已评估数和指标均值；保留未分配样本的状态计数。

### `main()`

读取 --source metrics.json 与同目录坐标；输出到新目录，拒绝覆盖历史。

源结果的晶格间距与位移上限直接复用。逐原子数组为 (目标数, 5)，各列
含义写在 per_atom_columns；行顺序与原 assignments.npz 完全一致。
原子不足等未分配状态仍写入新记录，不生成虚构运动或零损耗结果。

## [run_ppm.py](scripts/run_ppm.py)

PPM 蒙特卡洛：论文条件（方形/矩形源阵列）与已归档 Tetris 同输入对照。

论文条件按 Optics Express 33, 50034 (2025) §2/§3：装载率 50% Bernoulli，
目标约占源阵列 40%；方形源边长 ceil(sqrt(N/0.4))，矩形源取 L 行、列数
ceil(N/0.4/L)。同输入对照直接读取 Tetris 归档的初态与目标，不重抽。
每点默认 100 个初态（论文 1,000），只作描述性拟合，不追调论文数字。

### `source_shape(dataset, size)`

返回 (行数, 列数)；方形源占约 2.5N 格点，矩形源行数等于 L。

### `generated_case(dataset, size, trial)`

按论文条件生成一个初态；目标为 L×L 居中块，保留装载不足初态。

### `archived_cases(source_path, source)`

读取 Tetris 归档输入；PPM  reduced 匹配保持目标区内已填原子。

### `evaluate(case, cost_mode)`

运行一次 PPM（含轨迹修正激活）；返回带状态与指标的输入副本。

### `fit_scaling(records, dataset, field)`

对该数据集五点拟合 log(指标)=a·log(N)+b，返回 a、b；只作描述。

### `summarize(records)`

逐 (数据集, 几何, L) 汇总；失败保留在分母与状态计数中。

### `main()`

一次运行覆盖论文条件两组与同输入对照；结果与输入分别压缩归档。

## [run_ppo.py](scripts/run_ppo.py)

Train a bounded SB3 reference implementation, then evaluate held-out seeds.

### `checks()`

验证 Gymnasium 接口、相邻移动、守恒、奖励、终止/超时及可重复初态。

### `main()`

用 SB3 短训练后保存重载，并用 8 个留出初态评估随机与确定性策略。

默认 8192 环境步、CPU 单线程；输出权重和逐回合指标，不声称已达论文收敛。

## [run_ppo_comparison.py](scripts/run_ppo_comparison.py)

Continue an existing SB3 model and compare the 1D paper's metrics explicitly.

No author model, A* source or original test seeds are available. Assignment
uses SciPy and respects Algorithm 1; it is a separate traditional baseline.

### `main()`

续训已保存的 50 位点 PPO，与旧策略、随机策略和 SciPy 定向调度比较。

--additional-timesteps 是环境步数，--episodes 为各规模初态数。保存原文
Table 3、回合统计和未对齐条件；不同维度的规划器结果不充作 PPO 泛化。

## [run_ppo_method_comparison.py](scripts/run_ppo_method_comparison.py)

Same-checkpoint, equal-budget 2x2 comparison of two paper-method statements.

### `class MethodRecord(TrainingRecord)`

在共同训练记录之外，对首个与每 4096 步 rollout 做无优化器更新的模式诊断。

### `MethodRecord.__init__(self, output)`

初始化本分支输出目录与 BatchNorm 模式探针记录。

### `MethodRecord._on_rollout_end(self)`

采集结束、更新之前调用模式探针；探针会恢复网络状态。

### `main()`

从同一 checkpoint 运行 2×2 方法对照，校验初始权重/Adam及保存重载一致性。

预算为环境步数；确定性与随机评估共用初态，后者只是小样本诊断。
结果、权重和进度分别写各分支目录，拒绝覆盖已存在的分支。

## [run_qrm.py](scripts/run_qrm.py)

Run a declared QRM functional reconstruction; retain every input and move.

### `main()`



## [run_tetris.py](scripts/run_tetris.py)

一次有边界的 Tetris 蒙特卡洛：复用第三方规划和 SciPy 分配，不追调论文数字。

两种几何各五个 L、每点 100 个无条件 Bernoulli(0.5) 初态。论文 Fig.3 的
每点 10000 次与作者随机种子未复用；本地拟合只描述当前小样本和尺度范围。
完整坐标、选中/忽略原子、移动批次及独立分配存入 cases.jsonl.gz。

### `make_case(geometry, size, trial)`

生成 Fig.3 尺寸与装载率下的本地输入，不重抽数量不足的初态。

compact 边长 ceil(sqrt(2)*L+1)，staggered 边长 L+1。矩形目标用共用
occupancy_points 构建；staggered 取该 L×L 区内相对坐标和为偶数的点。
目标起点 floor((边长-L)/2) 是本地约定。每个输入的 RNG 独立，增删规模
不会改变其他输入；NumPy SeedSequence 的四项熵随结果归档。

### `statistics(values)`

返回样本数、均值和样本标准差；没有数据用 null，不伪造零结果。

### `summarize(records)`

按几何与 L 汇总，两个算法的主对照严格使用 Tetris 成功的同一子集。

另存所有可分配初态的 SciPy 距离统计，防止 Tetris 失败样本在报告中消失。
Tetris 位移是并行批次最大值之和，SciPy 是顺序欧氏距离和；无硬件时间比。

### `describe_scaling(summary)`

在每几何五点上拟合 log(mean distance) 对 log(目标原子数) 的斜率。

不是对论文点的再拟合，没有论文误差范围或同等采样；不以斜率接近程度判定
复现。顺序对照与 Tetris 使用同一成功子集，单位均为相邻格点距离。

### `main()`

加载固定上游，运行一次预定实验，归档全部输入与失败原因到新目录。

## [run_tetris_timing.py](scripts/run_tetris_timing.py)

读取已归档 Tetris 计划，换算顺序串行与 Tetris 时间并拟合规模标度。

不调用上游规划器或 SciPy 分配器，不重抽输入；失败输入保留原有状态。
时间模型与常数见 tetris_timing.py；拟合只描述本地五点，不代表原文 Fig.6
的复现。

### `fit_scaling(rows, field)`

对每几何五点拟合 log(时间秒) = a log(N) + b，返回斜率 a 与点数。

少于两个非正值时返回 None；这是五点描述性拟合，没有论文式不确定度。

### `summarize(records)`

逐几何/规模汇总时间对照；未规划输入留在分母及失败状态中。

### `main()`

读取源归档，按论文 §III 常数换算时间，保存逐输入与汇总结果。

## [run_tetris_transport.py](scripts/run_tetris_transport.py)

直接分析已归档 Tetris 计划：连续间距、多余原子阻挡与仅运动段时间。

不重抽输入，不调用上游规划器或 SciPy 分配器。保留全部输入和原有失败状态，
输出逐批身份/时间/间距与两种清除条件的比较；旧计划和结果保持原样。

### `summarize(records)`

逐几何/规模汇总两种条件；未规划输入仍留在分母及失败状态中。

### `main()`

读取源 metrics 与逐输入计划，在新目录保存后处理结果、源哈希及模型条件。

--minimum-clearance 单位为格点；--site-time-us 只换算运动段时间，绝不是
重排总时间。固定归档中每行计划与 case 对应，结果通过 archive_line 引用。

## [sample_ppm_markers.py](scripts/sample_ppm_markers.py)

Extend the previous fixed Li Fig. 5 simulation to all plotted target sizes.

### `init()`



### `sample(output, workers)`



## [tetris.py](scripts/tetris.py)

调用 aod_vs_ripa 的 Tetris 核心，仅适配输入、选中原子回放和结果记录。

算法来自第三方 MIT 实现，并非论文作者工程；固定提交由总仓库运行入口检查。
上游只产生整数格点的行/列批次。未选原子不参与回放，不能据此推断完整阵列
无碰撞、原子已被清除或硬件组装成功。这里不重复实现 Tetris 的列优先分配。

### `load_core(checkout)`

按文件加载上游纯 Python 核心，避免引入其完整调度器和硬件依赖。

checkout 应为 experiments.json 固定版本的干净目录。预先注册模块是
Python dataclass 解析类型注解所需；上游算法与数据类均原样使用。

### `load_core_file(path)`



### `replay_selected(plan)`

同时应用每批次端点，检查选中原子的来源、守恒和最终目标集合。

回放只包含 assigned_source_sites；一个批次先整体移除再整体放入，
因此不会把同批次内的端点交接误判为冲突。不计算连续轨迹、碰撞半径、
未选原子阻挡或移除成本。端点重合或原子丢失直接报错，不计作成功样本。

### `evaluate_tetris(core, sources, targets)`

返回 (逐输入摘要, 可归档计划)，保留数量不足与分布不适合两类失败。

输入为 (row, col) 格点。allow_extra_atoms 沿用上游约定：每行只取最左边
的所需原子，达到目标数后忽略剩余原子。计时仅含规划调用；位移指标为
每批最大单原子格点位移之和；实际移动批次数不包括零位移批次。

## [tetris_fig2a.py](scripts/tetris_fig2a.py)

Replay the compact example, comparing the planned states to Fig. 2a of arXiv:2210.10364v2.

### `read_frames(figure)`



### `replay(initial, target, core)`



### `main()`



## [tetris_fig3.py](scripts/tetris_fig3.py)

Recompute Wang et al. Fig. 3 on its digitized sizes; compare to the supplied vector art.

### `references(svg, color)`



### `parallel_distance(loaded, size, offset, staggered, compact_surplus=False, column_offset=None)`

Same order as the third-party planner, storing only remaining rows and max displacements.

### `assignment_distance(targets, sources)`



### `point(group, size, reference, core, success_budget=False)`



### `main()`



## [tetris_fig3_compact_reference.py](scripts/tetris_fig3_compact_reference.py)

Compare two overfull-line policies from a pinned implementation on the Fig. 3 inputs.

### `compare(reference, row, seed)`



## [tetris_fig3_costs.py](scripts/tetris_fig3_costs.py)

Replay the seven sequential Fig. 3 points with separate assignment and scoring distances.

### `optimal_with_sources(costs, source_ids)`



### `scores(targets, sources, compare_sources=False)`



### `compare(row, seed, reference=None)`



### `main()`



## [tetris_fig3_fits.py](scripts/tetris_fig3_fits.py)

Compare the printed fits, marker means and binomial shortage probabilities for Fig. 3.

### `power_fit(n, y, sigma=None)`



### `power_fit.model(x, amplitude, exponent, intercept)`



### `dashed_path(svg, color, last_n)`



### `diagnose(svg, baseline, surplus)`



## [tetris_fig3_loading.py](scripts/tetris_fig3_loading.py)

Test the loading distribution and target position separately on the same staggered inputs.

### `summary(values, insufficient, row)`



### `paired(original, alternative)`



### `compare(row, seed)`



## [tetris_fig3_squared.py](scripts/tetris_fig3_squared.py)

Test Lee et al.'s squared-distance assignment on Wang Fig. 3 sequential inputs.

### `replay(row, seed)`



### `main()`



## [tetris_fig3_surplus.py](scripts/tetris_fig3_surplus.py)

Change only row displacement on compact rows where all atoms fit in the target band.

### `compare(row, seed)`



## [tetris_fit.py](scripts/tetris_fit.py)



### `fit(x, y)`



### `fit.at(b)`



### `value(x, p)`



### `changes(s)`



### `diagnose(x, r, b, tol=0)`



### `moments(x, r, b, w)`



### `run(out, root=None)`



## [tetris_loading.py](scripts/tetris_loading.py)

Fixed-configuration loading diagnosis; Python 3.11 standard library only.

### `logcdf(n, k, p)`

Log P(Bin(n,p)<=k), lower-side sum; no tail subtraction.

### `q(row, p)`



### `decreasing_root(fun, target)`



### `cp(k, n)`



### `load_rows()`



### `calculate()`



### `main()`



## [tetris_paired.py](scripts/tetris_paired.py)

Offline shared-stream diagnosis for Wang Fig.3; Python 3 standard library.

### `audit_source(source)`

Fail closed if the audited generator or stopping rule changes.

### `batches(rows)`



### `logsum(values)`



### `weighted_logpmf(specs, cap)`

specs=(trials, p, weight); truncate only nonnegative counts above cap.

### `decimal_events(specs, intervals, precision=60)`

Independent polynomial recurrence: exact rational p, Decimal arithmetic.

### `event_bounds(draws)`



### `summarize(items, mode)`



### `build(base=BASE)`



### `write_output(result, outdir)`



### `main()`



## [tetris_reservoir.py](scripts/tetris_reservoir.py)

Finite half-filled reservoir diagnosis; Python 3.11 standard library.

### `shortage(m, n, h=None)`

P(X<n), iid Bin(m,1/2) or Hypergeom(h,h/2,m).
Normalize a mode-centered recurrence over the entire support.

### `even_population(m, r)`



### `read_points()`



### `weighted(rows, qs)`



### `reservoir_probs(rows, r)`



### `crossing(rows, target)`



### `scenario(rows, name, qs, ms=None, hs=None)`



### `build()`



### `build.add(name, qs, ms=None, hs=None)`



### `render()`



### `main()`



## [tetris_supply.py](scripts/tetris_supply.py)

tetris_supply.py — 图3 原子不足（initial atom supply）精确统计对照。

只读归档结果 results/tetris-fig3-20261211/{metrics,fit-loading}.json，
不重复采样、不调用规划器。主指标：独立 Bernoulli(0.5) 装载下，给定实际阵列
边长 side 与目标原子数 N，初态原子不足概率 P[Bin(side^2, 0.5) < N] 的精确值、
每点 10,000 次对应的期望不足数、归档实际不足数，以及相对论文 0.18% 的
精确二项尾概率（样本波动能解释观测差异的程度）。另附“重抽一次”诊断
（每点多至两次独立装载，两次均不足才判失败，概率 p^2）。

环境：Python 3 标准库（math/json/csv/hashlib/argparse），无第三方依赖。
输出：确定性 JSON（paper_reproduced=false）与同目录 comparison.csv（LF 换行）。

### `_betacf(a, b, x)`

Numerical Recipes 的续分式（Lentz）。返回 I_x(a,b) 的比值部分。

### `_betai_log(a, b, x)`

精确到双精度的 I_x(a,b)，返回 (log 自然值, 值)。

尾部极小（如 1e-3000）时会下溢为 0.0，但 log 仍准确，供 log10 报告使用。

### `binom_le(k, n, p)`

P[Bin(n,p) <= k]。

### `binom_ge(k, n, p)`

P[Bin(n,p) >= k]。

### `binom_ge_log10(k, n, p)`

P[Bin(n,p) >= k]，返回 (log10, 值)。尾极小时值下溢、log10 仍准确。

### `chernoff_ge_log10(n, p, k)`

严格上界（Chernoff/Sanov 大偏差）：log10(P[Bin(n,p) >= k]) <= 该值。

仅当 k > n p 时给出非平凡上界；返回的是“真对数概率的一个上界”，
即 log10(真概率) <= 返回值。

### `hoeffding_le_log10(total_draws, mean, c)`

严格上界（Hoeffding）：P[Z <= c] <= exp(-2 (mean-c)^2 / total_draws)，c<=mean。

其中 Z 是 total_draws 个独立 Bernoulli 的和。

### `forecast_geometry(group, L)`

按图 3 的口径重建阵列边长与目标原子数（用于与归档互证）。

### `log_cdf_le(specs, c)`

Log P[sum Bin(n_i, p_i) <= c]. Nonnegative counts permit truncation at c.

### `logsumexp(terms)`



### `poisson_binomial_cdf_le(specs, c)`



### `load_archived(base)`

读归档的 28 点结果与 fit-loading；校验 metrics 哈希与记录一致。

### `compute_points(metrics, fit)`

逐规模计算精确不足概率、期望、二项尾值与重抽一次诊断。

### `compute_aggregates(points)`

逐组及全体：观测/期望/标准差/z、相对论文 0.18% 的精确尾概率与重抽一次期望。

### `redraw_diagnostic(points)`

重抽一次口径：每点多至两次独立装载，两次均不足才计为失败。

组内不同点的不足概率不同。按尝试计数时需按各点期望尝试数 1+p 加权。

### `build(base)`



### `_csv_rows(result)`



### `write_output(result, out)`



### `main(argv=None)`



## [tetris_timing.py](scripts/tetris_timing.py)

Tetris 与顺序搬运的时间对照模型；常数取自原文 §III 与 Table 1 文字。

只把已归档的计划和独立分配换算成时间，不重新规划。默认常数为论文公开
测量值：相邻格点 30 μs、单次转移 35 μs、相机起始延迟 835 μs、每像素行
传输 37.1 μs 且每行原子占 3 个像素行。这些默认值可用参数覆盖；本地
换算把各段简单相加，未复现 FPGA 流水线重叠，不代表硬件实测。

### `batch_travel_seconds(moves, site_time_us=30.0)`

返回 (运动段秒数, 实际移动批次数)：各批最大单原子位移之和 × 每格时间。

moves 为已归档计划的批次列表，source_sites/target_sites 同序成对。零位移
批次自然贡献 0，且不计入移动批次数；位移单位为相邻格点距离。

### `sequential_serial_seconds(assignments, site_time_us=30.0)`

返回 (串行运动段秒数, 实际移动对数)：各对分配代价之和 × 每格时间。

assignments 为已归档的 SciPy 欧氏距离最小和分配（含 cost 字段）。一次只
移动一个原子，没有并行；这是论文 Fig.3 顺序对照 Hungarian 口径的本地
时间版，不是作者硬件计时。零代价对（原地不动）不计入移动数。

### `starting_overhead_seconds(n_atom_rows, cam_latency_us=835.0, pixel_row_transfer_us=37.1, pixel_rows_per_atom_row=3)`

起始开销秒数：相机延迟 + 每个原子行的像素行传输等待之和。

原文 §III 给出 tau_cam=835(5) μs、每像素行 37.1(1) μs、每原子占 3×3
像素；FPGA 解码/算法/波形/延迟的重叠与小项未建模，属上限式近似。

### `total_time_seconds(travel_s, moving_batches, overhead_s, transfer_us=35.0)`

总时间估计：运动段 + 每实际移动批次一次静态↔移动光镊转移 + 起始开销。

35 μs 为原文 §III 的转移时间；按每移动批次计一次是本地单侧约定， ramps
上下各一次还是合并计一次原文未明说。与运动段时间一样只是软件换算。

### `case_timing(case, site_time_us=30.0, transfer_us=35.0, cam_latency_us=835.0, pixel_row_transfer_us=37.1, pixel_rows_per_atom_row=3)`

返回单个已规划归档输入的时间对照 dict；不改动输入。

时间单位统一为秒，便于与寿命曲线比较；speedup 为顺序串行时间除以
Tetris 对应口径时间，分母为 0（无移动）时记 None。

## [tetris_transport.py](scripts/tetris_transport.py)

Tetris 已存批次的连续路径分析；不重新规划，不推断硬件成功率。

每批原子同起止时刻沿直线移动，其他原子静止。比较多余原子保留在原位与
搬运前已清除两种条件；清除只是显式的软件状态转换，没有虚构移除路径或
耗时。若路径穿越，仍按原计划计算后续几何，不能把它当作真实碰撞后的演化。

### `distance_or_none(squared)`

距离平方转为格点距离；没有比较对象时用 None，便于标准 JSON 归档。

### `analyze_transport(case, minimum_clearance=1.0, site_time_us=30.0)`

返回逐输入摘要和带原子身份的批次记录，只接受已规划的归档输入。

原子 ID 为原 source_sites 的零起始索引，所有批次保持该身份。每批同时
更新位置，避免端点接力被误判。几何复用公共解析公式，无需离散采样。
minimum_clearance 是本地中心间距要求（格点），不是原子碰撞半径；默认
1 格。30 μs/格来自论文 §III 的设置，仅用于运动段，不含转移/清除/读图。

## [transport_metrics.py](scripts/transport_metrics.py)

公共同步直线几何，以及 AAAI 2026 p.27490 的原子损耗预测。

几何函数沿用输入的长度单位，支持同组原子或两组原子的连续同时刻间距；
Tetris 逐批调用几何部分，包含该批未移动的原子。损耗函数另要求微米，仍只
用于三种分配的已选原子；不把 MMH 损耗系数用于 Tetris。
Ptotal 按论文公式为各原子存活概率之和，即预计存活数，并非整阵列成功概率。

### `_closest_squared(source2, target2, velocity2)`

由两端距离平方与相对速度平方求 tau∈[0,1] 内最近距离平方。

输入可以是 pdist 的压缩数组或 cdist 的矩阵。所有几何入口共用此式，
避免分批移动与整体移动使用不同的同时刻定义。

### `minimum_cross_clearance_squared(sources, targets, other_sources, other_targets)`

返回第一组各原子对第二组的连续最小间距平方，复杂度 O(MN)。

两组不共享原子，坐标均为 (数量, 2)，每组首尾同序。第二组可保持静止，
也可同步移动；空第二组返回 inf。Tetris 用此函数分别计算当前批次与
其他选中原子、未选原子的间距，避免每一批都重算所有静止原子对。

### `minimum_clearance_squared(sources, targets)`

返回每个原子对其他原子的最小同时刻间距平方，单位为输入长度的平方。

sources/targets 是同序的 (N, 2) 坐标。归一化时间 tau∈[0,1]，相对位置
u + tau*w 的最小值在 clip(-u·w / |w|², 0, 1)。用 SciPy pdist 复用
两两距离计算；u·w=(目标距离²-源距离²-相对速度²)/2。相对静止时取
tau=0。这不是两条线段在不同时刻的几何距离，也不是控制帧采样距离。
无其他原子时返回 inf；空输入返回空数组。时间和内存复杂度均为 O(N²)。

### `linear_transport_metrics(sources, targets, lattice_spacing_um=4.0, max_step_um=0.5)`

返回汇总 dict 与逐原子数组 dict；仅为论文公式在给定轨迹上的预测。

a 为晶格间距（μm），T=ceil(dmax/max_step_um)，零位移 T=0。
Pmoving=exp[-(0.0076/a²)*T*d²]，Pcross=1-exp[-(80/a²)*delta²]，
Psingle=Pmoving*Pcross；Ptotal=sum(Psingle)。百分比以已选目标数为分母。
各原子数组与输入行顺序一致，便于与原分配配对复查。少于两个原子时
间距均值/最小值用 None 表示无定义；单原子 Pcross=1。
