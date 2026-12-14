# 实验控制与自动优化：代码目录

![实验控制与自动优化的计算模块如何从输入得到指标](figures/code-index.svg)

由总仓库 `scripts/render_code_index.py` 生成；不包含第三方源码和测试。

[方向说明](README.md) · [论文清单](PAPERS.md) · [运行记录](RESULTS.md)

## [analyze_nv_sensing.py](scripts/analyze_nv_sensing.py)

Recount the three-model NV sensing benchmarks in arXiv:2607.25145v1.

### `rows(path)`

Read the released UTF-8 tables without modifying the author checkout.

### `ramsey_counts(benchmarks, three)`

Pool manual labels, requiring all 20 distinct responses at every checkpoint.

### `podmr_counts(original, three)`

Reconstruct the confusion matrices from individual predictions and measurement labels.

### `main()`

Write the v1 Ramsey and pODMR point estimates to a file or standard output.

## [birnbaum_blockade.py](scripts/birnbaum_blockade.py)

Birnbaum et al. (2005) — Cs F=4→5, two cavity modes and fixed-detuning g².

### `dipoles()`

Atomic basis g[-4:4], e[-5:5], with unit cycling matrix element (SI Eq. 1).

### `operators(cutoff, caps=None)`

Project onto n = n_z + n_y + excited <= cutoff, retaining both polarizations.

### `operators.restrict(*ops)`



### `levels(ops, excitation)`



### `stationary(ops, x, g, kappa, gamma, split=0.0, trap=0.0)`

Solve the trace-constrained master equation in the probe frame (MHz).

### `write_csv(path, rows)`



### `spectrum(dest)`



### `valid(row)`



### `fixed_points(dest, figures)`



### `differences(rows, key, tol)`



### `scan(dest, figure)`



### `plot(path, rows)`



### `run(pdf, output)`



## [braunstein_kimble.py](scripts/braunstein_kimble.py)

Braunstein 与 Kimble (1998) 图 2。用光子数基和高斯传态通道独立求解奇猫态。

### `noise(r, efficiency=EFF)`

按式 (1)、(5) 和 Bob 的位移增益传播真空涨落，返回 x,p 协方差。

### `cat(cutoff, sign=-1)`

式 (10) 取相对相位 π，正号只用于对照偶猫态。

### `channel(grid, wigner, covariance)`

按实际协方差作零延拓线性卷积，保留截断产生的归一化误差。

### `simulate(cutoff, extent, step)`

直接计算输入、两种输出和纯态重叠，不使用原图或保真度公式。

### `width(r, efficiency=EFF)`

式 (8) 的复位移噪声强度，每个实分量方差为其一半。

### `displacement_fidelity(s, order=64)`

式 (11) 在两轴用 Gauss–Hermite 积分，直接累加四个相干态矩阵元。

### `closed_fidelity(s)`

式 (12) 在奇猫态上的取值。

### `analytic(x, p, s, sign=-1)`

对两个相干峰与干涉项分别做式 (8) 的高斯积分。

### `extract(pdf)`

从固定版本的图 2 位图中分离连通网面，按列读取上缘和下缘。

### `projection(grid, field)`

把 x、p、W 的三个轴向量投到图上。对每列用 p 参数化，求可见包络。

### `distances(reference, simulation)`

逐列到另一条轮廓最近点的距离，分别保留两个方向。

### `segment_max(source, target)`

补查相邻像素列之间的空隙。计算源点到整条折线的最大距离，不改主判据。

### `outline_stats(reference, simulation, label, writer)`

保留上下轮廓双向距离，按各自的分位数和最大值判断。

### `diagnostics(grid, fields, scores)`

单独改变相位、损耗、效率定义、噪声宽度或显示纵幅。均不参与判定。

### `plot(dest, grid, fields, ref, sim, display)`

绘制归一化分布和透视轮廓，把额外的纵幅试验单列。

### `run(pdf, output)`

对照原文保真度和图 2，诊断方案独立保存。

## [cirac_loss.py](scripts/cirac_loss.py)

Cirac 等 (1997) 图 3 的级联腔传态。积分复振幅和三条独立损耗通道。

### `sha(path)`



### `read_figure(source)`

按线型对应图注，避免将点划线、虚线按源文件的先后顺序错配。

### `coordinates(paths)`



### `evolution(s, state, x, c, coupling='printed')`

x=κ′/κ，c=Δ/(Δ+iΓ/2)。激光相位和 Raman 失谐固定在无损设定。

### `propagate(x, gamma, window=40.0, coupling='printed')`

各损耗条件独立演化，共用一组自适应时间步。

### `propagate.rhs(s, flat)`



### `observables(y)`



### `simulate(paths)`



### `plot(rows, dest)`



## [cirac_transfer.py](scripts/cirac_transfer.py)

Cirac 等 (1997) 图 2。由暗态设计脉冲，在两腔完整单激发空间前向传播。

### `initial_values(g=1.0)`

比较印刷式 (18) 与式 (13)、(14) 的联立解。g 为 g₁(0)/κ。

### `pulse(s)`

式 (16)、(17) 的实解。正时间取常数，负时间保留过零后的符号。

### `evolution(s, state, magnitude=False, detuning=0.0)`

式 (8) 的四个振幅和出射概率。残余频移只用于诊断。

### `propagate(window, magnitude=False, detuning=0.0)`

在脉冲拼接点分段，返回任意有序时点上的未归一化振幅和泄漏。

### `propagate.sample(times)`



### `observables(y)`



### `read_plot(path)`

只读指定源包的矢量坐标。各段按相反顺序存储，接缝坐标有微小舍入差。

### `vertical_gaps(x, y, target_x, target_y)`

在每个 x 的 ±DX 内求到目标折线的最小纵差，包含区间端点及内部极值。

### `compare(reference, times, values, exact)`

同刻误差与双向线形差分开算，裁剪到原线段覆盖的时间范围。

### `half_model(s, detuning)`

只改式 (17) 的原子频移，再用对称性和归一化补齐。只供事后诊断。

### `endpoint(state)`



### `check_transfer(times, model)`

物理条件在正式窗口检查，另用同一时刻的长窗口结果判断截断误差。

### `draw(path, t, curves, ref, differences, alt)`



### `draw.label(zh, en)`



### `run(source, output)`



## [compare_jaworowski_arrays.py](scripts/compare_jaworowski_arrays.py)

Compare independently generated arrays against the data used to draw arXiv:2504.17014v2.

### `fresh_file(run, ref, priority=())`



### `table(path, fields)`



### `stats(a, b)`



### `plotted(script, cwd)`



### `plotted.collect(file, **kwargs)`



### `compare_curves(clean, run, out)`



### `compare_grids(clean, run, out)`



### `drive(path)`



### `peaks(clean, run, out)`



### `fig2b(clean, run, out)`



## [compare_measurement_fixed.py](scripts/compare_measurement_fixed.py)

Evaluate Wu's U=0 analytic direction in an existing Nie PPO environment.

Reuse the saved PPO tests; no training or test-based parameter selection. The
three scales were used in the earlier fixed-feedback run. The primary comparison
shares PPO's executed action bounds; unbounded feedback is a separate sensitivity
calculation. Both retain PPO's alpha=0 first measurement and PRNG split order.

### `fixed_action(theta, obs, bounded)`

Wu orders theta=(alpha[4], beta[2]); PPO executes (record*beta, alpha).

### `fixed_rollout(model, theta, key, count, bounded=True)`

Same reset, measurement, unitary and reward calls as PPO.rollout.

### `fixed_rollout.advance(carry, t)`



### `summarize(arrays)`



### `main()`



## [compare_measurement_paper.py](scripts/compare_measurement_paper.py)

Compare completed measurement-feedback runs with saved CPL figure readouts.

Reads existing trajectories only. A running/partial run is rejected before any
output, since its evaluation.npz can still contain the 20-update timing run.
Fixed references reuse the already verified prefixes; no samples are added.

### `read_json(path)`



### `source(path)`



### `read_arrays(path, steps, count)`



### `summarize(arrays)`



### `fidelity_distribution(values, paper_fidelity)`

Describe all final samples; thresholds never select the reported score.

### `completed_run(root)`



### `fixed_reference(path, settings)`



### `save_plot(output, paper, physical, arrays, fixed)`



### `compare(root, paper_path, output, previous=None, fixed_path=None)`



### `main()`



## [compare_mot_fig5a.py](scripts/compare_mot_fig5a.py)

Compare the published Fig. 5a drift input and sample its plotted reward traces.

### `sample(path, x)`



### `compare_input(pdf, out)`



### `compare_action_range(data, out)`



## [diagnose_ghz_exact_measurement.py](scripts/diagnose_ghz_exact_measurement.py)

Bounded GHZ recovery after replacing S4/S5 by the finite-step S3 instrument.

Reuse the failed final policy and archived S4/S5 continuations. Train only two
200-update Born-exact continuations, retaining the terminal single-shot reward.
All policies are evaluated in both environments on the same two preset seeds.
This local adaptation study does not replace the original paper reproduction.

### `digest(path)`



### `change(a, b)`



### `main()`



## [diagnose_ghz_exploration.py](scripts/diagnose_ghz_exploration.py)

Bounded exploration recovery from the archived Born-exact GHZ4 policy.

Only beta's Gaussian standard-deviation floor changes. Original reward and
physics remain fixed. Cross-evaluate frozen and trained weights with both
sampling rules to separate added noise from learning. This is a local
continuation study, not a from-scratch or full-budget paper reproduction.

### `digest(path)`



### `change(left, right)`



### `main()`



## [diagnose_ghz_stagnation.py](scripts/diagnose_ghz_stagnation.py)

Bounded GHZ4 stagnation study; never replaces the paper reproduction.

Replay archived controls, decompose terminal reward variance, and optionally
compare short continuations with single-shot versus conditional-mean rewards.
The latter uses simulator state for a diagnostic reward, not an experimental
method. Both continuations reset Adam and its schedule, retaining final weights.

### `class ExpectedRewardModel(FeedbackModel)`



### `ExpectedRewardModel.terminal_reward(self, psi, key)`



### `write_json(path, value)`



### `reward_moments(model, psi)`

Exact conditional moments of S10, summing groups and Born outcomes.

### `replay_function(model, seed, count)`



### `replay_function.replay(actions)`



### `replay_function.replay.advance(carry, item)`



### `state_summary(model, psi, trajectory)`



### `policy_outputs(trainer, params, seed, count)`



### `policy_outputs.collect(params)`



### `main()`



## [diagnose_measurement_policy.py](scripts/diagnose_measurement_policy.py)

Paired sampled/mean-action evaluation of an existing final checkpoint.

This does not train, select a model, or replace the run's primary evaluation.
Both modes reuse the original initial-state and Wiener random numbers. The
mean-action mode is a local sensitivity check, not a confirmed author setting.

### `summarize(evaluation, mask)`



### `main()`



## [fujii_capacity_sweep.py](scripts/fujii_capacity_sweep.py)

Fig. 5 right: total capacity vs input interval for V=10 at five coupling strengths.

### `reference(pdf, coupling)`



### `simulate(coupling)`



### `compare(trials, paper, omit_zero=False)`



### `plot(result, output)`



## [fujii_fig5_compare.py](scripts/fujii_fig5_compare.py)

Read Fig. 5 left from the v2 PDF, then compare with independently simulated trials.

### `coords(segment)`



### `reference(svg, task)`



### `compare(pdf, trials_file)`



### `plot(result, output)`



## [fujii_fig5_pc_diagnosis.py](scripts/fujii_fig5_pc_diagnosis.py)

Replay parity targets and inspect Fig. 5b left using the archived 20 trials.

### `replay_labels(run)`



### `read_paired(run, path)`



### `diagnose(folder)`



## [fujii_middle.py](scripts/fujii_middle.py)

Fujii & Nakajima, Fig. 5 middle. Simulate all heatmap knots at J/Δ = 1.

### `scores(readings, output)`



### `simulate()`



## [fujii_middle_compare.py](scripts/fujii_middle_compare.py)

Compare 20 simulated reservoirs against the archived Fig. 5 middle readings.

### `compare(trials, paper)`



### `plot(metrics, path)`



## [fujii_middle_reference.py](scripts/fujii_middle_reference.py)

Recover Fig. 5 middle heatmap knots from vector colours, independently check contours.

### `palette(t)`

Smooth colourbar model in 8-bit RGB (before quantisation).

### `rgb(s)`



### `basis(n)`

Interpolate n+1 knots onto 10 subcell centres per interval.

### `recover(cells)`



### `read_panel(page, task)`



### `extract(pdf)`



## [fujii_reservoir_capacity.py](scripts/fujii_reservoir_capacity.py)

Independent simulation of Fujii & Nakajima, arXiv:1602.08159v2, Fig. 5 left.

### `hamiltonian(rng, count_both_orders, coupling_scale=1.0)`



### `features(matrix, bits, discard, left_endpoints, tau=1.0, nodes=50)`

Propagate the four retained spins and evaluate five nonprojective readouts.

### `direct_check(matrix, left_endpoints, tau=1.0, nodes=50)`



### `targets(bits, delays=DELAYS)`



### `test_r2(features_2d, target)`



### `capacities(features_2d, target)`



### `simulate(number, left_endpoints, count_both_orders)`



## [jaworowski_lattices.py](scripts/jaworowski_lattices.py)

Near-field Bloch bands for section II.2 of arXiv:2504.17014v2.

Use the circular-polarization matrix elements and finite cell sums in Zenodo
17209638/other_lattices, in energy units Gamma0/(k d)**3. The hopping terms
are shared by every B0 and V0. Evaluate the whole momentum grid in one batch.

### `bloch_hopping(lattice, atoms, extent)`



### `bands(hamiltonian)`



### `bands.adjacent(gap)`



### `main()`



## [jaworowski_phase_maps.py](scripts/jaworowski_phase_maps.py)

Exact sector Hamiltonians for the full grids of Figs. 13/14 and spectrum 3a.

Run with PYTHONPATH pointing to the three shared modules in the author's archive.
The angular basis, dipolar couplings and Laughlin polynomials are the author's.

### `positions(size, d)`



### `particle_matrix(pos, d, dissipative=False)`



### `class Sector()`

Construct P†HP using one representative per rotational orbit.

### `Sector.__init__(self, basis, mom, l)`



### `Sector.matrix(self, h)`



### `Sector.unfold(self, vec)`



### `get_basis(n, nsite)`



### `orbitals(sectors, base, pot, v)`



### `projected(orbitals, sector, occupation, q, prefactors, vec)`



### `save_map(out, name, grid, ds, vs)`



### `check_zero_trap(out, size, spbasis, sp, sptrap, target, model, cutoff)`



### `main()`



## [k_agents_synthetic.py](scripts/k_agents_synthetic.py)

Capture the paper's synthetic inputs and original inspection request templates.

No model is called. Pending-response references are dependency markers, never
predictions. Run each task/label in a fresh process, as in the upstream CLI.

### `write_json(path, value)`



### `sha256(data)`



### `main()`



### `generate_group(output, task, label, samples)`



### `generate_group.forbid_model(*_args, **_kwargs)`



### `generate_group.capture_visual(agent, exp)`



### `generate_group.capture_chat(chat, *positional, **options)`



### `generate_group.capture_partial(exp, inspection_method='full', ignore_cache=False)`



### `generate_group.capture_experiment(exp)`



## [measurement_bayes.py](scripts/measurement_bayes.py)

Wu et al., arXiv:2212.02336v2: Bayesian fixed measurement/feedback.

Reuses the existing finite-step BHM propagation and BayesianOptimization 2.0.4.
MATLAB settings and initial-state distribution are unpublished: EI with a noisy
Matern GP and uniform Fock starts are explicit local choices, not author code.
Every candidate uses fresh trajectories; only training energy selects theta.

### `atomic_json(path, value)`



### `new_search(seed)`

Use the installed optimizer, with all non-published settings made explicit.

### `next_candidate(search, index, initial_points)`



### `summarize(arrays)`



### `run(args)`



### `main()`



## [measurement_feedback.py](scripts/measurement_feedback.py)

Finite-step measurement/feedback model from Nie et al., CPL 43, 110602.

The default preserves supplementary S4/S5 (Gaussian innovation approximation).
The optional born_exact rule samples the finite-strength S3 Born distribution.
State is never an observation.
Unspecified boundary/initial mixture conventions are explicit configuration.

### `class Config()`



### `Config.steps(self)`



### `kron_all(matrices)`



### `bhm_operators(particles=4, sites=4, interaction=3.0, periodic=False)`

Number-conserving Bose–Hubbard matrices shared with the Wu baseline.

### `model_arrays(config)`

Build fixed matrices independently of the batched JAX propagation.

### `class FeedbackModel()`



### `FeedbackModel.__init__(self, config)`



### `FeedbackModel.measure(self, psi, alpha, key)`

Sample a record and apply its normalized diagonal Kraus operator.

born_exact samples p(r) = sum_j |psi_j|^2 N(c_j, 1/(8 gamma dt)).
The sampled mixture index is only an auxiliary random variable: it
neither projects the state nor enters the controller observation.
Keeping the original key for Gaussian noise preserves the legacy
stream; fold_in supplies the extra independent mixture draw.

### `FeedbackModel.reset(self, key, count)`



### `FeedbackModel.unitary(self, psi, beta)`



### `FeedbackModel.score(self, psi)`



### `FeedbackModel.terminal_reward(self, psi, key)`

One group and ONE projective outcome per trajectory, S10.

### `FeedbackModel.step(self, psi, action, key, terminal)`



## [measurement_fixed_feedback.py](scripts/measurement_fixed_feedback.py)

Wu et al. (arXiv:2212.02336v2), analytic fixed-feedback reference.

Reuses the BHM operators used by measurement-feedback PPO. Computes both the
ordinary K eigenvector described in the paper and the generalized eigenproblem
actually minimizing <L†L>/Tr(L†L). Propagation follows Eqs. (2)-(4), with Gaussian
innovations, not exact finite-strength Kraus outcome sampling. Initial-state
sampling and coefficient scale are unspecified by the paper and explicit here.

### `coefficients(basis, feedback, target, strength)`



### `analytic_reference(basis, feedback, target, strength, interaction)`

Paper K-eigenvector reference; fix the stated beta1=0 degeneracy at U=0.

### `propagate(basis, hamiltonian, feedback, target, theta, *, count, seed, dt, strength, steps)`



### `main()`



## [measurement_ppo.py](scripts/measurement_ppo.py)

Recurrent continuous-action PPO, adapted from PureJaxRL (Apache-2.0).

Sequence minibatching, GAE and clipped losses follow ppo_rnn.py, commit
31756b197773a52db763fdbe6d635e4b46522a73. Physics and architecture settings
are from Nie et al.; choices not specified there are listed in the comparison.
Each rollout is one complete episode, so recurrent carries start at zero.

### `class PPOConfig()`



### `class ScannedGRU(nn.Module)`



### `ScannedGRU.__call__(self, carry, inputs)`



### `class ActorCritic(nn.Module)`



### `ActorCritic.__call__(self, hidden, observations)`



### `log_probability(raw, mean, log_std, rule)`



### `physical_action(raw, rule)`



### `generalized_advantage(rewards, values, config)`

Complete finite trajectories: the value beyond the terminal step is 0.

### `generalized_advantage.backward(carry, inputs)`



### `class PPO()`



### `PPO.__init__(self, model, config)`



### `PPO.initialize(self, key)`



### `PPO.initialize.schedule(count)`



### `PPO.rollout(self, params, key, count, zero=False, deterministic=False)`



### `PPO.rollout.advance(carry, t)`



### `PPO._update(self, state, key)`



### `PPO._update.loss(params, batch)`



### `PPO._update.epoch(carry, _)`



### `PPO._update.epoch.split(x)`



### `PPO._update.epoch.minibatch(state, batch)`



### `PPO._evaluate(self, params, key, count=1000, zero=False, deterministic=False)`



## [moon_autodot_run.py](scripts/moon_autodot_run.py)

Run the author's Moon AutoDot tuning loop on the mock (simulated) device.

Reproduction scope: the refactored AutoDot v1.0.1 Playground pipeline —
Brownian sampling, conditional GPR/GPC models, pruning and the staged
investigation on the author's mock 3D device. The demo returns plunger-gate
coordinates at each investigation stage. The archive supports stage counts,
while Table 1 success counts require labelled two-dimensional current maps.

Author code is not modified: dependency shims and config overrides live here.

### `write_json(path, value)`



### `highres_metrics(extra_measurements)`

Count final-stage entries and the two-dimensional maps saved there.

### `main()`



### `main._predict_probs_compat(points, gpc_list)`



### `main._select_point_compat(hypersurface, selection_model, origin, boundary_points, vols_pinchoff, directions, gpr_in_use=True, gpc_in_use=True)`



## [mot.py](scripts/mot.py)

PyTorch compatibility port of MPI-IS/RL-coach-for-MOT.

Source f2ba16c5e97fbd3dad724815a82908116dfba8bf (Apache-2.0).
The environment, training code and model data match the 1.0 tag at 087b10d.
The original LUT and Keras image weights are loaded, never refitted. See
COLD_ATOM_COMPARISON.md for release/paper differences and numerical scope.

### `class ImageGenerator(nn.Module)`

Keras NHWC generator, with HWIO kernels converted to PyTorch OIHW.

### `ImageGenerator.__init__(self, filename)`



### `ImageGenerator.forward(self, x)`



### `class MOT()`

Author's LUT model; offsets are hidden from the policy observation.

### `MOT.__init__(self, data_dir, generator, seed=0)`



### `MOT.reset(self, evalshot_idx=1)`



### `MOT.temperature(self, det)`



### `MOT.observe(self)`



### `MOT.step(self, raw_action)`



### `class Network(nn.Module)`

Independent image/measurement embedders, in Coach alphabetical order.

### `Network.__init__(self, critic=False)`



### `Network.forward(self, images, measurements, action=None)`



### `class DDPG()`

Coach update ordering, mean-Q actor gradient, and TF1 Adam epsilon.

### `DDPG.__init__(self)`



### `DDPG.update(self, batch)`



### `DDPG.state_dict(self)`



### `DDPG.load_state_dict(self, state)`



### `class Replay()`

Append-only episodes, sampling the last 1M completed transitions.

Single uint8 frames cost 65 kB/episode. Four-frame observations are rebuilt
without crossing reset boundaries. Files preserve old frames so a checkpoint
can safely overwrite a partially written tail after interruption.

### `Replay.__init__(self, path, max_episodes, completed=0)`



### `Replay.add(self, frames, measurements, actions, rewards)`



### `Replay.sample(self, rng, size=64)`



### `Replay.flush(self)`



## [mot_replay_storage.py](scripts/mot_replay_storage.py)

Lossless episode storage for MOT replay; sampling remains in mot.Replay.

SQLite stores one zlib-compressed uint8 episode per row. This changes disk I/O,
not image quantization, replay capacity, or the random sequence. The migration
keeps a byte-identical gzip archive of the original NPY before reclaiming it.

### `class CompressedFrames()`



### `CompressedFrames.__init__(self, path, shape)`



### `CompressedFrames.__setitem__(self, episode, frames)`



### `CompressedFrames.episodes(self, indices)`



### `CompressedFrames.flush(self)`



### `CompressedFrames.close(self)`



### `migrate(path, completed)`

Explicit, one-time conversion while the learner is stopped.

## [optimization.py](scripts/optimization.py)

六种现成优化器的适配层与统一函数调用预算。

输入为 [-3,3]^dimension 无量纲向量，目标越小越好；初始化也占预算。
只比较合成函数接入行为，不把此排名解释为冷原子实验结果。

### `run_bayesian_ei(objective, seed)`

用 bayes_opt 的 EI 与 sklearn GP 最小化目标，返回值保存在 objective.trace。

每次观测重建后验，每 25 次才重新拟合核超参数；继承上次拟合的核。
normalize_y 防止原子数尺度导致数值失衡。alpha 是归一化目标上的固定
数值 nugget，不使用真实噪声值或 noiseless oracle，也不声称实现 NEI。

### `class BudgetExhausted(Exception)`

已耗尽目标函数调用预算；适配器正常结束搜索的显式信号。

### `class Objective()`

带调用预算与最优值轨迹的无噪声合成目标，供六种优化器共用。

### `Objective.__init__(self, name, budget=64, dimension=10)`

选择函数名、调用预算及向量维数；默认 64 次、10 维，边界固定为 [-3,3]。

### `Objective.value(self, x)`

计算 Rosenbrock 或 Rastrigin 标量损失，不占预算；仅供数值核对。

### `Objective.__call__(self, x)`

计一次目标调用，校验维数/有限性/边界并保存最优值轨迹；预算已满时抛错。

### `run(method, objective, seed, *, initial_mean=None, sigma0=1.0)`

按方法名调用 SciPy、CMA、PySwarms 或 bayes_opt；所有初始化调用计入同一预算。

统一最小化，BayesianOptimization 内部最大化故取负。seed 固定各库 RNG；
调用方处理 BudgetExhausted；批量方法按 8 个候选一组，最后一批可中断。
CMA 可从已保存的 initial_mean 起步，并指定 sigma0；已记入 trace 的初值占预算。
bayesian 保留原库默认策略；bayesian_ei 使用上方显式 EI 计算配置。

## [optimizer_benchmark.py](scripts/optimizer_benchmark.py)

冷原子优化器的独立合成对照：带噪目标与事后无噪声评分。

arXiv:2312.13397v1 §4 使用真实 Rb molasses。本模块只提供本地三高斯峰
景观，不模拟原子动力学或附录 A 的物理参数。六类算法均复用 optimization。

### `class AtomNumberObjective()`

在 [-3,3]^d 最小化负观测值；noise 是相对 scale 的加性噪声标准差。

N(x)/scale = 0.15 + Σ strength[k] exp(-Σ ((x-c[k])/width[k])²)。
该参数化、峰数、宽度与噪声档均为本地选择，非实验拟合。景观与噪声
使用独立随机流；同 seed 在不同方法、噪声档共享景观和标准噪声序列。

### `AtomNumberObjective.__init__(self, seed, dimension=10, budget=400, noise=0.02, scale=600000000.0)`



### `AtomNumberObjective.value(self, x)`

返回无噪声 N(x)，仅用于事后评分，不计入搜索预算。

### `AtomNumberObjective.upper_bound(self)`

各峰分别达到峰顶时的严格包络上界，并非可同时达到的最优值。

### `AtomNumberObjective.__call__(self, x)`

计一次带噪观测并保存向量、损失与真值；算法仅收到负观测值。

### `score_trace(objective)`

事后评分：推荐点是截至当前的最佳观测点；真值不影响点的选择。

返回推荐点、两条逐调用曲线和最终得分；除以 scale 后为无量纲。
真值曲线可以下降，不能把它处理成 oracle 的 best-so-far 曲线。

## [peters_differentiator_search_compare.py](scripts/peters_differentiator_search_compare.py)

Compare from-scratch classical controller searches and held-out tests to revised Fig. 4.

### `read_json(path)`



### `check_candidates(stages, repeat, controller)`



### `search_result(folder, repeat, noise_model, controller)`



### `test_result(directory, reference, policies, expected_seeds, noise_model)`



### `compare_hot_curve(output, groups, controller)`



### `particle_evaluations(source, output, previous, scenario, frozen, selected, seeds, noise_model)`



### `main()`



## [peters_differentiator_selection.py](scripts/peters_differentiator_selection.py)

Rescore the four published differentiator finalists per condition of revised Fig. 4.

### `compare_test(policy, archive, previous, seeds)`

Read held-out results only after matching the selected candidate to the policy.

### `readout_diagnostic(parameters)`

Re-encode the same seven observed windows with each panel's calibration.

### `main()`



## [peters_fig3_compare.py](scripts/peters_fig3_compare.py)

Compare the revised Fig. 3 sweeps and archived-policy outputs to the authors' source data.

### `read_sweep(path, axis)`



### `compare_sweeps(source, local)`



### `compare_policies(source, local)`



### `main()`



## [peters_fig3_independent.py](scripts/peters_fig3_independent.py)

Replay frozen policies on recorded histories. Pass author checkout and a fresh output directory.

### `evaluate(checkpoint)`



### `evaluate.layer(inputs, key)`



### `summarize(arrays)`



## [peters_particle_search.py](scripts/peters_particle_search.py)

Run the author's particle search, journaling its eight-episode tasks between stage writes.

### `class CheckpointPool()`



### `CheckpointPool.__init__(self, pool, connection, stage)`



### `CheckpointPool.map(self, run_chunk, tasks)`



### `main()`



## [peters_sac.py](scripts/peters_sac.py)

Run Peters Fig. 4 with the published SAC trainer and evaluate each seed's best actor.

Use the interpreter with the author's requirements.txt. Provide the unmodified author
checkout as --source. Outputs, including all SB3 checkpoints, stay under --output.

### `train_and_test(args, policy)`



### `main()`



## [peters_sac_compare.py](scripts/peters_sac_compare.py)

Compare newly trained SAC policies with the Peters revised Fig. 4 source data.

### `read_json(path)`



### `write_atomic(path, content)`



### `metric_array(records, metric)`



### `compare_bar(author, local, metric, reference)`



### `compare_curve(author, local)`



### `compare_curve.pooled_curves(records)`



### `load_seed(policy, output, archive, paper_weights, seeds, noise)`



### `report(result, published)`



### `plot_curves(curves, output)`



### `main()`



### `compare(args)`



## [peters_transmission_calibration.py](scripts/peters_transmission_calibration.py)

Recalculate Peters et al., arXiv:2606.30765v1 Fig. 6, at the plotted transverse slice.

### `load_generator(path)`



### `read_printed_curves(pdf)`

Use the labelled major grid lines in v1 p.10, in the blue paths' coordinates.

### `read_printed_curves.vertices(path)`



### `thermal_curve(module, temperatures)`



### `infer(x, y, observed, se, *, thermal=False)`



### `compare(x, simulated, reference, pdf_points, estimate, printed)`



### `plot(panels, destination)`



### `main()`



### `main.write(name, data)`



## [plot_measurement_feedback.py](scripts/plot_measurement_feedback.py)

Plot saved final-policy and local-reference energies; no new sampling.

### `plot_comparison(output, physical, saved, fixed, ground)`

Plot all preset scales; bands describe trajectories, not uncertainty of means.

### `main()`



## [plot_optimizer_benchmark.py](scripts/plot_optimizer_benchmark.py)

从归档指标绘制推荐点的无噪声得分曲线；不重跑搜索、不拟合数据。

### `main()`

读取 metrics.json，输出同名 PNG/PDF；曲线为重复均值而非最优 oracle。

## [qudit_snap.py](scripts/qudit_snap.py)

SNAP label optimization for arXiv:2506.03323v1, Eqs. (1)--(4).

Uses the published 5 x 3 Hilbert space, 32 quadratic spline coefficients,
290 ns duration and SciPy L-BFGS-B with JAX derivatives. Unpublished knots,
initial guesses, units and fidelity convention remain explicit local choices.
Photon number is conserved: five 3 x 3 propagators are the exact 15D model.

### `class Config()`



### `hermitian_step(phase_matrix)`

exp(-i A) for Hermitian A, with a degeneracy-safe first derivative.

The spectral divided difference is -i exp[-i(a+b)/2] sinc[(a-b)/2].
It remains finite at equal eigenvalues; differentiating eigenvectors
directly would introduce a singular 1/(a-b) at the zero-drive blocks.
This changes only matrix-exponential evaluation, not the Hamiltonian.

### `_hermitian_step_jvp(primals, tangents)`



### `spline_basis(segments, duration=0.29)`

Local open, uniform clamped quadratic knots; no endpoint-zero constraint.

### `operators(config)`

Units are rad/us after applying the explicitly selected frequency factor.

### `make_propagator(config)`

Midpoint exponentials, chronological scan; no projection until the end.

### `make_propagator.propagate(theta)`



### `make_propagator.propagate.step(u, pulse)`



### `metrics_from_blocks(blocks, alpha, target_photon)`

Keep ancilla leakage: never renormalize the projected cavity operator.

### `initial_guess(alpha, config)`

Local two selective pi rotations compressed to T, then spline-fitted.

A=pi/T gives a pi Bloch rotation over T/2 for H=A sigma_x. The second
drive phase alpha-pi produces the desired ground-state geometric phase.
This is an explicitly reconstructed guess, not an author pulse file.

### `save_json(path, data)`



### `main()`



### `main.loss(theta, alpha)`



## [qudit_snap_distill.py](scripts/qudit_snap_distill.py)

SNAP knowledge distillation from the trained MoE teacher to MLP students.

Reconstructs Sec. 2.2.4 of arXiv:2506.03323v1: sample 10,000 linearly spaced
angles from the teacher, train an MLP on those coefficients, and compare with
an MLP of the same size trained on the original smoothed labels. Both use the
same 50-epoch MSE budget; physical fine-tuning is not included in either arm.

### `train(widths, x, y, dev_x, dev_y, seed, epochs, batch)`

MSE training with the paper's decaying schedule; select on development loss.

### `train.objective(p, xb, yb)`



### `train.step(p, s, xb, yb)`



### `evaluation(model, params, center, scale, angles, config)`



### `main()`



## [qudit_snap_learning.py](scripts/qudit_snap_learning.py)

SNAP angle-to-pulse learning using the physical model in qudit_snap.py.

Reconstructs Sec. 2.2 of arXiv:2506.03323v1: filtered optimal-control labels,
angular smoothing, MLP / soft MoE / hard MR, MSE pretraining, then physical
infidelity fine-tuning. Unpublished architectures and sampling schedules are
explicit local choices; neither the default data size nor network names claim
to reproduce the paper's architecture search. All test angles are held out.

### `class Regressor(nn.Module)`



### `Regressor.__call__(self, x)`



### `hard_regions(angles_pi)`

Published MR boundaries; not refitted to this regenerated data set.

### `class PulseNetwork(nn.Module)`



### `PulseNetwork.__call__(self, x)`



### `smooth_labels(angles, coefficients, width=np.pi / 100, sample_count=0)`

Average a 1.8 degree full-width window, truncated at +/- pi.

The historical default uses angular width for reduced data sets. For the
published 50-sample average, pass sample_count=50: average indices i-25
through i+24 after filtering, truncating at endpoints. The paper does not
specify even-window centering or boundary padding; these are local choices.
No periodic wrap assumes equal optimizer branches at -pi and pi.

### `sampling_weights(errors, round_index, rounds)`

Local linear mixture: error-proportional first, uniform in last round.

### `atomic_pickle(path, data)`



### `atomic_npz(path, **data)`



### `physical_functions(config)`



### `physical_functions.loss(theta, alpha)`



### `generate_labels(args, config, emit)`



### `evaluate_coefficients(theta, angles, config)`

Sequential batch map avoids retaining reverse-mode histories at test.

### `evaluate_coefficients.evaluate_one(t, a)`



### `train_model(kind, args, config, data, emit)`



### `train_model.save()`



### `train_model.mse_step(p, state, xb, yb)`



### `train_model.mse_step.objective(pp)`



### `train_model.physical_single(p, angle)`



### `train_model.fine_step(p, state, angles)`



### `train_model.fine_step.accumulate(carry, angle)`



### `main()`



### `main.emit(row)`



## [qudit_snap_search.py](scripts/qudit_snap_search.py)

Reduced SNAP MLP architecture search on the 10,000-label data set.

The paper searches 100 random MLP configurations and fine-tunes 11 Pareto
points. This local run trains a smaller generated set with the same 50-epoch
MSE budget and reports the supervised physical metrics; it does not claim the
paper's architecture distribution or its 10-round fine-tuning.

### `configurations(count, seed)`

Depths 1-3 and log-spaced widths; duplicates removed, then filled.

### `main()`



## [qudit_snap_search_finetune.py](scripts/qudit_snap_search_finetune.py)

Fine-tune selected SNAP MLP configurations from the reduced architecture search.

Select widths by development MSE, retrain with the same seeds, and apply ten
rounds of physical fine-tuning. Historical test angles are reported separately
from fresh fixed-seed angles that never select widths, epochs, or rounds.

### `select_records(records, count)`

Choose configurations using development MSE only, never test physics.

### `fine_tune(model, params, center, scale, config, seed, rounds, batches, pool_size)`



### `fine_tune.physical_single(p, angle)`



### `fine_tune.fine_step(p, state, angles)`



### `main()`



## [read_birnbaum_figures.py](scripts/read_birnbaum_figures.py)

Read the solid red yz curves from the 2005 Nature supplement with Poppler.

### `curves(pdf, page)`



### `interpolate(series, x)`



## [read_mot_fig4b.py](scripts/read_mot_fig4b.py)

Read Fig. 4b (simulation) from the published PDF, page 6. Requires pdftocairo.

### `contour(path)`

Expand the colored stroke outlines (absolute moveto, lineto, cubic).

### `midpoint(points, x)`



### `read_curve(points)`



### `units(y)`



### `extract(pdf, output)`



## [recompute_spin_rabi.py](scripts/recompute_spin_rabi.py)

Replay the reviewed author Rabi Notebook, using a temporary database copy.

No instrument initialization, training, new measurements, or model service calls.
The author Notebook cells 1–2 run unchanged; supplementary plots/axes are separate.

### `sha256(path)`



### `write_json(path, value)`



### `main()`



## [recompute_spin_summary.py](scripts/recompute_spin_summary.py)

Replay fixed author Rabi fits and archived stage times; no device operations.

Use only allowlisted pickle types and a disposable QCoDeS database copy.
Notebook order, smoothing and the two explicit chevron alternatives are fixed.

### `class Candidate()`

Inert container; never import the author's device pipeline classes.

### `class StateReader(pickle.Unpickler)`



### `StateReader.__init__(self, stream, timing_only=False)`



### `StateReader.find_class(self, module, name)`



### `digest(path, algorithm='sha256')`



### `clean(value)`



### `write_json(path, value)`



### `main()`



## [robust_composite.py](scripts/robust_composite.py)

Local two-level composite baseline for PRApplied 26, 034070, Appendix E3.

The paper gives neither the optimized pulses nor the search bounds/budget.
Equal durations, amplitude bound, DE settings and seeds below are LOCAL choices.
This does not reproduce Fig. 16 or the calibrated three-level DRAG comparison.

### `product(b, a)`

Quaternion of U_b @ U_a, without conjugating complex-step arguments.

### `coefficients(parameters, delta)`

Exact equal-segment propagation, including the two frame rotations.

parameters: [..., 2*n] with n amplitudes followed by n phases.
delta: [K]. Return [..., K, 4] in the paper's interaction frame.
H_rot=(I sigma_x + Q sigma_y - delta sigma_z)/2, T=2*pi.

### `objective(parameters, delta)`



### `gradient(parameters, delta)`



### `quantities(c)`



### `summarize(c, inside)`



### `save_json(path, data)`



### `main()`



## [robust_gate.py](scripts/robust_gate.py)

按arXiv:2505.02054v1重建两能级神经脉冲；原损失与矩形基线单列。

不依赖作者未公开的权重。采用可微分段指数传播，保存全部设置、最后权重、
逐点结果和网格收敛结果。训练配置的本地选择见ROBUST_GATE_COMPARISON.md。

### `class Pulse(nn.Module)`

连续幅相网络，三个隐藏层，θ固定为π/2而非去掉该输入。

### `Pulse.__init__(self)`



### `Pulse.forward(self, t)`



### `product(later, earlier)`

实四元数表示U_later @ U_earlier，保留物理时间顺序。

### `propagate(model, delta, steps=128)`

中点分段驱动，精确指数后用平衡树按序相乘；None表示矩形π/2。

### `quantities(c)`

原训练损失与Appendix D理想过程/双脉冲指标；不作泄漏后归一化。

### `save_json(path, data)`

以临时文件替换结果，便于中断后读取已完成进度。

### `main()`

训练最后一步权重并在固定失谐网格评估；不按测试集选择脉冲。

## [robust_gateset.py](scripts/robust_gateset.py)

Continuous Rx gateset from Phys. Rev. Applied 26, 034070, Appendix A.

The published loss is 2*(1-F) for the UNSQUARED signed trace fidelity F.
Train on theta in [0,pi], detuning in [-.4,.4]; preserve initialization
search, final weights, random state and intermediate losses. Fixed midpoint
training follows the option in Appendix E; dopri5 evaluation uses the
continuous network, with no interpolation of saved pulse samples.

### `class Gateset(nn.Module)`

Three width-20 tanh hidden layers; depth convention is a local choice.

### `Gateset.__init__(self)`



### `Gateset.forward(self, theta, t)`



### `propagate(model, theta, delta, steps=128)`

Chronological SU(2) exponentials. None is a rectangular Rx(theta).

### `adaptive(model, theta, delta, rtol=1e-09, atol=1e-11)`

dopri5 integrates dU/dt=-iHU using the same real SU(2) coordinates.

### `adaptive.rhs(t, c)`



### `target(theta)`



### `loss(c, theta)`



### `samples(n)`



### `evaluate(model, output, training_segments=128)`

Fixed grid independent of training samples; compare both numerical solvers.

### `main()`



### `main.checkpoint(iteration)`



## [robust_grape.py](scripts/robust_grape.py)

Appendix E2 two-level GRAPE/NN comparison (Phys. Rev. Applied 26, 034070).

One representative seed per smoothing weight, without the unspecified qutrit
refinement. This is not the paper's final 20-NN/50-GRAPE ensemble. IQ values
are dimensionless in Omega_2pi units; their initialization and Adam rate are
local choices because neither was located in the published description.

### `class FixedPulse(Gateset)`



### `FixedPulse.forward(self, t)`



### `class ContinuousAdapter()`



### `ContinuousAdapter.__init__(self, pulse)`



### `ContinuousAdapter.__call__(self, theta, t)`



### `reduce_time(q)`

Balanced chronological product; arbitrary leading batch dimensions.

### `grape_propagate(iq, delta)`

Exact piecewise-IQ evolution in the same interaction frame as the NN.

H_rot=(Ix+Qy-delta*z)/2, U=Rz(pi) prod(exp(-i H_rot dt)) Rz(pi).
iq is [models, segments, 2]; delta is [batch]. Both endpoint rotations
are essential: without them a zero drive would incorrectly implement Z.

### `smoothness(iq)`



### `evaluate(iq, pulse, output, segments)`



### `main()`



### `main.checkpoint(iteration)`



## [run_cavity.py](scripts/run_cavity.py)

Run the authors' frozen Fig. 4 policies and baseline controllers, unchanged.

### `main()`

复用作者冻结控制器与环境，各用两个新 seed；另重算随仓数据摘要。

输出回合末轴向能量（微开尔文）与保留标记；作者摘要不是本轮新测量。

## [run_jaworowski_arrays.py](scripts/run_jaworowski_arrays.py)

Run the Zenodo 17209638 solvers in directories containing no reference arrays.

### `jobs()`



### `execute(work, archive, job)`



## [run_measurement_feedback.py](scripts/run_measurement_feedback.py)

Train finite-step measurement-feedback PPO, with exact update-boundary resume.

### `main()`



### `main.elapsed()`



### `main.write_run()`



### `main.checkpoint()`



## [run_mot.py](scripts/run_mot.py)

Run/resume the published MOT DDPG budget; retain every evaluation trajectory.

### `write_json(path, value)`



### `act(actor, frames, measurements)`



### `episode(env, choose, index=1, on_step=None)`



### `evaluation(env, learner, data_dir, generator, episode_id)`



### `run(args)`



### `run.save(status='running')`



## [run_mot_fig4b.py](scripts/run_mot_fig4b.py)

Compare the final release-budget MOT policy with the two Fig. 4b simulation curves.

### `class FixedOffsetMOT(MOT)`

Give both members of a seed pair identical RNG state at reset.

### `FixedOffsetMOT.__init__(self, data, generator, seed, shift)`



### `FixedOffsetMOT.reset(self, evalshot_idx=1)`



### `FixedOffsetMOT.step(self, raw_action)`



### `simulate(checkpoint, data, repeats)`



### `sha256(path)`



### `compare(args)`



## [run_optimizer_benchmark.py](scripts/run_optimizer_benchmark.py)

六类现成优化器的独立带噪模拟；借用 400 次调用、10 次重复的预算尺度。

每个重复共享景观、噪声序列和算法种子。10/18D × 两档本地噪声是扩展扫描，
不等于原文 §4.3（仅 10D）的装置协议。每次运行保存压缩原始轨迹和实际调用数。

### `run_method(method, objective, seed)`

调用共享适配器，仅捕获正常的预算耗尽；数值或边界错误直接暴露。

### `summarize(records)`

在同一维数、噪声和方法内对独立景观重复计算均值及样本标准差。

### `main()`

运行组合、保存每次原始轨迹，再汇总；拒绝覆盖已有结果和轨迹目录。

## [run_optimizers.py](scripts/run_optimizers.py)

Compare existing black-box optimizers under an exact objective-call budget.

These synthetic functions validate adapters, not the cold-atom experiment or
the ranking in arXiv:2312.13397. Replace the objective only after calibration.

### `main()`

运行两种函数×两个 seed×六种算法，检查已用预算与最优值单调性后保存轨迹。

## [run_rydberg.py](scripts/run_rydberg.py)

Reuse Pulser/QuTiP dynamics and SciPy optimization; no replacement physics engine.

### `simulate(area, separation=None, time_us=None)`

返回 Pulser/QuTiP 模拟的布居概率；一原子为 [r,g]，两原子为 [rr,rg,gr,gg]。

area 对应 1 微秒脉冲的幅度（rad/微秒）；separation 单位微米，time_us
单位微秒。None 表示完整脉冲结束；采用无噪声 MockDevice，不是实机门。

### `main()`

核对 990 ns 处解析单原子演化，优化完整脉冲面积并检查两种间距下的阻塞。

### `main.loss(area)`

返回完整脉冲的单原子激发不保真度，并记录 SciPy 的每次真实模拟调用。

## [run_rydberg_control.py](scripts/run_rydberg_control.py)

运行里德堡 IU/TU TRPO 小规模配对对照，保存策略、训练曲线与固定脉冲。

复用 SB3-Contrib 的 TRPO，不重写强化学习算法。默认两种子，每组 128 回合；
只评估最终确定性策略，没有最好检查点选择。每个最终脉冲还用完整 Lindblad
生成元重新传播，报告训练近似的偏差。它是参考实现，不是论文 25,000 epoch 复现。

### `make_model(env, seed, log_std_init=0.0, model_class=TRPO)`

共用 TRPO 设置；可传入保真度保护子类，原入口仍直接使用 TRPO。

### `write_json(path, value)`

保存标准 JSON，拒绝覆盖与非有限数字。

### `rollout(dynamics, mode, action_function, **env_kwargs)`

执行完整 100 段；返回固定脉冲和回合结果，默认仍为零初值及原惩罚。

### `class TrainingHistory(BaseCallback)`

记录每个训练回合；按固定间隔评估当前策略，但不据此挑选策略。

### `TrainingHistory.__init__(self, dynamics, mode, interval, **env_kwargs)`

interval 的单位为环境步，必须与 rollout 长度相容。

### `TrainingHistory.evaluate(self)`

评估确定性均值动作，保存此时步数及已完成更新次数。

### `TrainingHistory._on_rollout_start(self)`

在策略更新完成后的 rollout 起点进行评估，也记录未训练策略。

### `TrainingHistory._on_step(self)`

读取环境终止时的原始奖励与布居，不改变训练数据。

### `plot_results(output, histories, records, fixed_baselines)`

保存可分享的训练曲线与最终脉冲图；坐标明确区分奖励和保真度。

### `main()`

相同物理模型和训练预算下比较 IU/TU；所有种子与失败表现均保留。

## [run_rydberg_correction_cost.py](scripts/run_rydberg_correction_cost.py)

复用已保存的修正脉冲，以相同预算比较缩时与泄漏/占据成本。

参考 RydOpt 的占据积分、按保真度筛选再比较时长，以及 SchusterLab QOC
中途占据正则项；直接调用 pycma，不移植它们不同的哈密顿量和损失权重。
原 0.4 μs 前缀及四能级 Lindblad 模型不变；连接处不投影逻辑空间。

### `shortened_pulse(x, previous, segments, p=Parameters())`

压缩原九参数波形并限制每步变化；为末端幅度归零预留下降时间。

dt 仍为 4 ns，目标幅度仍用 10 段下降。相位按实数区间限速，
不借助 ±π 等价关系跳变；幅度的可达上界保证最后一段恰为零。

### `class CostObjective()`

原 Haar 目标与预先固定权重的代价目标，所有调用含初值均计数。

### `CostObjective.__init__(self, dynamics, states, previous, segments, arm, budget, stream, name)`



### `CostObjective.__call__(self, x)`



### `main()`

两条固定输入 × 三个时长 × 两个目标；完整重算各组选中脉冲。

## [run_rydberg_diagnostics.py](scripts/run_rydberg_diagnostics.py)

定位 IU 零驱动：动作边界、随机执行、中途最佳时刻和两个单因素训练对照。

复用既有模型、完整传播轨迹、环境和 TRPO 配置。最终脉冲统一按原物理惩罚
重算；中途最大分数只作事后诊断，不改变训练奖励，也不代表学到了停止动作。

### `best_prefix(history, dt)`

在已执行的 100 个段末取最高基态分数；不含 t=0，不另优化停止时间。

### `action_trace(model, dynamics)`

保存确定性均值动作以及幅度下界裁剪次数，区分动作裁剪与物理幅度裁剪。

### `stochastic_rollouts(model, dynamics, episodes)`

用同一组动作随机种子比较未训练和已训练策略；保留所有回合，不挑最好脉冲。

### `main()`

沿用原始 128 回合预算，仅分别改变初始幅度或训练占据惩罚。

### `main.source(path)`

记录本次实际读取的归档输入，避免仅靠相对路径识别基线。

## [run_rydberg_exploration.py](scripts/run_rydberg_exploration.py)

拆解 IU 初始回报与策略梯度，并只改变初始探索标准差进行两种子短训练。

原始 128 回合结果直接读取归档；仅重建每种子的首批 800 步及一次更新，
用原始回合逐项比较重建是否一致。新对照仍用原奖励、128 回合和最终策略。

### `return_parts(rewards, terminal_rewards, values, horizon=100)`

gamma=lambda=1 且批次含完整回合时，优势=末端收益-剩余惩罚-V。

terminal_rewards 仅在各回合最后一步非零；在同一标准差下分别中心化，
三部分梯度之和才等于实际标准化优势的梯度，不能分别标准化。

### `return_parts.remaining(x)`



### `class FirstBatchHistory(TrainingHistory)`

记录首批更新前的回报分量、原始动作和梯度，不采样额外随机数。

### `FirstBatchHistory.__init__(self, dynamics, destination)`



### `FirstBatchHistory._on_step(self)`



### `FirstBatchHistory._on_rollout_end(self)`



### `FirstBatchHistory.record_first_update(self)`

记录实际 TRPO 更新后的均值变化；分量梯度本身不是自然梯度步。

### `FirstBatchHistory._on_rollout_start(self)`



### `FirstBatchHistory._on_training_end(self)`



### `summarize(rows)`

从已有末端分数和原回报恢复总惩罚，不重新传播旧脉冲。

### `main()`

首批重建 + 初始 std=.3 单因素对照；不改变原始比较标准。

### `main.read_source(path)`



## [run_rydberg_fidelity_guard.py](scripts/run_rydberg_fidelity_guard.py)

复用全部已看过的种子基线，研究拒绝退步更新能否保住门效果和泄漏改善。

### `compare(new, baseline)`

所有比较都取最终完整传播；容差沿用上一轮，拒绝更新也不删除种子。

### `plot_comparison(folder, new, baseline)`

展示三种方法的所有最终点，同源起点分行，不能用均值盖住失败。

### `main()`

八次新训练；旧的16次训练只读复用，保存配对结果和额外成本。

## [run_rydberg_gate_objective.py](scripts/run_rydberg_gate_objective.py)

复用已存里德堡脉冲，计算保留泄漏损失的完整逻辑通道和相位诊断。

不重新训练或搜索，不改变原奖励。QuTiP 提供通道转换及 unitary-target
process_fidelity；Haar 平均另保留 Tr E(I)/d，不能套用保迹通道的 +1。
公式依据 Pedersen et al., quant-ph/0701138v1，式 (1)、(3)、(5)。

### `logical_channel(dynamics, pulse, exact=True)`

按列堆叠次序 i+4j 传播 |i><j|，末端才投影，不重新归一化。

非对角输入不是密度矩阵，但完整 Lindblad 生成元是复线性算子，
可直接传播；advance 返回的实数占据积分在此不用。

### `channel_outputs(channel, states)`

将列堆叠 superoperator 作用于一批四维输入，包括复相干项。

### `gate_metrics(channel)`

原始通道指标及假想的单控制位相位修正；后者仅用于解释错误。

Fe 是相对理想 CNOT 的未条件化 Choi 重叠；p=Tr E(I)/d。
Fhaar=(d*Fe+p)/(d+1)，d=4。投影通道有泄漏时 p<1。
T_ij=<U i| E(|i><j|) |U j>，Fe=sum(T)/d²，diag(T) 为基态得分。
额外 D(theta)=diag(1,1,exp(i theta),exp(i theta)) 作用于输出；
令 C=sum(T[2:,:2])，theta=-arg(C) 可解析最大化修正后的 Fe。

### `archived_pulses()`

只读四次完整归档，排除 std1 的首批诊断；逐条保留来源及原评分。

### `main()`

完整重放 14 条旧脉冲和零驱动，保存通道、相干矩阵和指标。

## [run_rydberg_leakage.py](scripts/run_rydberg_leakage.py)

从两个归档好脉冲起步，配对比较原目标与显式末端泄漏惩罚。

复用残差环境、TRPO、完整门评分与 Lindblad 重放。协议见
RYDBERG_LEAKAGE_PROTOCOL.md；最终策略是唯一成绩，保存全部种子。

### `class LeakageEnv(ResidualEnv)`

仅追加末端计算空间外概率惩罚，物理传播及原占据惩罚不变。

### `LeakageEnv.__init__(self, dynamics, reference, leakage_weight)`



### `LeakageEnv.step(self, action)`

每回合只扣一次 λL；同时保留基础回报，避免跨目标混用。

### `leakage_rollout(dynamics, reference, weight, policy)`

展开策略的全部受限控制段，不截断或重新归一化输出态。

### `class LeakageHistory(ResidualHistory)`

沿用原固定打印时点，记录新增目标和不含末端扣分的基础回报。

### `LeakageHistory.__init__(self, dynamics, reference, name, weight)`



### `LeakageHistory.evaluate(self)`

打印 F、L、P 和标准差；中间结果不参与最终策略选择。

### `population_summary(states)`

互斥分解末端泄漏：含 e 不含 r、含 r 不含 e、同时含 e/r。

rr 计入 r_only 一次；不能把双原子激发数直接当作泄漏概率。
保存每个逻辑输入的全部16个布居，不对计算空间重新归一化。

### `population_replay(dynamics, pulse, destination)`

完整 Lindblad 逐段传播四个基态，保存泄漏成分与原始布居。

### `success(final, initial)`

训练前固定：F 下降至多0.002且末端泄漏至少减半。

### `plot_results(folder, histories, initial)`

按两条起点分行画出所有组的 F、泄漏和 P，含完整传播起点横线。

### `run(output, seeds=SEEDS, protocol=ROOT / 'RYDBERG_LEAKAGE_PROTOCOL.md', weights=LAMBDAS, fidelity_guard=False)`

固定预算运行指定学习种子；起点始终是归档的两条脉冲。

### `main()`

保留原两学习种子的命令行入口。

## [run_rydberg_leakage_stability.py](scripts/run_rydberg_leakage_stability.py)

固定新增种子，复用末端泄漏训练，并把发现阶段与新增结果分开汇总。

### `paired_results(records, initial, seeds)`

按起点/种子配对，不依赖存储顺序；拒绝缺失或重复配对。

### `plot_pairs(folder, primary, historical)`

所有配对差值均展示；旧数据灰色、新数据蓝色，零线表示无变化。

### `main()`

先完成16条新增训练，再只读归档；不重跑发现阶段或用途中峰值替换。

## [run_rydberg_objective_training.py](scripts/run_rydberg_objective_training.py)

只替换里德堡 IU 的末端目标，以相同预算比较完整门效果。

原 Fbasis 训练及完整通道结果直接读归档；新训练使用保留泄漏的 Haar
平均门保真度。观测、动作、惩罚、TRPO、种子和最终策略选择均保持原设置。
不同目标的训练回报不可直接比较，最终脉冲同时报告两种回报和完整门指标。

### `source_record(path)`

保存所复用输入的路径和内容摘要，不复制或覆盖原归档。

### `with_returns(measured, original)`

同一条脉冲、同一占据惩罚下并列两种回报；return_value 仍指原目标。

### `plot_results(folder, histories, baselines)`

新目标完整门学习曲线与两组原四态分数；旧完整门分数只画最终参照。

### `main()`

固定两种子、128 回合，避免结果出来后增加预算或挑最好策略。

## [run_rydberg_phase_correction.py](scripts/run_rydberg_phase_correction.py)

给已保存的里德堡脉冲追加受限控制段，计算实际相位修正的收益与代价。

复用 pycma 和原四能级 Lindblad 传播器；原脉冲保持不变。补偿段只调
控制原子的幅度/相位，目标原子在前十段降至零，全局场始终保留。
不使用理想 Z 矩阵、虚拟坐标变换、额外失谐或中间逻辑投影。

### `correction_pulse(x, previous, parameters=Parameters())`

九个 [-3,3] 参数定义四个幅度节点、五个相位节点；追加 0.4 μs。

首节点继承原脉冲末值，末幅度固定为零。20 段线性插值使幅度/相位
变化分别不超过 .05/.1；目标幅度十段归零，变化不超过 .1。
相位直接在 [-π,π] 内插值，不隐含瞬时相位跳跃。

### `ramp_off(previous, parameters=Parameters())`

同等额外时长的对照：两幅度十段降至零，随后等待，全局场不关闭。

### `propagate(dynamics, pulse, states=None, exact=False, history=False)`

连续传播完整物理算符基；占据积分只取原四个对角输入的平均。

### `channel_from_states(states)`

只在输出端投影逻辑空间，沿用列堆叠 i+4j。

### `measured(states, exposure, parameters)`

保留原始分数、原惩罚及两种回报，同时报告完整门指标。

### `class CorrectionObjective()`

只优化追加段的完整门 Haar 分数，逐次保存候选与指标，不重新训练。

### `CorrectionObjective.__init__(self, dynamics, states, previous, budget, stream, name)`



### `CorrectionObjective.__call__(self, x)`



### `write_json(path, value)`

不覆盖已存在结果；NumPy 数值在构建记录时转为 Python 类型。

### `main()`

两条旧脉冲各追加同预算补偿，保存连续末态、全部候选和完整主方程结果。

## [run_rydberg_pulse_search.py](scripts/run_rydberg_pulse_search.py)

用现成 CMA-ES 搜索受 IU 增量约束的平滑脉冲，比较两种优化目标。

复用相同四能级耗散模型；只改变搜索目标，不关闭物理衰减。20 维节点
参数化不是论文策略，也不覆盖全部 IU 控制。终点固定，不挑中途峰值。

### `smooth_pulse(x, parameters=Parameters())`

20 维 [-3,3] 节点映射到 100 段物理控制，从零线性插值。

五个自由节点各含两幅度和两相位；起点固定为零。每 20 段最大
幅度变化为 1、相位变化为 2（单位 π），故每段分别不超过 .05/.1。
此处不用相位最短弧插值；直接插值也满足本地 IU 的可达限制。

### `class PulseObjective()`

适配共用优化器接口；保存全部实际评价，不以零驱动替换搜索结果。

### `PulseObjective.__init__(self, dynamics, target, budget)`

target 为原始 return_value 或 basis_fidelity，两者均最大化。

### `PulseObjective.__call__(self, x)`

每次调用传播四基态并记下原始惩罚、泄漏和控制节点。

### `write_json(path, value)`

新建可独立阅读的结果文件；拒绝覆盖旧结果及非有限数值。

### `plot_results(output, records, traces, pulses)`

分别展示各自目标的搜索轨迹，以及按该目标选出的最终控制。

### `main()`

四组等预算搜索；每组最优已评价候选按完整 Lindblad 重新计算。

## [run_rydberg_training_tradeoff.py](scripts/run_rydberg_training_tradeoff.py)

固定预算比较 Haar 门目标与占据代价的权衡，复用已有权重 1 训练。

只改变 RydbergEnv.penalty_scale，保留真实衰减、观测、动作与 TRPO。
旧脉冲重评分解释奖励偏好；0.8 us 修正脉冲不作为 0.4 us 训练基线。
每组独立保存，重启时可向同一 metrics 路径直接运行以复用已完成组。

### `weighted_return(fidelity, penalty, weight)`

仅缩放额外占据正则；fidelity 始终包含同一物理衰减。

### `occupation_penalty(row, parameters)`

从原始占据积分恢复未缩放的 P，避免把训练回报当作物理代价。

### `episode_summary(history, parameters)`

训练含随机动作，只作探索诊断；正式成绩来自最终确定性策略。

### `archived_scores(previous)`

固定旧脉冲重评分，不再优化或把更长修正脉冲计作训练成果。

### `plot_results(folder, histories, parameters, rescored)`

分别展示学到的门效果与固定旧脉冲的奖励偏好，不混用成绩。

### `main()`

预先固定四权重、两种子、最终策略标准；只新训练六组。

## [run_rydberg_warm_start.py](scripts/run_rydberg_warm_start.py)

固定旧脉冲加零初始化残差，以配对 TRPO 训练研究能否保持并改善门效果。

参考 Residual Policy Learning 的动作相加、裁剪与末层置零，继续调用 SB3 TRPO。
所有组增加同一个时间输入；原四能级、IU 物理增量限制与 Haar 评分保持不变。
保存初始确定性脉冲、首批随机回合及最终策略，不能用中途最好结果代替终点。

### `pulse_actions(pulse, parameters)`

把物理脉冲转为原 IU 动作；相位走最短圆周增量，拒绝不可达输入。

### `class ResidualEnv(RydbergEnv)`

原 IU 接收 clip(reference[k]+clip(residual,-1,1),-1,1)，时间作为第25维输入。

### `ResidualEnv.__init__(self, dynamics, reference)`

固定基准序列只读；冷启动也使用相同的残差映射和时间输入。

### `ResidualEnv.observation(self)`

原24维观测后追加已完成段数/总段数；仍未观测完整量子相位。

### `ResidualEnv.reset(self, **kwargs)`

每回合从原物理零控制起步，不把好脉冲当作非零初始量子态。

### `ResidualEnv.step(self, action)`

叠加动作后仍经过原 IU 的幅度裁剪和相位回绕，记录相加后的越界量。

### `residual_rollout(dynamics, reference, policy)`

执行完整固定时长，返回策略实际施加的物理脉冲。

### `zero_actor(model)`

只将均值输出层置零，隐藏层保持随机初始化，Gaussian 标准差按实验分组。

### `class ResidualHistory(TrainingHistory)`

复用回合记录；补零更新、第一次更新和每32回合的确定性表现。

### `ResidualHistory.__init__(self, dynamics, reference, name)`



### `ResidualHistory.evaluate(self)`

打印当前门效果、真实泄漏、占据代价及加权回报，不选择检查点。

### `ResidualHistory._on_rollout_start(self)`

第一次采样批次含8回合，均发生在首次策略更新之前。

### `measure(dynamics, pulse, destination)`

相同脉冲用快速和完整 Lindblad 重放；保存未后选择的通道和原始回报。

### `plot_results(folder, histories, initial)`

显示全部种子的确定性曲线；中间点为快速传播，横线为完整传播起点。

### `main()`

固定2种起点×2种探索尺度×2种子；复用完整组，拒绝覆盖已完成总结果。

## [rydberg_control.py](scripts/rydberg_control.py)

里德堡 CNOT 的共用动力学与 Gymnasium 环境。

对应 arXiv:2605.04628v1 式 (2)、(5)–(7) 和附录 B.1；两原子均保留
|0>, |1>, |e>, |r>。QuTiP 构造算符和 Lindblad 生成元，SciPy 做矩阵函数。
训练采用 Strang 分步传播；完整生成元的指数作用用于独立重算同一脉冲。
这里没有绝热消除、峰值时刻截断或从失败策略回退到固定脉冲。

### `logical_matrix_units()`

完整逻辑算符基 |i><j|，按 QuTiP 列堆叠顺序 i+4j 嵌入物理空间。

### `full_gate_scores(states)`

从传播后的 16 个矩阵单位计算未条件化 Fe 与 Haar 平均。

Pedersen et al. quant-ph/0701138，式 (3)、(5)：F=(4Fe+p)/5。
p 是逻辑存活率；不以常数 1 替换，不对泄漏后输出归一化。
非对角单位提供相对相位信息，四个对角单位仍对应原四基态输入。

### `class Parameters()`

论文 Fig. 1 / Table 1 参数；时间为 μs，频率和衰减率为 rad/μs。

### `Parameters.dt(self)`

每个常量控制段的持续时间。

### `Parameters.scale(self)`

归一化控制量转为两幅度和两相位的比例。

### `vectorize(states)`

批量密度矩阵转 QuTiP 的列堆叠格式，每列对应一个输入态。

### `unvectorize(vectors)`

列堆叠格式转回 (输入态, 16, 16)。

### `initial_states(include_superpositions=False)`

四个计算基输入；评估时再加六个两两等权实叠加输入。

叠加态用于暴露基态布居指标遗漏的相位错误，不称为过程保真度。

### `scores(states)`

非条件化输出重叠与泄漏；不把投影结果重新归一化。

CNOT: 00→00, 01→01, 10→11, 11→10。basis_fidelity 是论文 B.1
指标，只覆盖四个计算基输入，不能替代 Haar 平均门保真度。

### `class Dynamics()`

同一四能级模型的快速传播与完整 Lindblad 传播。

### `Dynamics.__init__(self, parameters=Parameters())`

只构造一次固定算符和半步耗散通道；训练回合共享这些对象。

### `Dynamics.hamiltonian(self, controls)`

式 (2) 的共同相位驱动；controls 是物理幅度、幅度、相位、相位。

### `Dynamics.advance(self, states, controls, exact=False)`

推进一个常量段，返回密度矩阵和各输入态的 e/r 占据时间积分。

exact=True 用完整增广 Lindblad 生成元的 expm_multiply，同时积分布居。
默认 Strang: 半步耗散、完整幺正步、半步耗散，保持完全正性和迹。
每个子步的幺正布居积分由本征频率解析计算，耗散采用中点分裂近似；
不用端点梯形积分采样高失谐振荡。最终结果需与 exact 路径比较。

### `class RydbergEnv(gym.Env)`

IU/TU 共用动力学、24 维观测、终端奖励和布居惩罚，仅动作映射不同。

### `RydbergEnv.__init__(self, mode='iu', dynamics=None, initial_amplitude=0.0, penalty_scale=1.0, objective='basis')`

默认保留原目标；haar 仅替换终点保真度，不改变观测和占据惩罚。

### `RydbergEnv.observation(self)`

|00> 目标原子四布居、|10> 两原子十六布居、上一段四控制量。

### `RydbergEnv.reset(self, *, seed=None, options=None)`

重置四输入、累计惩罚和指定初始幅度；没有随机器件偏差。

### `RydbergEnv.step(self, action)`

推进一段，100 段后结束；不引入 Stop 动作或按峰值保真度提前结束。

### `replay(dynamics, pulse, exact=False, include_superpositions=True)`

固定脉冲重放；搜索可只传播四基态，最终默认补六叠加态诊断。

叠加态不改变控制序列，奖励和占据惩罚始终只使用四个计算基输入。

## [rydberg_fidelity_guard.py](scripts/rydberg_fidelity_guard.py)

给现有 TRPO 增加确定性门效果接受条件，不重写策略梯度或价值学习。

参考 CPO 作者实现的约束检查与失败恢复思路；这里没有实现 CPO 的约束梯度、
二次规划或理论保证。只适用于本项目独立 actor/critic、无状态特征提取的 MLP。

### `class FidelityGuardTRPO(TRPO)`

每次标准 TRPO 更新后，若确定性 Haar F 下降，则仅恢复 actor（含 σ）。

### `FidelityGuardTRPO.actor_parameters(self)`

与当前 MLP 的策略分支一致；拒绝有共享可训练特征的其他网络。

### `FidelityGuardTRPO.attach_guard(self, evaluator, name)`

训练前计算零更新起点；评估函数必须独立传播且不抽取随机动作。

### `FidelityGuardTRPO._excluded_save_params(self)`

模型保留记录，但不把含仿真器的闭包写入 zip。加载后续训需重新绑定。

### `FidelityGuardTRPO.train(self)`

候选更新仅一次，无额外重试；critic 保留本批训练，下一批来自接受的策略。

## [test_compare_measurement_fixed.py](scripts/test_compare_measurement_fixed.py)

Check fixed-feedback parameter mapping and compatibility with PPO test streams.

### `test_record_multiplier_order_and_executed_bounds()`



### `test_paper_zero_mode_and_ppo_random_streams()`



## [test_measurement_bayes.py](scripts/test_measurement_bayes.py)

Physical reference, post-selection, and interruption tests for the Wu run.

### `test_noninteracting_reference_and_zero_control()`



### `test_postselection_keeps_energy_fidelity_pairing()`



### `test_resume_matches_uninterrupted(tmp_path)`



## [test_measurement_feedback.py](scripts/test_measurement_feedback.py)

Independent small physics checks and recurrent/resume checks.

### `class MeasurementTests(unittest.TestCase)`



### `MeasurementTests.test_unitaries_against_scipy(self)`



### `MeasurementTests.test_measurement_kraus_from_returned_record(self)`



### `MeasurementTests.test_reward_mean_and_target(self)`



### `MeasurementTests.test_exact_born_ensemble_channel(self)`



### `MeasurementTests.test_exact_born_preserves_degenerate_superposition(self)`



### `MeasurementTests.test_bhm_ground_energy_and_hopping(self)`



### `MeasurementTests.test_terminal_gae(self)`



### `MeasurementTests.test_sequence_and_resume(self)`



### `MeasurementTests.test_feedback_floor_distribution_and_likelihood(self)`



## [test_mot.py](scripts/test_mot.py)

Numerical/transition checks against the released MOT files, without TF1.

### `class MOTTests(unittest.TestCase)`



### `MOTTests.setUpClass(cls)`



### `MOTTests.test_generator_independent_numpy_nhwc(self)`



### `MOTTests.test_environment_against_author_methods(self)`



### `MOTTests.test_replay_stack_terminals_and_resume(self)`



### `MOTTests.test_actor_gradient_uses_old_mean_q(self)`



### `MOTTests.test_lossless_replay_migration_preserves_sampling_and_updates(self)`



### `MOTTests.test_episode_update_before_new_episode_enters_replay(self)`



## [test_qudit_snap.py](scripts/test_qudit_snap.py)

Numerical checks against independent full-space propagation and differences.

### `class QuditSnapTests(unittest.TestCase)`



### `QuditSnapTests.test_spectral_derivative_including_degenerate_levels(self)`



### `QuditSnapTests.test_spectral_propagation_and_gradient_match_pade(self)`



### `QuditSnapTests.test_spectral_propagation_and_gradient_match_pade.loss(propagate, theta)`



### `QuditSnapTests.test_block_model_matches_full_hilbert_space(self)`



### `QuditSnapTests.test_gradient_and_leakage_convention(self)`



### `QuditSnapTests.test_gradient_and_leakage_convention.loss(t)`



## [test_qudit_snap_learning.py](scripts/test_qudit_snap_learning.py)

Routing, angular preprocessing, physical gradients and checkpoint contents.

### `class LearningTests(unittest.TestCase)`



### `LearningTests.test_soft_and_hard_routing(self)`



### `LearningTests.test_smoothing_and_sampling_keep_units(self)`



### `LearningTests.test_physical_gradient_reaches_network(self)`



### `LearningTests.test_physical_gradient_reaches_network.objective(p)`



### `LearningTests.test_published_sample_count_and_endpoint_convention(self)`



### `LearningTests.test_saved_optimizer_and_rng_continue_identically(self)`



## [test_robust_composite.py](scripts/test_robust_composite.py)

Independent ODE, physical invariants, and optimization derivatives.

### `test_zero_drive_resonant_rotation_and_subdivision()`



### `test_composite_against_piecewise_interaction_frame_ode()`



### `test_complex_step_gradient_against_real_finite_differences()`



## [test_robust_gate.py](scripts/test_robust_gate.py)

针对物理传播顺序、Appendix D展开式和反向传播的必要数值比较。

### `class RobustGateTests(unittest.TestCase)`

用独立矩阵动力学确认SU(2)实现，而不只重复同一公式。

### `RobustGateTests.setUp(self)`



### `RobustGateTests.test_rectangular_and_continuous_drive(self)`



### `RobustGateTests.test_rectangular_and_continuous_drive.rhs(t, flat)`



### `RobustGateTests.test_transfer_by_matrix_product(self)`



### `RobustGateTests.test_product_gradient(self)`



## [test_robust_gateset.py](scripts/test_robust_gateset.py)

Check angle conventions and continuous-vs-discretized dynamics independently.

### `test_rectangular_family_and_loss_identity()`



### `test_continuous_ode_and_midpoint_converge()`



## [test_robust_grape.py](scripts/test_robust_grape.py)

Independent matrix ODE check of rotating-frame endpoints and IQ gradients.

### `test_no_drive_and_resonant_rotation()`



### `test_against_independent_lab_frame_ode()`



### `test_iq_gradient_including_zero_drive()`



## [zhang_teleport.py](scripts/zhang_teleport.py)

Zhang et al., PRA 67 033802 (2003), Eqs. (2), (4), (7).

Pure standard library; vacuum quadrature variance = 1. Visibilities are
amplitudes, alpha is a power efficiency, and reflectivity is r_B squared.

### `linear(db)`



### `decibels(variance)`



### `class Optics()`



### `Optics.__post_init__(self)`



### `victor_variance(squeezed, antisqueezed, optics, gain=1.0, quadrature='x')`

Eq. (4); gain is normalized at Victor, not bare electronic gain.

### `alice_variance(squeezed, antisqueezed, optics, quadrature='x')`

Eq. (7), coherent input.

### `fidelity(vx, vp)`

Eqs. (2)–(3), matched coherent means (unity normalized gains).

### `evaluate(squeezed_db, antisqueezed_db, optics)`



### `metrics()`



### `main()`
