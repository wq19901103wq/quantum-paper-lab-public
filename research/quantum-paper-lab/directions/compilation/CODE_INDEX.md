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

## [adaptive_replay.py](scripts/adaptive_replay.py)

Offline replay and validation-only strategy-selection simulation.

Python 3.11 standard library only. Reads the archived experiment
``results/adaptive-20261028-r2/{metrics.json,circuits.json}`` exactly once.
``metrics.json`` holds 715 records produced by scripts/run_adaptive_compilation.py
(pytket rebase plus local SB3/GINE training), see ADAPTIVE_COMPILATION_COMPARISON.md.

What this script does
---------------------
1. Recompute the per-circuit removal fraction ``(gates_before - gates_after) /
   gates_before`` for every archived record and compare each split/method mean
   and median with the values already summarized in the archive.
2. Report each trained seed (7/19/43) separately on test(32)/ood(16) together
   with the equal-weight seed average, next to the paper values of
   arXiv:2601.21629 (0.577/0.567 same-distribution, 0.557/0.520 extrapolation;
   default-pass 0.418/0.5, 0.415/0.5) -- the author aggregation over seeds is
   not stated, so the three seeds are always listed side by side.
3. Offline decision simulation between the two archived trained policies that
   locally collapsed to a single pass: KAK (ppo_trained_7, identical to
   _43) and GreedyPauli (ppo_trained_19). A single-layer threshold rule over
   pre-inference native-gate features (width, native two-qubit count and native
   gate statistics) is frozen using only the 16 validation circuits, then
   evaluated on the same validation, the 32 test and the 16 ood circuits.
   Baselines are each reference group's fixed single strategy and the post-hoc
   per-circuit oracle upper bound. Zero-denominator inputs are reported
   separately and excluded from means/medians.

This is an offline decision simulation over archived outputs; it does not
retrain or replace the paper's GINE/PPO pipeline (paper_reproduced=false).

Usage (run from directions/compilation/)
    python3 scripts/adaptive_replay.py --output results/adaptive-replay-20261215/metrics.json

### `default_archive_dir() -> Path`

Return the archived results directory relative to this script.

### `fraction(before: int, after: int) -> float | None`

Removal fraction with an explicit null for a zero initial count.

### `circuit_features(circuit_record: dict) -> dict`

Pre-inference features of a rebased native input circuit.

Only gate statistics of the input are used; ``n_qubits`` is read from the
archive record (kept consistent with the circuit via a max-qubit check).

### `count_zz_in_output(output_circuit: dict) -> int`

Count native two-qubit gates (ZZPhase) in an archived output circuit.

### `verify_archive(metrics: dict, circuits: list) -> dict`

Strictly verify every archived record; raise RuntimeError on any breach.

Covers the removal-fraction formula, final-state gate source (gates_after
equals the output ZZPhase count and the output stays in the native set),
the de-phased unitary error bound, action-to-stop consistency, the trained
strategies' collapse, the identity of the two KAK policies, and the lack of
overlap between split circuit sets/seeds.

### `verify_archive.guard(cond: bool, message: str) -> None`



### `recomputed_groups(records: list) -> dict`

Per split/method mean/median over per-circuit fractions (null excluded).

### `compare_with_archive(metrics: dict) -> dict`

Compare recomputed group stats against metrics['summary'].

### `paper_comparison(metrics: dict) -> dict`

Per-seed trained stats, equal-weight seed average and default level 2.

### `_feature_value(item: dict, feature: str) -> float`



### `_decide(rule: dict, features: dict) -> str`

Map a frozen single-layer rule to KAK or Pauli.

### `fit_rule(validation_items: list) -> dict`

Freeze the best single-feature threshold rule on the validation items.

All items must belong to the validation split (no test/ood information may
enter the fit). Ties in the validation mean are resolved by the first rule
in the fixed iteration order, making the fit deterministic.

### `selection_items(metrics: dict, circuits: list) -> list`

Pair each non-train circuit with both strategies' archived fractions.

### `evaluate_split(items: list, rule: dict) -> dict`

Mean/median, win-lost-tie, oracle upper bound and recoverable space.

Circuits with a null fraction (zero initial two-qubit gates) are reported
in ``zero_denominator`` and excluded from every aggregate here.

### `evaluate_split.tally(chosen, base)`



### `_fmt(value)`



### `build_csv_rows(compare: dict, paper: dict, selection: dict, verification: dict) -> list`

Tidy comparison rows: table,split,method,metric,archive,replay,difference.

### `analyze(metrics: dict, circuits: list) -> dict`

Run all three parts and return the metrics document and csv rows.

### `write_outputs(results: dict, output_path: Path) -> Path`

Write metrics.json and same-directory comparison.csv, overwriting safely.

### `main(argv=None) -> int`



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

## [read_rlions_source.py](scripts/read_rlions_source.py)

Read the three Matplotlib confidence polygons before conversion to SVG.

### `extract(pdf, fig)`



### `main()`



## [rlions_50.py](scripts/rlions_50.py)

Compare strict QV50 deadlines with Schier's archive and two local search variants.

### `inputs()`



### `build(binary)`



### `validate(problem, codes)`



### `select(trials, cap)`



### `search(binary, problem, cap, arm)`



### `run_one(job)`



### `execute(output, jobs)`



## [rlions_50_plot.py](scripts/rlions_50_plot.py)

Plot the paired QV50 compilation times and the contribution of value learning.

### `plot(folder)`



## [rlions_50_report.py](scripts/rlions_50_report.py)

Replay complete QV50 plans and compare matched deadlines without dropping late cases.

### `extract(checkout, dest)`

Save only the original heuristic action numbers after matching all inputs.

### `verify_reference(cases)`

Test one shared register permutation across all 100 heuristic traces.

### `comparison(actual, baseline)`



### `check_arm(c, row, arm)`



### `paired(c, row)`



### `summarize(rows)`



### `summarize.col(key)`



### `report(output)`



## [rlions_author_table.py](scripts/rlions_author_table.py)

Recompute the author's QV6 optimality-gap table from released data.

Runs the original entry point unchanged. The local seed makes its randomized
ordering repeatable; these are archived compiler outcomes, not new policy runs.

### `main()`



### `main.capture(frame, *a, **kw)`



## [rlions_bands.py](scripts/rlions_bands.py)

Offline fixed-denominator percentile bands for archived RLIonS QV durations.

### `positive(value)`



### `load_samples(path)`



### `percentile(sorted_values, p)`

Linear interpolation at (n - 1) * p, including endpoints.

### `bootstrap(values, seed, resamples=RESAMPLES)`



### `analyze(path=INPUT, reference_path=REFERENCE)`



### `main()`



## [rlions_bands_inputs.py](scripts/rlions_bands_inputs.py)

Extract plotted confidence envelopes from arXiv:2605.22463v1 with Poppler 26.06.0.

### `extract(svg, page)`



### `main()`



## [rlions_budget.py](scripts/rlions_budget.py)

对照 RLIonS 图 4 的逐题编译时限与最终动作，另查表 II 同初态的单批搜索记录。

### `load_cases()`

读取图 4 的 X 型动作、编译时间与对应启发式基线。

### `by_size(cases)`

区分正文逐题时限、程序按规模设置的秒数和整次编译耗时。

### `same_input(case, other)`

同名还需电路和四个寄存器中离子的顺序相同。

### `single_batches(cases, upstream)`

只问单批能否在图 4 时限内产生更短的方案，不推断最终赢家首次出现的时间。

## [rlions_deadline.py](scripts/rlions_deadline.py)

Schier 表 II，在同一批次顺序下比较首批豁免、逐题时限和一秒下限。

### `paired(name, ref, sat)`

按两套文件的实际栈名读取初态，拒绝同名异题。

### `extract(upstream, dest)`

保留基线动作及各题全部批次的原顺序，去掉重复的策略名和固定字段。

### `verify_baselines(cases)`

分别试遍启发式与 SAT 的 24 种统一区号，核对最后一步完成全部门。

### `limits(seconds)`

同题配对，表格两列用严格小于，实际截至时刻允许相等。

### `select(elapsed, steps, cap, mode)`

只取首个超时批次之前的完整前缀，原表无条件纳入首批。

### `compare(case, batches, rng)`

一次排列供所有条件使用，另穷举首批求出交付概率。

### `summarize(rows)`

缺题时只报告有解样本的配对均值，并列未交付分母。

### `summarize.total(key)`



### `run(path, output)`

重排每道题的整条记录，对照旧脚本实测结果与正式版表 II。

## [rlions_deadline_plot.py](scripts/rlions_deadline_plot.py)

按基线编译耗时排列 100 道 QV6 题，同时展示最快一批与首批按时比例。

### `plot(folder)`

相同横坐标代表同一题，每题每条批次记录等概率排在第一位。

## [rlions_gaps.py](scripts/rlions_gaps.py)

Python 3.11 standard-library archive comparison.

### `number(x)`



### `compare(data)`



### `main()`



## [rlions_joint.py](scripts/rlions_joint.py)

Offline whole-row RLIonS Table II replay; Python 3.11 standard library.

### `features(g)`



### `inverse(a)`



### `quadratic(d, inv)`



### `moments(problems, repeats=50)`



### `wilson(k, n)`



### `sample_row(prepared, rng, repeats=50)`



### `prepare(problems)`



### `run(source)`



### `main()`



## [rlions_mqt.py](scripts/rlions_mqt.py)

Offline RLIonS trajectory replay; Python standard library only.

Sources: Schier et al., arXiv:2605.22463v1, Table I, Fig. 3 and
supplementary Table I; m-schier/rlions commit
61cc190395ff237ec31de9d72a8d596ee711270a (Env, TestSets,
QVLSXChip, eval_table_mqt). Independently implemented from the supplied
protocol, without copying upstream code. Four LIFO zones have capacities
1/50/50/2; allow_bad_compute=True; at most one gate executes after a move.
This replays archived policies and uses archived timing: no PPO training,
SAT solving, heuristic rerun or local timing is claimed.

### `preprocess(circuit)`

Suppress a pair only while both endpoints still name each other.

### `replay(case, trace=True)`



### `standard_name(case)`



### `select_families(cases, solved_only=False)`

Filter SAT before taking the first maximal-ion member of each family.

### `select_supplement(cases)`



### `compare(table, actual, paper, methods)`



### `figure_comparison(selected, paper)`



### `analyze(data, trace=False)`



### `analyze.row(c, sat=False)`



### `analyze.percent(selected, denominator, excess=False)`



### `analyze.timing(field)`



### `main()`



## [rlions_mqt_inputs.py](scripts/rlions_mqt_inputs.py)

Rebuild compact inputs from Schier et al. (CC BY 4.0) and arXiv:2605.22463v1.

### `stacks(data)`



### `read_cases(data)`



### `read_table(lines, columns)`



### `figure(svg)`

Read marker translations against the page's own horizontal grid lines.

### `extract(pdf, checkout)`



## [rlions_qv.py](scripts/rlions_qv.py)

Simulate archived X and Q transfers from Schier et al., arXiv:2605.22463v1.
Q-chip conventions follow EnvQ and TestSets at 61cc190395ff237ec31de9d72a8d596ee711270a.

### `q_transfer(spam, drum, compute, capacity, action)`

Ends 1 and 2 share a circular register. Return quarter-step ticks.

### `q_duration(case, capacity, moves)`



### `durations(case)`



### `analyze(path)`



### `main()`



## [rlions_qv_inputs.py](scripts/rlions_qv_inputs.py)

Extract Schier et al. QV action records and independent PDF markers.

### `curves(svg, page)`



### `cases(root, n)`



### `build(pdf, checkout, output)`



## [rlions_qv_plot.py](scripts/rlions_qv_plot.py)

Optional graphic for the published QV means and the simulated sequences.

### `plot(folder)`



## [rlions_ranks.py](scripts/rlions_ranks.py)

Standard-library finite-bootstrap rank diagnostics; no seed search.

### `convolution(values)`

Exact integer coefficients via carry-free Kronecker substitution.

### `binomial_tail(n, p, k)`



### `log_power_difference(hi, lo, exponent)`



### `rank_cdf(cdf, threshold, k, weight, draws=1000)`

CDF of (1-w)Y_(k)+wY_(k+1), ranks are one-based.

Start with Y_(k+1)<=t. Crossing pairs a<=t<b require exactly k
draws <=a, at least one equal a, and the next draw <=bmax.
Multinomial sums telescope over b; ties are already in the first term.

### `rank_cdf.f(i)`



### `distribution(values, denominator)`



### `analyze()`



### `main()`



## [rlions_short.py](scripts/rlions_short.py)

RLIonS Table II shortest budget (0.1 s) reorder distribution.

Archive analysis of the *0.1 s row only* of Schier et al. RLIonS Table II
(arXiv:2605.22463v1, author commit 0ff54cb1252b3fda1a7024ac42c8ca355c486d01).
The inputs are the released compiler logs
``Data/qv6_long/rlions/long-qv6-qvls_x_50_b_fd_l4.csv`` and the per-problem
SAT optima in ``Data/qv6_long/sat/{problem_name}.json``.  Times are author
recorded compile times, not a local benchmark.

Selection rule used by the author table (one shuffled resample)
------------------------------------------------------------------------
For one problem, the rows are shuffled without replacement.  The first row is
always taken; a following row is taken only while the cumulative time stays
strictly below the budget; among the taken rows the one with the fewest steps
is the outcome of that resample.  The gap is ``outcome steps - SAT optimal``.
Each problem contributes 50 independent resamples, and the table aggregates
100 problems (5000 events).

The released minimum recorded time is ~0.0378 s, so *at most two* rows can
fall strictly under 0.1 s.  The per-problem gap distribution therefore equals
the exact counting over ordered (first, second) row pairs, which this script
evaluates in O(n log n) (sort by time + a Fenwick tree over the steps/tie
order) instead of O(n^2).  The four categories are gap 0 / 1 / 2 / >2 and the
per-problem integer pair histogram is the full step-difference distribution.

Aggregates
----------
Mean and variance of each category count and of the average gap follow from
the per-problem probabilities exactly.  Marginal 95% intervals of the four
category proportions come from an exact Poisson-binomial convolution
(50 resamples per problem, 100 independent problems).  The 95% interval of
the average gap uses the exact total-gap-sum convolution when feasible
(numpy is used when importable, otherwise a small pure-stdlib exact path is
attempted); otherwise it falls back to a normal approximation on the exact
mean/std and the approximation is checked against the exact category-count
distributions.  Intervals describe only the reshuffle randomness of the
archived rows.

Replay
------
``--replay existing.json`` reuses the per-problem integer distributions stored
in an existing metrics file and recomputes the whole aggregate without reading
the upstream data.

This is an archived-data reanalysis; it is neither a new policy run, a new
compilation, nor a full-paper reproduction (``paper_reproduced=false``).

### `class Fenwick()`

1-indexed Fenwick sum over the steps/tie positions.

### `Fenwick.__init__(self, n)`



### `Fenwick.add(self, i, delta)`



### `Fenwick.prefix(self, i)`



### `pair_count_histogram(times, steps, opt, budget=BUDGET)`

Exact integer gap histogram over ordered (first-row, second-row) pairs.

Valid because the 0.1 s budget can include at most two rows (guarded by the
three-smallest-times check).  Returns ``(hist, denominator)`` with
``hist[gap]`` counting the ordered pairs ``(a, b)``, ``a != b``, whose
selected result has this gap and ``denominator == n * (n - 1)`` for n >= 2.

### `problem_distribution(times, steps, opt, budget=BUDGET)`

Full per-problem distribution structure used by the aggregate/replay.

### `aggregate_stats(per_problem, resamples=RESAMPLES)`

Exact expectation/variance of the category counts and average gap.

Returns a dict of floats plus exact ``*_frac`` strings.  ``dist_by_cat``
(float per-problem category probabilities) is returned separately for the
exact Poisson-binomial marginal convolution.

### `_comb_row(resamples)`



### `poly_convolve(a, b)`

Float polynomial product, skipping explicit zero coefficients.

### `_factor_binomial(p, resamples, comb)`



### `exact_count_distributions(dist_by_cat, resamples=RESAMPLES)`

Exact marginal Poisson-binomial polynomial for each category count.

### `poly_mean_std(poly)`



### `poly_quantiles(poly, quantiles=(0.025, 0.975))`

First index whose cumulative probability reaches each quantile.

### `category_intervals(polys, n_events)`



### `poly_power(base, exp)`

Binary-exponentiate a polynomial (float coefficients).

### `_per_problem_gap_lists(per_problem)`

Per-problem [(gap_int, Fraction prob), ...] helper.

### `total_gap_distribution_stdlib(per_problem, resamples, max_degree)`

Exact total-gap-sum polynomial in pure stdlib (gaps capped at `cap`).

### `total_gap_distribution_numpy(per_problem, resamples, max_degree)`

Exact total-gap-sum polynomial via numpy.convolve (same capping).

### `avg_gap_distribution(per_problem, resamples, max_degree, use_numpy=None)`

Return (poly_or_None, clipped_events, method).

Exact total-gap-sum polynomial when feasible with the available backend;
otherwise ``(None, 0.0, 'normal')`` so the caller falls back to the normal
approximation on the exact mean/std.

### `avg_gap_ci(aggregate, poly, poly_method=None)`

95% interval of the average gap: exact poly when present else normal.

### `build_cells(expected_percent_frac, expected_avg_frac)`

Five comparison cells for the 0.1 s row (original tolerances).

### `_finite(value)`



### `build_metrics(per_problem, args, extra)`



### `read_upstream(upstream, budget, allow_sha_mismatch=False)`

Load the author CSV and SAT optima, return (per_problem, extra).

### `replay_per_problem(source)`

Validate and rebuild per-problem distributions from a metrics dict.

### `_round(value)`



### `write_outputs(metrics, output_path)`



### `main(argv=None)`



## [rlions_source.py](scripts/rlions_source.py)

Compare native QV polygons with a finite bootstrap and the empirical law.

### `empirical(values, denominator)`

Lattice law of the mean of n independent empirical draws, using FFT.

### `finite(values, rng, verify=False)`



### `analyze(verify=False)`



### `main()`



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
