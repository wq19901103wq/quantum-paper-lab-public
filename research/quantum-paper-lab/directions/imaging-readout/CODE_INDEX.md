# 成像、光镊生成与读出：代码目录

![成像、光镊生成与读出的计算模块如何从输入得到指标](figures/code-index.svg)

由总仓库 `scripts/render_code_index.py` 生成；不包含第三方源码和测试。

[方向说明](README.md) · [论文清单](PAPERS.md) · [运行记录](RESULTS.md)

## [atom_detection.py](scripts/atom_detection.py)

历史高斯图像参照；不是 arXiv:2409.16856 的原条件复现。

默认 17×17 PSF 小于 20px 位点间距，不含相邻原子的光学串扰。
分块非负拟合、读出常数和旧闭式曲线均为本地实现；原作者模拟器与
Wei 重建库的比较入口为 run_author_detection.py。

### `site_positions(image_size=IMAGE_SIZE, grid=GRID, spacing=SPACING)`

返回 (ys, xs) 整数坐标数组与 (grid*grid, 2) 位置列表。

### `gaussian_psf(sigma=2.5)`

归一化高斯 PSF 模板，支撑 ±3σ（论文 PSF 为高斯近似的本地替代）。

### `simulate_images(labels, exposure_ms, rng, psf, rate=PHOTOELECTRON_RATE, offset=100.0, read_sigma=5.0, gain=1.0)`

按论文式 (1)-(5) 的噪声链模拟图像。

labels (frames, sites) 二值；λ = Σ PSF_i·γ_i（γ = rate·t）；像素值
q = offset + Poisson(λ)/gain + N(0, read_sigma)。gain 为 e⁻/ADU。
返回 float32 图像栈；本函数只保留旧高斯模型作为本地参照。

### `disk_kernel(radius=5)`

ROI 圆盘核（距离 ≤ radius 的像素为 1）。

### `roi_scores(images, radius=5)`

论文 IV.A：位点附近 ≤5 px 像素求和（扣全局偏移后）。

### `deconvolution_scores(images, psf, method='wiener', balance=10, iterations=4)`

论文 IV.B/IV.C：Wiener（balance 可调的 skimage）或 RL（指定迭代数）。

在复原图像的位点像素处取样作为光电子代理；运行时间随图像与 PSF 增大。

### `gauss_newton_scores(image, psf, offset=100.0, read_sigma=5.0, gain=1.0, tile=8, inner_iters=8, weight_every=3)`

受论文 IV.E 启发的历史分块拟合，不是原作者 GN 实现。

参数 β = (γ_i, o)；模型 m = Σ PSF_i γ_i + o；权重 w = 1/(σ²+m)；
每 weight_every 轮重建权重；具体间隔和 γ 非负截断是本地选择。
每块独立估计偏移，与整张图共享单一偏移的原模型不同。
返回 (sites,) 的 γ 估计（光电子数）。

### `cr_bound_fn(k_range)`

保留历史 SN-FN 参照曲线；不作为已确认的论文 CR 界。

FN(k) = ½(1 + erf((0.391 k^0.951 + 2.160 − k) / (2√(4.183 k^0.896 + 31.618))))
此历史表达式的减 k 项和分母与原文 HTML 式 (10) 不一致；保留数值
以便读旧结果，不应用它判断算法达到或违反 CR 界。

## [atom_fisher.py](scripts/atom_fisher.py)

Poisson--Gaussian Fisher information, arXiv:2409.16856v1 Eqs. 1--9.

This reconstructs the equations with a public camera configuration; it is not
the authors' unpublished numerical implementation or confirmed Fig. 4 data.

### `pixel_pdf(q, lam, gain=0.11, sigma=4.0, epsilon=1e-12)`

Return p(q|lambda) and its analytic lambda derivative, in ADU units.

Offset is omitted since translation does not change Fisher information.
Poisson quantile tails and each Gaussian are truncated separately.

### `scalar_information(lam, gain=0.11, sigma=4.0, dq=0.1, epsilon=1e-12)`



### `psf_design(psf, size=101, positions=(10, 30, 50, 70, 90))`

PSF columns clipped at camera edges, without edge renormalization.

### `fisher_matrix(design, pixel_information)`



### `normal_threshold(mean, v0, v1)`

Best single threshold for equal-prior N(0,v0) and N(mean,v1).

This Gaussian conversion is an extra assumption, not a universal CR bound
on binary classification error. Always predict one class is also allowed.

### `main()`



## [author_detection.py](scripts/author_detection.py)

Author optical simulator / Wei projector adapters and a local weighted PSF fit.

2409.16856 has no complete public GN implementation. The fit below implements
its PSF-plus-global-offset model without the old nonnegative clipping. It keeps
both the literal paper weight and the camera-variance interpretation explicit.
All fitted amplitudes are ADU; multiply by gain (electrons/ADU) for electrons.

### `positions(size=1024, grid=40, spacing=20)`



### `make_simulator(config, exposure_ms, size=1024, grid=40, fill=0.55)`

Reuse the public integration notebook's CMOS camera and optical settings.

The notebook is a public configuration, not confirmed to be the exact 2024
paper configuration. Dark-current values come from its config file: passing
them through CMOSCamera triggers an upstream attribute error in this version.

### `seeded_frame(generator, seed)`

Fixed libc RNG seed; reproducibility is limited to the same C platform.

### `psf_design(psf, shape, ys, xs)`

Sparse shifted PSFs. Reject edge clipping instead of renormalizing it.

### `class WeightedPSFFit()`

Global PSF fit with a single offset, using Schur-complement CG.

Eliminating the offset avoids materializing an all-ones image column or a
dense site×site matrix. Each weighted linear solve is exact to CG tolerance;
IRLS updates noise weights between solves. No truth labels enter this fit.

### `WeightedPSFFit.__init__(self, psf, shape, ys, xs, gain=0.11, read_sigma=4.0)`



### `WeightedPSFFit.fit(self, image, variance='paper', iterations=8, tolerance=1e-07)`



### `class StateReconstruction()`

Original Wei library, known lattice phase (NPR in the paper).

### `StateReconstruction.__init__(self, psf, ys, xs, spacing=20, projector_size=61)`



### `StateReconstruction.scores(self, image)`



## [author_phase_detection.py](scripts/author_phase_detection.py)

Wei's image-derived lattice phase, sharing the existing NPR projector.

The author optimizer sees only the image. Occupancies are never supplied.
PSF, projector crop, integer-pixel phase resolution and thresholds remain the
same as the saved NPR comparison; this adds only the phase-estimation branch.

### `class PhaseStateReconstruction(StateReconstruction)`



### `PhaseStateReconstruction.scores_at_phase(self, image, phase)`



### `PhaseStateReconstruction.estimate_scores(self, image)`



## [build_projection.py](scripts/build_projection.py)

Compile the pinned CAPS projection kernel unchanged; retain build provenance.

### `git(path, *args)`

读取指定上游仓库的 Git 输出；用于锁定主仓库与两个 C++ 子模块。

### `main()`

构建固定提交的 CAPS C++17 扩展，检查 OpenMP 架构、导入和产物哈希。

## [detection_protocol.py](scripts/detection_protocol.py)

成像占据检测的共同数据与校准协议，仅依赖 NumPy。

合成 40×40 像素、4×4 位点；长度单位为像素，强度为模拟光子计数。
默认校准 seed=110、16 帧，留出测试 seed=220、32 帧；不是作者 EMCCD 数据。

### `fixtures(seed, frames)`

生成指定 seed 和帧数的合成图像、二值标签、PSF 模板、ROI、位点及卷积核。

返回六元组；图像 shape=(frames,40,40)，标签 shape=(frames,16)。
PSF sigma=1.4 像素，单原子 100 光子、背景 1.5、读噪声 sigma=0.7；不模拟 EMCCD。

### `choose_threshold(values, labels)`

仅用校准帧寻找最小分类错误的全局阈值；相同损失取最小候选。

values、labels 均为 (frames, sites)，判据为 value > threshold。
此函数不接收测试集，调用方须先拆分校准与测试。分数要求有限且非空。

### `classification_errors(predicted, labels)`

统计留出帧的逐位点错误，返回 FP/FN、两类分母和总体错误率。

输入为同形状 (frames, sites) 二值数组。FP 表示空位误报占据，FN 表示
占据漏报；error_rate=(FP+FN)/全部位点数，不是后选择保真度。
拒绝空数组和 NumPy 隐式广播，避免漏帧或维度错误造成虚假的好结果。

## [diagnose_author_psf.py](scripts/diagnose_author_psf.py)

Measure the public simulator's finite-grid PSF mismatch without camera noise.

The integration notebook requests get_psf(41); image generation runs the same
optics on a 2*camera_size padded grid. Both are retained, never silently swapped.

### `main()`



## [ensemble_adversarial_compare.py](scripts/ensemble_adversarial_compare.py)

Compare independent Fig. 6 training, the published curves and the released models.

### `read_figure(labels)`



### `weights_and_budget(plan, clean)`



### `ensemble_gain(curves)`



### `draw(labels, paper, local)`



### `main()`



## [ensemble_adversarial_retrain.py](scripts/ensemble_adversarial_retrain.py)

Independently retrain the ten Fig. 6 ensemble members with FGSM.

### `make_plan()`



### `kernels()`



### `class CountsWithInputGrad(torch.autograd.Function)`



### `CountsWithInputGrad.forward(ctx, x, centers, log_sigma, lib)`



### `CountsWithInputGrad.backward(ctx, grad)`



### `accelerate(net, lib)`



### `accelerate.forward(x)`



### `fgsm(net, x, y, objective)`



### `optimizer(net, params)`



### `probe(net, x, y, params, lib)`



### `fit(i)`



## [ensemble_author_inference.py](scripts/ensemble_author_inference.py)

Evaluate released ensemble and single-network weights on released trajectories.

Loads neural classes directly from the author's source. Only unused PyMC/ArviZ
imports and BayesianInferenceModel are omitted, not replaced by mock models.
The default archive contains validation data, not the paper's 400k test set.

### `load_neural_classes(source)`



### `sha(path)`



### `main()`



## [ensemble_author_noise.py](scripts/ensemble_author_noise.py)

Evaluate released Fig.4/5/6 noisy-input models of arXiv:2509.10756v3.

The notebook's feature noise is generated over the entire original test array
before any slicing, including for smoke runs. Checkpoints are saved per point.
Bayes on noisy observations deliberately retains the author's noiseless
likelihood; this is not a noise-aware optimal Bayes estimator.

### `point_metrics(predictions, delta)`



### `main()`



## [ensemble_author_posterior.py](scripts/ensemble_author_posterior.py)

Recompute 2509.10756v3 Figs. 8/9 using released weights and notebook inputs.

The notebook takes the first 100 trajectories per detuning, whereas the paper
says 100 random trajectories. Preserve that choice and report finite-grid
normalization separately from mixture mass outside the Bayesian prior.

### `posterior(author, observations, grid)`



### `overlap(p, q)`



### `main()`



## [ensemble_author_test.py](scripts/ensemble_author_test.py)

Recompute the noiseless 1D test in 2509.10756v3 Fig. 3.

Author neural classes/weights and exact 400,000 archived trajectories; Bayesian
posterior mean on 500 points in [0,5], as Appendix A (not the notebook's NUTS
example with [0,2.1]). Log scaling and batching only change numerical execution.

### `bayes_mean(author, x, grid)`



### `main()`



## [ensemble_author_uncertainty.py](scripts/ensemble_author_uncertainty.py)

Frozen ensemble calibration and jitter uncertainty from author's plots.ipynb.

Matches the sequential notebook RNG: seed 42, unused sigma=.9 draw, then
sigma=0,.2,.4,.6,.8 draws over the full (40,10000,48) array, clipping at .001.
This reproduces a top-to-bottom cell sequence, not an unknown interactive state.

### `calibration(mean, variance, labels)`

Notebook's one-sided PIT coverage, not central confidence intervals.

### `decompose(model, x)`



### `main()`



## [ensemble_bayes_2d.py](scripts/ensemble_bayes_2d.py)

Recompute the archived two-parameter Bayes predictions in both RMSE units.

The fixed author notebook averages NN squared errors over samples AND outputs,
but sums the two parameter MSEs for Bayes. Keep both; do not rank methods on
incompatible scales. This script reads predictions, not trajectories, and does
not rerun UltraNest or train a network.

### `sha(path)`



### `main()`



## [ensemble_crb.py](scripts/ensemble_crb.py)

Reconstruct Fig. 3 statistical bounds on the archived 400,000 trajectories.

Calls the predecessor author's bias-derivative function from its notebook and
the current author's waiting-time density. Does not retrain or rerun inference.
The original plotted sqrt(variance bound) is distinct from a biased RMSE bound.

### `sha(path)`

Hash large inputs without importing the inference framework.

### `notebook_functions(path, names, namespace)`

Import only named function definitions, not notebook downloads or jobs.

### `main()`



## [ensemble_fig12b_compare.py](scripts/ensemble_fig12b_compare.py)

Read paper markers and compare per-batch arithmetic mean inference times.

### `paper_markers(path)`



### `plot(rows, dest)`



### `main()`



## [ensemble_fig12b_timing.py](scripts/ensemble_fig12b_timing.py)

Measure the three author notebook inference functions at every batch size in Fig. 12b.

### `author_functions(path)`



### `main()`



## [ensemble_noise_retrain_compare.py](scripts/ensemble_noise_retrain_compare.py)

Compare the independently trained one-parameter networks with paper Figs. 4 and 5.

### `plot(result, condition, labels, rows, baselines)`



### `main(condition)`



## [ensemble_one_parameter.py](scripts/ensemble_one_parameter.py)

Replay the published one-parameter trials (Figs. 3–5) and final ten-member training budget.

Run from the workspace root. Candidate configurations and realized stopping/pruning
epochs come from the corresponding MLflow archive. The test set is only opened by comparison.

### `set_condition(condition)`



### `noise_settings()`



### `noisy_array(array, std, seed, waiting_times)`



### `metric(path)`



### `plan()`



### `load_kernel()`



### `setup_worker(condition='clean')`



### `data(split)`



### `network(params, component)`



### `probe(layer, x, kernel)`



### `fit(task)`



### `main()`



## [ensemble_one_parameter_compare.py](scripts/ensemble_one_parameter_compare.py)

Test the full-budget Fig. 3 retraining on the authors' archived photon records.

### `read(path)`



### `load_runs(plan, result=RESULT, seed=SEED)`



### `load_model(name, params, is_member, result)`



### `predict(plan, local_winner, x, result=RESULT, *, single_result=None, kernel=None)`



### `comparison(labels, paper, local)`



### `plot(labels, reference, local, bound)`



### `main()`



## [ensemble_optomech.py](scripts/ensemble_optomech.py)

Reuse the optomechanical data and ABC in ensemble-param-est (Fig.11).

Source commit b1affcb7c6033c2c6a18d5e772130c730afae471. ABC preserves the
author's unusual underflow/overflow histogram bin. The CNN training path
is not implemented here; its label-sign discrepancy is documented separately.

### `write(path, value)`



### `prepare(source)`

Use the author's CSV dtype, row order and stratified random split.

### `abc_reference(library, labels, observed, indices)`

Literal notebook histogram, with supplied indices for an exact comparison.

### `abc_kernel()`

Same integer histogram and cutoff; sorted rows avoid large temporaries.

### `abc_kernel.accepted(sorted_library, labels, indices, edges, obs)`



### `run_abc(a)`



### `main()`



## [ensemble_optomech_compare.py](scripts/ensemble_optomech_compare.py)

Read Anteneh et al. Fig. 11 markers and compare each method on its published metric.

### `read(path)`



### `symmetric_ring(patch, radius)`



### `digitize(path)`

Find marker centers from color and shape alone, including partially occluded blue rings.

### `attach_cnn(result, abc_dir, rows)`



### `summary(rows, name)`



### `plot(result, rows, complete)`



### `compare(result, *, replay=False)`



## [ensemble_optomech_retrain.py](scripts/ensemble_optomech_retrain.py)

Independent full-budget Anteneh Fig. 11 training on the published simulated library.

From the project root, run this script with the qec scientific Python environment.
Rerun the same command to resume the latest atomic batch checkpoint.

### `load_data(source)`



### `save_checkpoint(path, state)`



### `evaluate(models, dataset, device, result)`



### `train(source, result, device)`



## [ensemble_quantization.py](scripts/ensemble_quantization.py)

Author frozen-model int8 comparison, including packed weights.

Only the sample-independent histogram is chunked. All 10000 trajectories
remain together at every dynamic quantized Linear layer, as in plots.ipynb.

### `class HistogramChunks(torch.nn.Module)`



### `HistogramChunks.__init__(self, layer, size)`



### `HistogramChunks.forward(self, x)`



### `tensor_storage(value)`

Tensor payload and quantization metadata, not process/runtime memory.

### `model_size(model)`



### `bounded_histogram(model, size)`



### `timing(model, raw, repeats)`



### `main()`



## [ensemble_rabi_compare.py](scripts/ensemble_rabi_compare.py)

Compare Anteneh et al. Fig. 7a and 7b with simulated results at each detuning.

### `read_markers(rgb, color, delta, x_ticks, y_ticks, y_values, candidates, *, square=False)`

Locate open markers at calibrated x positions, using only paper pixels.

### `compare(folder)`

Digitize the original PNG and compare independent simulations at matching points.

### `compare_jitter(folder, source)`

Compare existing Fig. 7b simulations against the versioned panel, with its own axes.

## [ensemble_rabi_shift.py](scripts/ensemble_rabi_shift.py)

Anteneh et al., arXiv:2509.10756v3, Fig. 7a. Run from the project root.

Generate 10,000 fresh quantum trajectories at each of 5 x 40 settings.
The published test weights are frozen. No training, tuning or seed selection.

### `survival(t, omega, delta)`

Squared no-click norm starting in the ground state, gamma=1.

### `simulate(omega, delta, rng)`



### `class EnsembleEvaluation()`

Tabulate each member's Gaussian histogram followed by its first linear map.

The raw Gaussian features are summed over photon intervals and normalized.
Linearity allows the first matrix product to be applied before that sum.
The denominator is tabulated separately. All later layers are the author's.
Compare with the untouched torch model on trajectories from every condition.

### `EnsembleEvaluation.__init__(self, model)`



### `EnsembleEvaluation.__call__(self, gaps)`



### `main()`



## [ensemble_two_parameter.py](scripts/ensemble_two_parameter.py)

Run Anteneh et al. Fig. 10 from the project root: prepare, train, then test.

Use the pinned author's PyTorch ensemble. On CPU, skip numerically negligible
Gaussian tails in its normalized differentiable histogram. Build the native
kernel with a C compiler. Independent seeded members can train concurrently.

### `save_json(path, values)`



### `generate_training(n, split)`



### `prepare()`



### `setup()`



### `load_kernel()`



### `class Counts(torch.autograd.Function)`



### `Counts.forward(ctx, x, centers, log_sigma, kernel)`



### `Counts.backward(ctx, grad)`



### `histogram_forward(layer, kernel)`



### `histogram_forward.forward(x)`



### `check_kernel(layer, gaps, kernel)`



### `split(idx)`



### `train(idx)`



### `train.loader_perm(n)`



### `init_test()`



### `test_point(i)`



### `test_grid(workers)`



### `main()`



## [ensemble_two_parameter_compare.py](scripts/ensemble_two_parameter_compare.py)

Compare the two original Fig. 10 panels to the 40 x 40 simulation grid.

### `paper_grid()`



### `paper_grid.index(colors)`



### `paper_grid.panel(left)`



### `triplet(reference, result)`



### `plot(labels, fields)`



### `main(*, replay=False)`



## [run_atom_detection.py](scripts/run_atom_detection.py)

原子检测算法对比的一次运行（arXiv:2409.16856 的本地版）。

对每个曝光时间生成校准集（选阈值）与留出测试集（FP/FN、方差与运行
时间），算法为 ROI、Wiener(balance=10)、RL(4 次迭代) 与分块加权
Gauss-Newton；此历史入口未使用 State-Reconstruction 库与作者 qCMOS 模拟器，
保留历史经验曲线（未对齐论文式 (10)，不能视为 Cramér-Rao 界）。阈值复用 detection_protocol 的
校准协议，错误统计复用其 classification_errors。

### `evaluate(scores_calib, labels_calib, scores_test, labels_test)`

校准阈值后在测试集上返回 FP/FN 与两类分数的均值/方差。

### `main()`



## [run_author_detection.py](scripts/run_author_detection.py)

Compare detection on the public author CMOS simulator, with resumable exposures.

Run from the project root. The public integration config must be supplied;
LIBICS_CONFIG_DIR and MPLCONFIGDIR are kept inside the output directory. No
training is involved. Per-frame scores/labels and first/last images are retained.

### `write_json(path, data)`



### `main()`



## [run_author_phase_detection.py](scripts/run_author_phase_detection.py)

Replay saved author optical frames and compare Wei SR with/without phase.

Each regenerated image must exactly match the original hash and labels. Frame
outputs are atomic and resumable. Optimization failures are retained and prevent
an all-frame classification claim; no truth-assisted fallback is used.

### `digest(path)`



### `main()`



## [run_detection.py](scripts/run_detection.py)

Reuse skimage deconvolution and SciPy fitting on a labelled synthetic image split.

Methods follow the families in arXiv:2409.16856; image generation and settings here
are integration fixtures, not the authors' camera simulation or reported benchmark.

### `score(method, images, templates, masks, positions, psf)`

将 (frames,40,40) 图像变为 (frames,16) 的未阈值化分数。

五种方法复用 SciPy/skimage；ROI 半径 5 像素，RL 20 次，Wiener balance=10。
非负 PSF 拟合包含常量背景；这里不是论文完整非线性拟合。

### `main()`

用独立校准帧选阈值，再统计五种方法的留出 FP/FN、错误率和每帧秒数。

## [run_hls_projection.py](scripts/run_hls_projection.py)

Compare related author HLS and CPU-opt code on the archived author inputs.

The HLS source identifies DAC 2026 / arXiv:2604.00816, not the earlier
catalog paper arXiv:2603.03149. This is functional C++ simulation only.

### `sha(path)`



### `read_case(directory)`



### `rounded(positions)`



### `write_input(path, image, positions, projector, fullsum)`



### `cpu_scores(core, image, positions, projector)`



### `difference(actual, expected)`



### `main()`



## [run_hologram.py](scripts/run_hologram.py)

Use slmsuite's GS/WGS implementations on common, deterministic spot targets.

### `main()`

给 GS/WGS 相同目标与初始相位，运行 50 次迭代并保存相位、功率和指标。

效率为目标点功率/总功率；均匀度为 1-(最大-最小)/(最大+最小)，仅数值远场。

## [run_projection.py](scripts/run_projection.py)

Reuse CAPS Python projector construction and C++ inference on the detection split.

Known PSF/site geometry are supplied. Automatic calibration and the low-spacing
Wei state_reconstruction path are not exercised by this separated-site fixture.

### `main()`

核对 CAPS 构建哈希，调用作者投影生成器和 C++ 重建，用共同留出集评分。

提供已知 PSF、几何与背景；不覆盖自动校准及低间距 Wei 投影分支。

### `main.score(images)`

对每帧减去已知背景 1.5 后调用 C++ solver，返回按同一位点顺序的分数。

## [summarize_author_detection.py](scripts/summarize_author_detection.py)

Summarize saved author-simulator images; never resample or choose thresholds.

The primary error rates retain separate empty/occupied denominators. Zero
observed errors are plotted at zero, not replaced with a pseudocount. Site
errors need not be independent, so no binomial confidence interval is implied.

### `main()`
