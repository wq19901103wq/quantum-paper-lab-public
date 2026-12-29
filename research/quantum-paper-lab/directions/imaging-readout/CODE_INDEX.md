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

## [detection_aperture.py](scripts/detection_aperture.py)

Fit readout scales and compare equal-input aperture changes against arXiv:2409.16856.

### `read(path)`



### `write_csv(path, rows)`



### `split_gn(scores, labels)`



### `archive(cache, dest)`



### `scales(moments)`

Difference-of-means calibration. The free slope is not normalized to 2881.

### `paired(errors, reference)`



### `run(archive_path, output)`



## [detection_background.py](scripts/detection_background.py)

Predict Winklmann Figs. 4 and 5 from a PSF and two background conventions.

### `background(ms, mode, k)`



### `estimate(design, spatial, info, b, k)`



### `predict(settings, epsilon)`



### `predict.integrate(xs)`



### `compare(predictions, targets)`



### `summarize(rows)`



### `run(path)`



## [detection_counts.py](scripts/detection_counts.py)

Integer-count feasibility of Winklmann et al. Fig. 11 paper markers.

Offline, standard-library only. Reads the Fig. 11 reference CSV and the two
archived author-simulator metrics files. No simulation is run.

### `load_reference(path=REFERENCE)`

Return {(exposure_ms, method, kind): (p, low, high, pt_per_decade)}.

### `_denominators(records)`



### `load_denominators(detection=DETECTION, phase=PHASE)`

Per-exposure local (empty, occupied); check both archives and duplicates.

### `has_integer(low, high, denominator)`

Return the inclusive integer range [lo, hi] with low <= lo/D <= hi/D.

### `point_stats(record, denominator)`

(number of feasible counts, nearest count, signed offset in PDF pt).

### `_add_interval(intervals, value)`



### `feasible_envelopes(reference)`

Enumerate E=1..SITES-1 shared by five methods and FP/FN per exposure.

### `summarize(intervals, total=None)`



### `failures_at(reference, e)`



### `analyse(reference, local_denominators)`



### `write_csv(path, half_rows, local_rows)`



### `main()`



## [detection_excess.py](scripts/detection_excess.py)

Residual tolerance test for Winklmann variance figures (standard library).

### `number(x)`



### `load_input(path)`



### `midrange(v)`



### `limit_ids(ids, v, lo, hi)`



### `solve_joint(g)`



### `solve_empty(g)`



### `det3(a, b, c)`



### `origin_minimax(q, s, y)`



### `solve_difference(g)`



### `build(data)`



### `csv_rows(methods)`



### `main()`



## [detection_fig11.py](scripts/detection_fig11.py)

Local archived detection FP/FN vs arXiv:2409.16856v1 Fig. 11ab paper markers.

This script does NOT run any simulation and does not modify the archived runs.
It reads the two tracked result files

  results/author-detection-full-20261102/metrics.json         (8 methods)
  results/author-phase-detection-full-20261102/metrics.json   (sr_phase, and a
      re-evaluation of sr_npr on the identical saved frames)

and compares the conditional false-positive (FP = fp/empty_sites) and
false-negative (FN = fn/occupied_sites) rates with every visible Fig. 11ab
marker that the integrator supplies through ``--reference``.

Reference CSV columns
  kind,method,exposure_ms,x_pt,y_pt,pt_per_decade
    kind   : FP | FN
    method : GNS | ROI | RL | SR | Wiener
    y_pt   : positive downward distance from the y=1 origin, in pt
    error  = 10**(-y_pt/pt_per_decade)

Method-variant split (10 local variants, all kept separate; the paper has 5
curves per kind):
  GNS    : gn_paper  (first run), gn_camera (first run)
  ROI    : roi       (first run)
  RL     : rl2, rl3, rl4 (first run)
  SR     : sr_npr (first run), sr_phase (second run)
           + sr_npr_2nd (second run, review duplicate of sr_npr)
  Wiener : wiener10  (first run)

Conventions
  * Each local point is placed at its recorded exposure_ms.  The paper figure
    x-axis is used as-is (approximately 4.6647 pt/ms); the paper photoelectron
    slope 2881 pe/s is only recorded as the nominal calibration, and no
    exposure is shifted to make a point match.
  * Vertical difference: offset_pt = pt_per_decade*log10(local_rate/paper_error).
    within_half_width = |offset_pt| <= 0.19925 pt (half line width).
    The ~2 pt point radius is descriptive only and never used as a pass test.
  * Zero local rates get no pseudo values: offset_pt is left empty, the row is
    marked local_zero and is not counted as within the half width.
  * Exposures 50..80 ms are outside the figure: they are archived as
    local-only rows and never mixed into a lowest-value curve.

Agreed scope
  metrics : archived record verification (conditional-rate recomputation and
            160000 sites per algorithm per exposure), per-variant/per-kind
            FP/FN comparison with Fig. 11ab, local-only statistics for the
            outside-figure exposures, and the review of the second run's
            sr_npr against the first run's sr_npr;
  baseline: integrator-provided marker read (--reference) and the two archived
            metrics.json inputs;
  tolerance: half line width 0.19925 pt; zero rates not counted;
  budget  : a single deterministic standard-library pass over the archives and
            reference rows; no resampling, no training.

Usage (run from the direction directory):
  python3 -B scripts/detection_fig11.py \
      --output    results/detection-fig11-replay/metrics.json \
      --reference results/detection-fig11-20261215/reference.csv

### `canonical_exposure(exposure) -> float`



### `paper_error_from_reference(row: dict) -> float`



### `load_reference(path: Path) -> list`

Read and validate the integrator reference CSV (Fig. 11ab markers).

### `verify_svg(path, reference)`

Compare the archived points to pdftocairo's SVG of v1 p. 8.

### `recompute_rates(record: dict) -> tuple`

(fp_rate, fn_rate) recomputed from raw counts in an archived record.

### `verify_records(records: list) -> dict`

Recompute conditional rates and site totals; return mismatch report.

### `build_variants(detection_records: list, phase_records: list) -> dict`

Group local records into the 10 named variants, keyed by exposure.

### `compare_point(local_rate: float, paper_error: float, pt_per_decade: float, half_width_pt: float=HALF_WIDTH_PT) -> dict`

Vertical Fig. 11 distance of one local point below/above the paper point.

local_rate == 0 has no finite log-distance: offset is None, the point is not
within the half width, and no pseudo count is fabricated.

### `sr_npr_review(detection_records: list, phase_records: list) -> dict`

Compare the second run's sr_npr with the first run's (identical frames).

### `_exposure_union(variants: dict, reference: list) -> list`



### `build(detection_records: list, phase_records: list, reference: list) -> tuple`

Return (rows, summary) for all variants and exposures.

Rows with a matching paper marker expose the point-by-point comparison;
rows for the outside-figure exposures (50..80 ms) are archived local-only.

### `summarize(rows: list) -> dict`

Per-group/per-variant hit tables, zero observations, local-only rows.

### `_to_csv_value(value)`



### `_display_path(path: Path) -> str`

Repo-relative display path; falls back to an OS relative path.

### `_assert_no_nonfinite(obj, path='')`



### `main(argv=None) -> None`



### `main.resolve(path)`



### `main.sha256(path)`



## [detection_half.py](scripts/detection_half.py)

Winklmann Figs. 5-11. Compare two loading probabilities with the plotting tables.

### `archive(cache, dest)`

Keep labels by score rank, adjacent threshold values, ties and frame counts.

### `denominators(path)`



### `frame_counts(z, key, n)`



### `paired(z)`



### `summarize(z, data, refs)`



### `read_table(path=HERE / 'source.csv')`



### `possible_count(rate, n)`

At least one integer count in the closed half-last-place interval.

### `candidates(table, ms, occupied, columns)`



### `check_totals(table, half, prior)`



### `source_summary(rows, table, refs)`



### `variance_comparison(z, table)`

Figs. 6-10. Apply the same per-method conversion to all 12 exposure bins.

### `variance_comparison.add(fill, v, k, ms, value, ref)`



### `conditional_rates(k, v0, v1)`



### `theoretical_curves()`



### `run(inputs)`



### `main()`



## [detection_joint.py](scripts/detection_joint.py)

Gaussian compatibility diagnostics, never an empirical ROC (stdlib only).

### `read_csv(path)`



### `intersect(intervals)`

Preserve reversed endpoints for an empty intersection.

### `interval_record(interval)`



### `probability_band(probability, scale)`



### `threshold_band(mean, sd, band, kind)`



### `tails(mu0, sd0, mu1, sd1, threshold)`



### `signal_band(fp_band, fn_band, variance0, variance1)`

Exact extrema over rectangular probability and variance bands.

### `load_inputs()`



### `evaluate()`



### `main()`



## [detection_mixture.py](scripts/detection_mixture.py)

Fixed-score joint FP/FN convex-hull diagnosis; Python 3.11 standard library.

### `npy(blob)`

Read only fixed one-dimensional numeric NPY; never deserialize objects.

### `cross(a, b, c)`



### `append_chain(chain, p, sign)`



### `hull(points)`

Input lexicographically sorted by (-FP,FN); preserve cut indices.

### `projection(polygon, box)`

Separating-axis certificate, or None for intersecting closed polygons.

### `intersection(polygon, box)`

Clip carrying convex weights; return replayable mixture or separation.

### `read_csv(path)`



### `analyse(z, old, refs)`



### `main()`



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

## [detection_replay.py](scripts/detection_replay.py)

Compare full 100-frame runs with Fig. 6, 7, 10 and 11, arXiv:2409.16856v1.

### `write(path, data)`



### `table(path, rows)`



### `stats(scores, y)`



### `reduce_frames(cache)`



### `references()`



### `evaluate(rows)`



### `main()`



## [detection_scale_bounds.py](scripts/detection_scale_bounds.py)

Can a single nonnegative variance multiplier meet every original stroke?

### `intersect(values)`



### `compare(reference)`



## [detection_threshold.py](scripts/detection_threshold.py)

Joint FP/FN test for Winklmann et al. Fig. 11, at fixed simulated scores.

### `crossing(mu0, sd0, mu1, sd1)`

Equal-prior log density ratio is strictly decreasing between means.

### `crossing.ratio(x)`



### `pack(scores, labels, old)`

Retain class order, tie barriers and enough information to verify both cuts.

### `records()`



### `archive(directory, dest, old)`

Optional rebuild from the two full runs, with no resampling.

### `rates(y, ties)`

As threshold increases, empty sites remove FPs and occupied sites add FNs.

### `distance(counts, totals, target, scale)`



### `compare(data, ref, old, v, ms)`



### `main()`



## [detection_variance.py](scripts/detection_variance.py)

Compare archived estimator variances to arXiv:2409.16856v1 Figs. 6–10.

Use read_detection_variance.py to extract the 192 reference values. Both
Gauss–Newton variants use the same Fig. 10. Keep the two SR settings separate.
For each method fit the slope b of the two class means' difference against
seconds through the origin. Multiply both class variances by (2881/b)^2.
The paper gives the photoelectron rate but not the full scaling procedure.
Report per-exposure normalization and the GN camera gain as sensitivities.

### `canonical_exposure(value) -> float`



### `_valid_float(value, name)`



### `load_reference(path: Path) -> list`

Read and validate the Fig. 6-10 reference CSV (192 rows).

### `load_reference._float(name, minimum)`



### `review_sr_npr(detection_records: list, phase_records: list) -> dict`

Compare the second run's sr_npr with the first run's on identical frames.

### `gather_variants(detection_records: list, phase_records: list) -> dict`

Index both archives by (algorithm, exposure) and select the 9 variants.

### `compute_variant_model(variant_info: dict) -> dict`

Origin-slope calibration (main scale) plus per-exposure sensitivities.

### `within_half_width(main_var: float, paper: float, tolerance: float) -> bool`

True when the main variance estimate lies inside the line half width.

### `build_rows(reference: list, models: dict) -> tuple`

Return (rows, curves).  One row per reference point per archive variant.

### `verify_gn_direct_variance(variants: dict) -> dict`

For GN variants, check stored ADU^2*0.11^2 equals the archived e^-2.

### `_to_csv_value(value)`



### `_display_path(path: Path) -> str`



### `_assert_no_nonfinite(obj, path='')`



### `main(argv=None) -> None`



### `main.resolve(path)`



### `main.sha256(path)`



## [detection_window.py](scripts/detection_window.py)

Paired Gauss-Newton window diagnostic on retained simulated test images.

### `load_frames(directory)`



### `slopes(ms, delta_adu)`



### `run(data, width, reference)`



### `main()`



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



## [ensemble_edges.py](scripts/ensemble_edges.py)



### `npy(data)`



### `load(path)`



### `masks()`



### `component(x)`



### `compare(n, b, lo, hi, ids, h)`



### `analyze(a)`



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



## [ensemble_holdout.py](scripts/ensemble_holdout.py)

Anteneh v4 Fig. 5: paired single-network and ensemble errors under new trajectory sampling.

### `old_metrics()`

Load the previously evaluated pointwise RMSE and population variance pairs.

### `moments(blocks)`

Each 100-row block holds the residual mean and second moment for both models.

### `scores(blocks)`



### `paired_intervals(arrays, repeats=REPEATS)`

Resample the same blocks for all predictors, separately within each detuning.

### `summarize(values)`



### `decomposition(blocks)`

Post-hoc differences in mean squared error, averaged over detunings.

### `run(archive, output)`



## [ensemble_holdout_plot.py](scripts/ensemble_holdout_plot.py)

Plot Fig. 5 single vs ensemble differences on both sets of trajectories.

### `plot(folder)`



## [ensemble_holdout_sim.py](scripts/ensemble_holdout_sim.py)

Frozen Fig. 5 inference on a common independent set of quantum trajectories.

### `read(path)`



### `local_models(studies, weights, export)`

Load all final selected models; optionally export only their numeric local states.

### `models(source, mlruns, studies, weights, output)`

Reuse pinned upstream model classes and the published noisy-label pair.

### `simulate_set()`

Preserve the common trajectory order across all networks.

### `infer(nets, x, kernel)`

Check the histogram shortcut, then keep paired error moments for every 100 rows.

### `main()`



## [ensemble_majority.py](scripts/ensemble_majority.py)

Recount Anteneh Fig. 5a wins and bound fixed-model wins jointly.

### `win_bounds(lower, upper)`

A strict win requires a negative ensemble-minus-single gap.

### `simultaneous(mse, repeats=REPEATS, seed=SEED)`

Paired block bootstrap for RMSE gaps, with a fixed delta-method scale.

mse axes are group, detuning, single/ensemble, and aligned block.

### `verify_points(old, fresh)`

Compare all published rows, including order, model identity and differences.

### `run(output)`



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



## [ensemble_seeds.py](scripts/ensemble_seeds.py)

Compare the released and retrained estimators on Anteneh v4, Fig. 5.

### `compare(values, logged)`



### `repeated(rows)`



### `validate(study, scores)`



### `failure_cost(study)`



### `estimates(scores)`



### `run(archive, output, plot=False)`



### `draw(values, path)`



## [ensemble_seeds_train.py](scripts/ensemble_seeds_train.py)

Repeat Anteneh Fig. 5 selection only, using the archived trainer and test split.

### `manifest()`



### `write(path, data)`



### `prepare(work, evaluate)`



### `train(work, workers)`



### `replay_failure(work)`

Compare the two operators through the failed epoch, without saving new weights.

### `evaluate(work, archive)`



## [ensemble_selection.py](scripts/ensemble_selection.py)

Recompute Anteneh v4 comparisons from saved model statistics and figure measurements.

### `read(path)`



### `distance(panel, crb, values, calibration, key='hull')`



### `agreement(a, limit)`



### `posterior_metrics(data, markers, crb)`



### `budget(study)`



### `model_metrics(z, log, ref)`



### `reference(c)`



### `panel_metrics(markers, root)`



### `write_table(path, fields, rows)`



### `table(path, details)`



### `evaluate(root, output)`



## [ensemble_selection_digits.py](scripts/ensemble_selection_digits.py)

Measure Anteneh v4 Figs. 3a, 6–7, 9–10 directly in original raster coordinates.

### `figure(pdf, page, size)`



### `rings(im)`



### `dots(im, panel)`



### `dots.boundary(coords)`



### `additional(pdf, old)`



### `additional.rasters(path)`



## [ensemble_selection_eval.py](scripts/ensemble_selection_eval.py)

Hold-out inference and posterior calculation. Run 'author' then 'fresh'.

### `read(path)`



### `inputs()`



### `duplicates(x)`



### `duplicates.rows(a)`



### `bayesian(x, y, idx, work)`



### `mixture(components)`



### `networks(folder, selection)`



### `predict(nets, x, y, kernel, idx, density)`



### `selection(folder)`



### `diagnose(work, condition, seed)`



### `main(mode, work, output)`



## [ensemble_selection_mass.py](scripts/ensemble_selection_mass.py)

Measure how much probability falls outside the finite fidelity grid.

### `measure(work, output)`



## [ensemble_selection_native.py](scripts/ensemble_selection_native.py)

Native training probes and same-seed recovery of a nonfinite ensemble member.

### `replay(work, condition, seed, index, duration, retry=False)`



## [ensemble_selection_plot.py](scripts/ensemble_selection_plot.py)

Plot per-seed RMSE and the released ensemble's posterior comparison.

### `plot(root)`



## [ensemble_selection_shift.py](scripts/ensemble_selection_shift.py)

Regenerate all 5 x 40 x 10000 trajectories and separate v4 Fig. 6 uncertainties.

### `main(work, output)`



## [ensemble_selection_train.py](scripts/ensemble_selection_train.py)

Fresh Optuna searches for Anteneh Figs. 3–5. This module never opens the test set.

### `verify()`



### `data(condition, split)`



### `propose(trial)`



### `fit(params, seed, splits, kernel, path, trial=None, duration=None)`



### `search(job)`



### `search.trained(name, p, index, **kwargs)`



### `search.objective(trial)`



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



## [fisher_curves.py](scripts/fisher_curves.py)

Independent comparison of the two paper fits for arXiv:2409.16856v1 (p. 5, Fig. 5 and text before Eq. 10).

Input: ``results/author-fisher-refined-20261102/metrics.json``, produced offline
by ``scripts/atom_fisher.py`` with the public camera configuration (gain = 0.11
e-/ADU, readout sigma = 4 ADU, background = 0.216 e-/px/s).  That file stores,
for every dose k = 1..240 e- and neighbourhood NN/SN/AN, the empty- and
occupied-site amplitude variance lower bounds of two kinds:

  * crb    -> ``crb_variance_e2``                     (25 unknown amplitudes)
  * known  -> ``known_other_amplitudes_variance_e2``  (only the centre unknown)

This script does not rebuild the Fisher matrices.  It starts from those stored
variances and, for every dose, independently:

  1. solves the equal-prior Gaussian intersection N(0, v0) vs N(k, v1) for both
     variance kinds and keeps the threshold minimising (FP + FN) / 2, where
     FP = Q(t / sqrt(v0)) and FN = Phi((t - k) / sqrt(v1));
  2. verifies the CRB-kind result against the ``gaussian_classification`` values
     already stored by the original script (neighbourhoods NN, SN, AN); the two
     calculations must agree to 1e-9 absolute;
  3. compares the SN occupied variance and the SN intersection threshold with
     the two paper fits
        V_paper(k) = 4.183*k**0.896 + 31.618,
        T_paper(k) = 0.391*k**0.951 + 2.160,
     and records how the difference evolves with dose;
  4. evaluates the change in conditional FP/FN when the paper threshold fit, or
     the threshold implied by the paper variance fit, is used instead of the
     local optimum.

The Gaussian classification is an additional modelling assumption; it is NOT a
CR bound that holds for every detector.  ``paper_reproduced`` is false: the
public camera configuration is not confirmed to be the configuration behind the
paper figures.  Only the Python standard library is used, the output is
deterministic, and no network access is made.

Agreed scope of this comparison
  metrics : local SN occupied variance (crb and known) and Gaussian intersection
            threshold, conditional FP/FN, versus the two paper fit curves;
  baseline: the two paper fit formulas and the stored ``gaussian_classification``
            of the input file;
  tolerance: 1e-9 absolute for the original-implementation verification; the
            paper-fit curves are reported as a comparison and are not judged
            reproduced;
  budget  : all 240 doses, one deterministic pass, no resampling, no training;
  selection: every dose is included; the intersection search also considers the
            always-empty / always-occupied limits.

Usage (run from the direction directory):
  python3 scripts/fisher_curves.py --output results/fisher-curves-20261215/metrics.json

### `paper_variance_fit(k: float) -> float`



### `paper_threshold_fit(k: float) -> float`



### `tail_probability(t: float, variance: float) -> float`

Q(t/sqrt(v)) = 0.5*erfc(t/sqrt(2v)) for N(0, v).

### `intersection(mean: float, v0: float, v1: float) -> dict`

Equal-prior Gaussian intersection N(0, v0) vs N(mean, v1).

A finite threshold is a root of the density-equality equation
(1/sqrt(v0))*exp(-t^2/(2 v0)) = (1/sqrt(v1))*exp(-(t-mean)^2/(2 v1)),
equivalently the quadratic a*t^2 + b*t + c = 0 with
    a = 1/v0 - 1/v1, b = 2*mean/v1, c = -mean^2/v1 - log(v1/v0).
The threshold minimising (FP + FN) / 2 is kept; the always-empty and
always-occupied limits are also candidates, as in the original
``atom_fisher.normal_threshold``.  This is an independent stdlib
reimplementation (quadratic formula instead of numpy roots).

### `_verify_one(record, neighbours, kind, key)`

Independent CRB/known intersection vs the stored gaussian_classification.

### `build(records)`

Return (verification, paper_field, summary, impact_stat, sn_rows).

### `build.worst(values)`



### `build.worst_rel(values)`



### `main(argv=None) -> None`



### `main.resolve(p: Path) -> Path`



## [fisher_joint.py](scripts/fisher_joint.py)

Joint diagnostic of the two SN paper fits for arXiv:2409.16856v1 (p. 5, Fig. 5).

The earlier ``fisher_curves.py`` comparison showed, for every dose k = 1..240 e-,
that the local SN occupied variance bounds (crb and "known" variants) are below
the paper variance fit ``V_p(k) = 4.183*k**0.896 + 31.618`` and that the local
Gaussian intersection thresholds are below the paper threshold fit
``T_p(k) = 0.391*k**0.951 + 2.160``.  That left the Fig. 5 gap unexplained.

This script treats the two paper fits as one joint statement of an equal-prior
Gaussian classification model ``N(0, v0)`` (empty) vs ``N(k, V_p)`` (occupied)
whose single threshold is ``t = T_p``, and back-calculates the empty-site
variance ``v0`` that makes ``t`` a density-equality point:

  (1/sqrt(v0)) exp(-t^2/(2 v0)) = (1/sqrt(V_p)) exp(-(t-k)^2/(2 V_p))
  <=>  log(y) + 1/y = log(V_p/t^2) + (t-k)^2/V_p,   y = v0/t^2.

The right-hand side ``C`` determines the case:

  * C  <  1        -> no positive empty variance realises t in this model;
  * C  ~  1        -> double root  v0 = t^2;
  * C  >  1        -> two positive branches  v0_low < t^2 < v0_high.

For every dose and branch the script then checks whether ``t = T_p`` is the
optimal *single* threshold of that model (the candidate that minimises
(FP + FN) / 2 over all density-equality roots and the always-empty /
always-occupied limits), records the other density-equality root, compares the
back-calculated branches point-by-point with the archived SN empty-site CRB and
known variances, and separately evaluates the "replace only the occupied
variance" prediction ``t_pred`` obtained from the archived empty variance plus
the paper occupied variance fit.

None of this changes the threshold, tunes parameters, or asserts that the two
paper fits should be mutually consistent: at doses where no solution exists that
inconsistency is reported as such.  The diagnostic is a Gaussian-classifier
interpretation. A separate comparison uses all visible colored markers of Fig. 5.

Agreed scope
  metrics : back-calculated empty variance branches from the two paper fits,
            optimal-single-threshold check, branch-vs-archived-empty comparison,
            and the replace-occupied-variance prediction, for all 240 doses;
  baseline: paper fits ``V_p`` and ``T_p`` and the archived ``author-fisher-
            refined`` variances (crb + known);
  tolerance: solution cases use |C - 1| <= 1e-12; the optimality check uses a
            relative threshold tolerance 1e-6 (abs 1e-9); otherwise all values
            are reported numerically, not judged reproduced;
  budget  : 240 doses, one deterministic pass, no resampling, no training,
            Python standard library only;
  selection: every dose; each dose contributes its two branches (or the
            no-solution / double-root case).

Usage (run from the direction directory):
  python3 -B scripts/fisher_joint.py --output results/fisher-joint-20261215/metrics.json

### `paper_variance_fit(k: float) -> float`



### `paper_threshold_fit(k: float) -> float`



### `tail_probability(x: float, variance: float) -> float`

Q(x/sqrt(v)) = 0.5*erfc(x/sqrt(2v)) for N(0, v).

### `log_tail(x: float) -> float`

log Q(x) for a standard normal, underflow-safe for large positive x.

### `_logsumexp(a: float, b: float) -> float`



### `_H(y: float) -> float`



### `_solve_left(c: float) -> float`

Solve log(y) + 1/y = c for y in (0, 1]; H strictly decreasing there.

### `_solve_right(c: float) -> float`

Solve log(y) + 1/y = c for y in [1, inf); H strictly increasing there.

### `back_calculate_empty_variance(mean: float, occupied_variance: float, threshold: float) -> dict`

Return the empty variances that make *threshold* a density-equality point.

Cases: ``no_solution`` (no positive v0), ``double_root`` (v0 = t^2),
``two_roots`` (v0_low < t^2 < v0_high).  ``branches`` holds the positive
v0 values in increasing order ([] / [t^2] / [v0_low, v0_high]).

### `_density_roots(mean: float, v0: float, v1: float) -> list`

Real thresholds where the N(0,v0) and N(mean,v1) densities are equal.

### `optimal_single_threshold(mean: float, v0: float, v1: float) -> dict`

Best single threshold for equal-prior N(0,v0) vs N(mean,v1).

Candidates are all real density-equality roots plus the always-empty
(threshold +inf) and always-occupied (threshold -inf) limits.  The
minimiser of (FP + FN) / 2 is kept; exact double ties are broken by a
log-space error estimate so that exponentially small tails are handled
without underflowing to zero.

### `_paper_single_row(k: float, v0_crb: float, v0_known: float, v1_crb: float, v1_known: float) -> dict`

Evaluate the joint diagnostic for one dose.

### `_paper_single_row.analyse(v0)`



### `_paper_single_row.ratio(v0, archived)`



### `build(records) -> tuple`

Return (rows, summary) for the 240 doses of the SN neighbourhood.

### `build.track(values, arr)`



### `build.unbounded()`



### `figure5(records)`

Forward estimates use only archived variances and the read-off dose.

### `main(argv=None) -> None`



### `main.resolve(p: Path) -> Path`



## [plot_detection_aperture.py](scripts/plot_detection_aperture.py)

Plot the change of PSF window at fixed input frames, with signed errors.

### `rows(file)`



### `plot(folder)`



## [plot_detection_background.py](scripts/plot_detection_background.py)

Compare Fisher predictions across all neighbours and both signal classes.

### `plot(folder)`



## [plot_detection_half.py](scripts/plot_detection_half.py)

Plot the exact five series used in Fig. 11 and the two simulated loadings.

### `plot(folder)`



### `plot_theory(folder)`



## [plot_detection_replay.py](scripts/plot_detection_replay.py)

Plot Fig. 6, 7, 10 paper markers against the full-budget replay.

### `plot(source, output)`



## [plot_detection_variance.py](scripts/plot_detection_variance.py)

Winklmann et al., Figs. 6–10. Each trace covers twelve exposure settings.

### `draw(data, output)`



## [plot_zhou_em.py](scripts/plot_zhou_em.py)

Plot the published and recomputed readout data for Zhou et al. Fig. 3.

### `plot(folder)`



## [projection_rounding.py](scripts/projection_rounding.py)



### `solve(e, f, a)`



### `analyze(data)`



### `main()`



## [read_detection_half.py](scripts/read_detection_half.py)

Extract Figs. 5-11 data and validate plot selections from arXiv:2409.16856v1.

### `extract(src, dest)`



## [read_detection_replay.py](scripts/read_detection_replay.py)

Additional vector paths in Fig. 6 and 7. Retain off-axis data separately.

### `extract(svg)`



### `extract.pairs(p)`



### `main()`



## [read_detection_variance.py](scripts/read_detection_variance.py)

Read the matching curves in Figs. 6–10 of arXiv:2409.16856v1, pages 6–7.

### `curves(svg)`



### `read(pdf, output)`



## [replay_detection_frames.py](scripts/replay_detection_frames.py)

Regenerate the original 20 calibration and 100 held-out images per exposure, checking every hash.

### `block(args)`



### `main()`



## [replay_unsupervised.py](scripts/replay_unsupervised.py)

Run the Fig. 7 unsupervised Wiener variant on the same regenerated frames.

### `run(task)`



## [replay_wiener.py](scripts/replay_wiener.py)

Paired comparison across the six fixed Wiener balances in Table I.

### `one(args)`



### `paired(rows)`



### `compare(rows)`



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

## [sample_detection_aperture.py](scripts/sample_detection_aperture.py)

Rebuild the 50% frames, independently checking each image before fitting.

### `batch(args)`



### `main()`



## [sample_detection_half.py](scripts/sample_detection_half.py)

Recreate twelve exposure settings with the public optical simulator and 50% loading.

### `batch(args)`



### `main()`



## [summarize_author_detection.py](scripts/summarize_author_detection.py)

Summarize saved author-simulator images; never resample or choose thresholds.

The primary error rates retain separate empty/occupied denominators. Zero
observed errors are plotted at zero, not replaced with a pseudocount. Site
errors need not be independent, so no binomial confidence interval is implied.

### `main()`



## [zhou_em.py](scripts/zhou_em.py)

Zhou Fig.3 public-data audit; standard library only, no fitted target inputs.

### `rows(name, source=SOURCE)`



### `logpmf(n, alpha, beta)`

Gamma(shape alpha, rate beta) mixed Poisson.

### `posterior(counts, grid, dark, bright)`



### `update(counts, ell, dark, bright)`



### `distance(p, q, grid)`



### `fidelity(a, b)`



### `slope(x, y)`



### `calculate(source=SOURCE)`



### `main()`



## [zhou_rabi.py](scripts/zhou_rabi.py)

Independent standard-library sin^2 Rabi fits for Zhou et al. Fig. 3a.

### `normalize_phase(phase)`

Map a sin^2 phase (period pi) into (-pi/2, pi/2].

### `_solve_linear(matrix, rhs)`



### `project(points, frequency, weighted=False)`

Eliminate offset/cos/sin analytically at fixed population frequency.

### `_parameters_from_coefficients(frequency, coefs, nyquist)`



### `_refine(points, seed_frequency, seed_loss, step, nyquist, weighted)`



### `fit(points, weighted=False)`

Fit one exposure/method group on its uniform time grid.

### `read_data_points(path)`

Read only data_point rows, grouped in first-seen order.

### `read_author_parameters(path)`

Read fit_parameter rows; call only after independent fits finish.

### `_comparison_rows(rows, exposure, method, window, weighting, fit_result, author, formal_baseline)`



### `run(input_dir=None)`



### `main()`



## [zhou_ramsey.py](scripts/zhou_ramsey.py)

Independent standard-library variable-projection Ramsey fits (Fig. 4).

### `read_points(path)`



### `solve(matrix, rhs)`



### `project(points, f, g, weighted=False)`



### `fit(points, weighted=False)`



### `run(input_dir=None)`



### `main()`
