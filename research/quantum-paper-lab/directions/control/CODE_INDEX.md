# 实验控制与自动优化：代码目录

![实验控制与自动优化的计算模块如何从输入得到指标](figures/code-index.svg)

由总仓库 `scripts/render_code_index.py` 生成；不包含第三方源码和测试。

[方向说明](README.md) · [论文清单](PAPERS.md) · [运行记录](RESULTS.md)

## [adesso_extremal_entanglement.py](scripts/adesso_extremal_entanglement.py)

Adesso, Serafini & Illuminati, PRA 70, 022318 (2004): extremal entanglement and mixedness in continuous variable systems.

### `cm_from_standard(a, b, cp, cm)`

4x4 CM in (Q1, Q2, P1, P2) ordering (vacuum = 1).

### `sympl_and_pt_min(cm)`

Symplectic eigenvalues (nu_-, nu_+) and minimum PT symplectic eigenvalue (vacuum = 1).

### `gmems_params(mu1, mu2, mu)`

Eqs. (62)-(64): maximally entangled state for fixed global and marginal purities.

### `glems_params(mu1, mu2, mu)`

Eq. (67): minimally entangled state for fixed global and marginal purities (nu_- = 1, nu_+ = 1/mu).

### `gmemms_max_mu(mu1, mu2)`

Eq. (70): maximal global purity for fixed marginal purities.

### `classify_purity_region(mu1, mu2, mu)`

Table I classification of two-mode Gaussian states by (mu1, mu2, mu).

### `thermal_damping_evolution(r, n_th, gamma_t)`

Eq. (71): sigma(t) = exp(-Gamma*t)*sigma_r + (1-exp(-Gamma*t))*sigma_{n,n} (vacuum=1 units).

### `run(output, plot=False)`



## [adesso_gaussian_ordering.py](scripts/adesso_gaussian_ordering.py)

Adesso & Illuminati, PRA 72, 032334 (2005): Gaussian measures vs negativities ordering of two-mode Gaussian states.

### `cm_params(s, d, g, lam)`

Eqs. (32)-(33): standard-form covariances (a, b, c+, c-) for purity parameters (s, d, g).

### `cm_4x4(a, b, cp, cm)`

Return CM in (Q1, Q2, P1, P2) ordering (vacuum = 1).

### `gmems_opt_m(s, d, g)`

Eq. (41): closed-form optimal single-mode determinant for GMEMS (lambda=+1).

### `rim_m(a, b, cp, cm)`

Wolf rim minimum, with the rank-one GLEMS limit treated as a segment.

### `rim_m.determinant(t)`



### `glems_opt_m(s, d, g)`

Use the rank-one segment for GLEMS, including the low-g branches.

### `numerical_gmems_glems_m(s, d, g)`

Wolf minimization for both extremal covariances.

### `ordering_region(s, d, g)`

Figure 2 regions from Eqs. (34)–(36) and (42).

### `formation_bits(nu)`

Pure-state entropy at the given PT minimum, or zero for nu >= 1.

### `is_physical(s, d, g)`



### `run(output, plot=False)`



## [adesso_multipartite_cv_entanglement.py](scripts/adesso_multipartite_cv_entanglement.py)

Adesso, Serafini & Illuminati, PRL 93, 220504 (2004): multipartite CV entanglement scaling.

### `ghz_block_params(b, n_modes)`

Pure fully symmetric (N+1)-mode GHZ CM parameters: beta = diag(b,b), eps = diag(e1,e2).

### `sympl_eigs(cm)`

Symplectic eigenvalues of a 2n x 2n CM in vacuum=1 units.

### `direct_log_negativity(cm, n_pt=1)`

Exact log-negativity (natural log) from the PT symplectic spectrum.

### `ghz_covariance(b, n_modes)`



### `localized_log_negativity(b, e1, e2, k)`

Two-mode PT invariants for the first mode and the collective mode of the other K.

### `run(output, plot=False)`



## [adesso_optimal_teleportation.py](scripts/adesso_optimal_teleportation.py)

Adesso & Illuminati, PRL 95, 150503 (2005): optimal CV teleportation fidelity.

### `db_to_r(db)`



### `r_to_db(r)`



### `eta_n(N, r, n1=1.0, n2=1.0)`

Eq. (fidn): generalized symplectic eigenvalue of the localized pair.

### `fidelity_opt(N, r, n1=1.0, n2=1.0)`

Eq. (fiopt2) / Eq. (fidn): optimal coherent-state teleportation fidelity.

### `phi_2(r_bar, d, n1=1.0, n2=1.0)`

Eq. (fidd): quadrature-noise product for the two-user protocol.

### `d_opt_2(n1=1.0, n2=1.0)`

Optimal squeezing asymmetry d = (r1 - r2)/2 for N = 2.

### `g_opt_n(N, r_bar, n1=1.0, n2=1.0)`

Eq. (gopt): optimal classical gain for the N-user network.

### `d_opt_n(N, r_bar, n1=1.0, n2=1.0)`

Eq. (dopt): optimal resource asymmetry for the N-user network.

### `p_tot_variance(N, r_bar, d, g, n1=1.0, n2=1.0)`

Eq. (avrel): variance of p_k + p_l + g sum_{j!=k,l} p_j.

### `fidelity_equal_squeezers(N, r)`

Resource built from N equally squeezed single-mode states (van Loock & Braunstein).

### `entropy_f(x)`

f(x) = (1+x)^2/(4x) log[(1+x)^2/(4x)] - (1-x)^2/(4x) log[(1-x)^2/(4x)].

### `entanglement_of_formation_symmetric(eta)`



### `entanglement_of_teleportation(N, r, n1=1.0, n2=1.0)`

Eq. (et): E_T = max{0, (1 - eta_N)/(1 + eta_N)}.

### `contangle_from_et(et)`

Residual CV tangle E_tau as a function of E_T (three-mode pure symmetric states).

### `parse_eps(tar_path)`



### `load_reference(source=None)`



### `run(output, source=None, plot=False)`



## [adesso_scaling.py](scripts/adesso_scaling.py)

Read both figures of quant-ph/0406053v2 and test the multipartite scaling laws.

### `extract(source)`



### `extract.points(i)`



### `project(p, x, y, z)`



### `calibrate(grid, ticks)`



### `read_edge(p, base, top)`



### `ghz_en(b, n, k)`

N is the number of modes other than the first. Keep the same parent for each K.

### `fig2_theory(modes, series, b=1.5)`



### `read_bars(data)`



### `purity_bounds(a, c, d)`

Ref. [8]: a,c,d are inverse marginal and global purities of the equivalent pair.

### `purity_bounds.negativity(delta)`



### `mixed_case(n, b, bath)`



### `mixed_case.spectrum(sign)`



### `write_rows(out, name, rows)`



### `plot_results(out, curves, bars)`



### `run(output, source=None, plot=False)`



### `run.summary(rows, tol)`



## [adesso_teleportation.py](scripts/adesso_teleportation.py)

quant-ph/0412125v4. Compare the N-splitter, printed formulas and nine EPS paths.

### `read_eps(path)`



### `axis_map(ticks, limits, fit)`



### `offset(n, r, resource)`



### `splitter(n)`



### `covariance(n, r, d, n1=1.0, n2=1.0)`



### `covariance.quad(sign)`



### `noise(x, p, g)`



### `fidelity(vx, vp)`



### `theory(n, r, resource)`



### `compare(row, fit=False)`



### `write_rows(path, rows)`



### `pt_min(x, p)`



### `network_case(n, r, n1=1.0, n2=1.0)`



### `residual(db)`



### `inset_case(db)`



### `boundaries()`



### `boundaries.level(db)`



### `summarize(rows)`



### `summarize.group(pts)`



### `thermal_example()`

Special case with a pure collective mode. The tail bound requires exact vacuum support.

### `make_plot(path, rows, inset)`



### `run(output, eps=None, plot=False)`



## [adesso_window.py](scripts/adesso_window.py)

Bound the three-mode counterexample window in quant-ph/0412125v4.

### `evaluate(r)`



### `summarize()`



### `main()`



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

## [asenjo_quasi_1d_green.py](scripts/asenjo_quasi_1d_green.py)

Asenjo-Garcia, Hood, Chang & Kimble, PRA 95, 033818 (2017): atom-light interactions in quasi-1D nanostructures.

### `fano_t13(delta, j1d, g1d, gp)`

Eq. (13): exact single-atom transmission amplitude t/t0.

### `fano_t14(delta, j1d, g1d, gp)`

Eq. (14): Fano lineshape formula (using gp for the non-guided single-atom decay).

### `waveguide_g(N, d_over_lambda, g1d=1.0)`

g_ij = (i*Gamma_1D/2) exp(i*k_p*|x_i-x_j|) for a lossless 1D waveguide (T0=1).

### `trans_product(delta, eigvals, gp)`

Eq. (12): product over collective eigenvalues lambda_xi = J_xi + i*Gamma_xi/2.

### `trans_linear_system(delta, g_mat, gp)`

Forward transmission for ordered sites in a uniform lossless waveguide.

### `beer_lambert_t(delta, N, g1d, gp)`

Eq. (25): non-interacting transmission for N independent atoms.

### `pcw_toeplitz(N, kappa_d, jmax=1.0)`

Eq. (28): g = J_max * chi^{|i-j|} with chi = exp(-kappa_x*d).

### `pcw_tridiag_eigs(N, kappa_d, jmax=1.0)`

Eq. (29a): nearest-neighbor approximation eigenvalues.

### `run(output, plot=False)`



## [bell_trajectories.py](scripts/bell_trajectories.py)

Bell trajectories in Macchiavello, quant-ph/9807074v1.

### `step(state)`

Arithmetic in the input type, including exact rational boundary states.

### `value(state)`



### `circuit(weights)`

Opposite Rx rotations. Measure the target in each Bell product component.

### `read_eps(path)`



### `trajectory(initial, markers)`



### `simplex(n)`



### `infer(markers)`



### `grid(n=40)`



### `stationary()`



### `compare_circuits()`



### `plot(rows, path)`



### `write_csv(path, rows)`



### `run(output, source=None, draw=False)`



## [bennett_entanglement_concentration.py](scripts/bennett_entanglement_concentration.py)

Bennett, Bernstein, Popescu & Schumacher, PRA 53, 2046 (1996): concentrating partial entanglement by local operations.

### `entropy_ebits(c2)`

Eq. (4): E = -c^2 log2(c^2) - s^2 log2(s^2).

### `binomial_probs(n, c2)`

Eq. (6): p_k = C(n,k) (cos^2 theta)^(n-k) (sin^2 theta)^k.

### `schmidt_yield(n, c2)`

Eq. (8) divided by n: per-pair yield of concentrated ebits, (1/n) sum_k p_k log2 C(n,k).

### `procrustean_yield(c2)`

Procrustean filter M = diag(tan(theta), 1) on the larger component: yield = 2 min(c^2, s^2).

### `simulate_schmidt_projection(n, theta)`

Explicit 2^n-pair statevector projection onto Hamming weight k; verify Eq. (6) and max-entangled residual.

### `run(output, plot=False)`



## [birnbaum_blockade.py](scripts/birnbaum_blockade.py)

Birnbaum et al. (2005) — Cs F=4→5, two cavity modes and fixed-detuning g².

### `dipoles()`

Atomic basis g[-4:4], e[-5:5], with unit cycling matrix element (SI Eq. 1).

### `operators(cutoff, caps=None)`

Project onto n = n_z + n_y + excited <= cutoff, retaining both polarizations.

### `operators.restrict(*ops)`



### `levels(ops, excitation)`



### `stationary(ops, x, g, kappa, gamma, split=0.0, trap=0.0, *, refine=False, drive_mode='y', full_space=False)`

Solve the trace-constrained master equation in the probe frame (MHz).

### `write_csv(path, rows)`



### `spectrum(dest)`



### `valid(row)`



### `fixed_points(dest, figures)`



### `differences(rows, key, tol)`



### `scan(dest, figure)`



### `plot(path, rows)`



### `run(pdf, output)`



## [birnbaum_calibration.py](scripts/birnbaum_calibration.py)

Infer all peak-curve detunings within the fixed vertical image tolerance.

### `read(path)`



### `intervals(curve, target, tol=TOL)`

All closed x intervals where a piecewise linear curve is in target band.

### `b_union(point, a)`



### `feasible(points, a)`

Intersect union intervals in b; return a concrete witness if feasible.

### `merge(intervals_)`



### `solve(points, mode)`



### `calculate()`



### `main()`



## [birnbaum_delay.py](scripts/birnbaum_delay.py)

Finite-delay regression, Birnbaum et al., quant-ph/0507065v1 Fig. 6.

### `system()`



### `simulate()`



### `crossing(g)`



### `run(output)`



## [birnbaum_delay_area.py](scripts/birnbaum_delay_area.py)

按归档的图6及501点本地折线，计算g²=1穿越和有符号面积。

### `read_curve(path)`



### `crossings(t, y)`



### `integral(t, y, start, end)`



### `interp(t, y, x)`



### `summarize(t, y)`



### `main()`



## [birnbaum_fort.py](scripts/birnbaum_fort.py)

Birnbaum 2005 SI Fig. 2 black dashed zz, fixed corrected parameters.

H=g*V-x*g*N-split*n_y+trap*e*beta[abs(m)]
  +i*kappa*sqrt(.05)*(a_z.dag()-a_z); beta from SI Eq. (3).
Jumps: sqrt(2*kappa)*a_z,y and sqrt(2*gamma)*D_q.
No fitting, interpolation, training or model selection. N4 is predefined.

### `read_reference(path)`

Retain every vertex in input order, including seams at repeated x.

### `operators(label)`



### `physical(r)`



### `solve(x)`



### `relative_change(a, b)`



### `compare(points, states)`



### `write_outputs(output, points, states, reference_hash)`



### `run(reference, output, workers=4)`



### `main()`



## [birnbaum_grid.py](scripts/birnbaum_grid.py)

Diagnose whether Birnbaum Supplementary Fig. 1 zz detuning used a solver grid.

### `read_csv(path)`



### `infer_grid(xs, steps=(0.005, 0.0025, 0.001, 0.0005, 0.00025))`

Rank lattices from x coordinates alone; optimize phase and report errors.

### `affine(rows)`

Eliminate a shared intercept from |a*computed+b-paper| <= limit.

### `offsets(points, states)`

Finite diagnostic on existing states. Require full coverage at each shift.

### `load_states(path)`



### `compare(points, states, step)`



### `calculate(peaks)`



### `main()`



## [birnbaum_ideal.py](scripts/birnbaum_ideal.py)

Full red yz spectra, Birnbaum et al., Nature (2005), Supplement Fig. 1.

### `write_csv(path, rows)`



### `data(pdf=None)`



### `solve(x)`



### `check(row)`



### `refine_invalid(states)`

Keep first-pass states intact. Re-solve only the failed linear systems.

### `compare(points, states)`



### `main()`



## [birnbaum_normal.py](scripts/birnbaum_normal.py)

Geometric line-width diagnostic for the Birnbaum zz transmission peaks.

### `project(point, a, b)`

Return Euclidean distance, projected x and segment fraction.

### `nearest(point, curve)`

Project to a piecewise-linear curve; preserve which end was clipped.

### `read_csv(path)`



### `diagnose(points, curve)`



### `summary(rows)`



### `main()`



## [birnbaum_peak_nodes.py](scripts/birnbaum_peak_nodes.py)

Generate the two predetermined resonance-region grids for Supplement Fig. 1.

### `targets()`



### `generate(path)`



## [birnbaum_quantization.py](scripts/birnbaum_quantization.py)

Quantify detuning shifts needed by the fixed Fig. 1 peak criterion.

### `read(path)`



### `allowed(curve, y, tol)`

All x intervals on a piecewise linear curve satisfying |f(x)-y|<=tol.

### `ordered_witness(points)`

Greedily choose the least feasible x' in nondecreasing input-x order.

### `intersect_unions(first, second)`



### `nearest(x, intervals)`



### `calculate()`



### `main()`



## [birnbaum_signs.py](scripts/birnbaum_signs.py)

SI Eq. (3) remains primary; three other sign pairs are diagnostics only.

Offline replay: --states states.csv --output DIR/metrics.json.
Numerical run: --simulate --workers 4 --output DIR/metrics.json.
Only missing states are solved; archived standard values are never rerun.
No fitting, translation, interpolation or choice of signs by agreement.

### `key(r)`



### `state(r, mode, split=4.4, trap=-43.0)`



### `archives(red=RED, black=BLACK)`



### `required(points)`



### `read_states(path, expected)`



### `operators(model)`



### `solve(k)`



### `comparison(points, states)`



### `write_csv(path, fields, rows)`



### `run(output, states_path=None, simulate=False, workers=4)`



### `main()`



## [birnbaum_symmetry.py](scripts/birnbaum_symmetry.py)

Test reflection symmetry and a common zero-centered detuning grid.

### `clipped_abs(intervals)`



### `merge(pieces)`



### `edges_for(left, right)`



### `match_edges(edges, width, radius, strict=True)`

Minimal last node for each cardinality and right prefix, with back pointers.

### `max_matching(left, right, radius=math.inf)`



### `optimize(left, right)`



### `analyze(series, curve, tol)`



### `calculate()`



### `main()`



## [birnbaum_timing.py](scripts/birnbaum_timing.py)

Affine timing diagnosis of the archived Fig. 6 polyline; stdlib only.

### `merge(intervals)`



### `inverse(times, values, target, tolerance, window=None)`

All closed preimages, including flat segments; never extrapolate.

### `intersect(a, b)`



### `interpolate(times, values, t)`



### `clip(poly, c, d, e)`

Clip (scale, shift) polygon to c*scale+d*shift <= e.

### `affine(xs, bands, width=0)`



### `crossing(xs, ys)`



### `load()`



### `diagnose(times, values, ys, xs, width=0)`



### `run(output)`



## [birnbaum_width.py](scripts/birnbaum_width.py)

Local piecewise-linear geometry of Birnbaum Supplementary Fig. 1.

### `collapse(points)`



### `crossings(points, level, peak_x)`



### `envelope(points)`



### `width_witness(points, target)`

Move the top up and the shoulders down, or vice versa.
Only certify the width if replaying an explicit perturbation succeeds.

### `width_witness.evaluate(shift)`



### `peak_metrics(rows)`



### `main()`



## [birnbaum_wings.py](scripts/birnbaum_wings.py)

Outer-wing Poisson-background diagnostic for the Birnbaum red yz spectrum.

The archived ideal comparison (results/birnbaum-ideal-20261215) leaves eight
log10 g2 vertices outside the original half-linewidth on the two outer wings.
This script asks whether one non-negative independent Poisson background b,
added to the transmitted signal, can bring the paper g2 and transmission into
those limits simultaneously.  It only reads the archived steady states and
paper vertices and applies the analytic relations

    g'(b) = 1 + (g - 1) * (n / (n + b))^2
    T'(b) = (n + b) / 0.05

with n = <n_z> from the cutoff-4 steady state, g = the computed g2.  No master
equation is re-solved and the original pass/fail verdict is not changed.

### `read_csv(path)`



### `paper_interpolant(rows)`

Linear interpolant of the paper T curve from the ideal comparison rows.

### `paper_interpolant.interp(x)`



### `b_from_g2(n, g, target)`

b >= 0 such that g'(b) == target, or None when unreachable.

### `g2_feasible_b(n, g, paper_log, limit)`

Feasible b interval from the g2 band alone.

Returns (interval, (band_lo, band_hi)); interval is None when no b >= 0
brings g'(b) inside the band.  Monotonic direction follows the sign of
g - 1: for g < 1 (sub-Poisson computed wings) g' increases toward 1.

### `t_feasible_b(n, paper_t, limit)`

Feasible b interval from the transmission band alone, b >= 0.

### `direction_allowed(g, band)`

Whether a non-negative background can reach the g2 band from the
computed g.  For the sub-Poisson wings a background only raises g2.

### `interval(a, b)`



### `fin(v)`



### `analyze(comparisons, states)`



### `summarize(records)`



### `write_csv(path, records)`



### `main(argv=None)`



## [birnbaum_zz.py](scripts/birnbaum_zz.py)

Black dashed zz spectra, Birnbaum et al., Nature (2005), Supplement Fig. 1.

### `stationary(*args, **kwargs)`



### `valid(row)`



### `models(n)`



### `validate_groups(groups)`



### `extract_svg(svg)`

Preserve every seam; never interpolate across dashed paths.

### `curves(pdf, page)`



### `write_csv(path, rows)`



### `data(pdf=None)`



### `solve(x)`



### `check(row)`



### `refine_invalid(states)`

Keep first-pass states intact. Re-solve only the failed linear systems.

### `compare(points, states)`



### `main()`



## [bk_kernel.py](scripts/bk_kernel.py)

BK98 奇猫态的位移特征函数与相干态矩阵元传播。

### `fidelity(s, n)`



### `surface(width, m=1.5, ratio=H, mass=1)`



### `surface.w(x, p)`



### `conditional()`



### `column(w, u, n)`



### `column.y(p)`



### `run(output)`



## [bk_mesh.py](scripts/bk_mesh.py)

PRL 80, 869 (1998), Fig. 2. Separate wire sampling from Wigner normalization.

### `write_table(file, rows)`



### `spectrum(pdf, archive)`

Project onto the Figure 2 interior. No use of any simulated outlines.

### `mesh(s, factor, nx, n_p)`



### `mesh.point(i, j)`



### `wire(net, radius, half)`

Extrema of projected segments with circular ends inside each pixel strip.

### `photon_bound(s)`

At the origin the displacement channel maps number state n to 2(-q)^n/(pi b).

### `projected_bound(paper_row)`

Drop both positive peaks, use |cos|<=1 and bound the tilt by Cauchy-Schwarz.

### `run(output, pdf=None)`



### `plot(path)`



## [bk_noise.py](scripts/bk_noise.py)

Braunstein--Kimble (1998) 噪声强度与效率的误差界反演与交叉验证。

独立重算奇猫态 (α = 1.5i, φ = π) 经高斯传态通道卷积后的输出 Wigner 函数
与纠缠保真度 F_e，再对正文两项 F_e 与图 2(b) 中心读数的不确定度做误差界
反演：判断是否存在共用效率 η² 的量子与经典分支能同时解释
图 2(b) 中心、量子 F_e 与经典 F_e 三项。

只依赖 Python 标准库。输出确定性的 metrics.json 与 comparison.csv，
写入 --output 所在目录（自动建父目录）。本文件不读取论文目标值来调整分布
或参数；论文值与原图读数只在最后一步进入对照。

### `width(r, eta2=ETA2_PAPER)`

式 (5)–(8)：复位移噪声强度 s̄ = exp(−2r) + (1 − η²)/η²。

每个实正交分量的附加方差为其一半 s̄/2。η 是振幅效率，η² 才是量子效率。

### `fe_closed(s)`

式 (12) 闭式：奇猫态在带噪声传态通道下的纠缠保真度 F_e(s)。

### `center(s)`

式 (8) 高斯卷积后，输出 Wigner 函数在原点的值 W(0, 0; s)。

### `wigner_input(x, p)`

奇猫态 |α⟩ − |−α⟩ 的输入 Wigner 函数（真空单轴方差 1/4，g=2 约定）。

### `w_out_analytic(x, p, s)`

高斯卷积闭式：式 (8) 对奇猫态的直接积分结果。

### `gaussian_convolution(extent, step, s)`

用可分离的一维高斯核逐轴卷积，直接离散化式 (1)/(8) 的线性卷积。

核 G(x, p) = exp(−(x²+p²)/s)/(πs) 可分离成两个一维核
g(u) = exp(−u²/s)/√(πs)。对每个轴做一维求和，等效于二维卷积，
返回网格与卷积后的数组（不解更多闭式、不重新归一化）。

### `hermgauss(order)`

Gauss–Hermite 求积节点与权重（权重函数 exp(−x²)），Golub–Welsch。

用 Jacobi 旋转求对称三对角矩阵的特征系统：零对角、次对角 √(k/2)。
节点为特征值，权重为 √π 乘首个特征分量平方。纯 Python 实现。

### `fe_displacement(s, order=48)`

式 (11)：F_e = ∫d²ξ G_{s̄}(ξ) |χ_Win(ξ)|²，用 Gauss–Hermite 求积。

### `invert_decreasing(f, target, lo, hi)`

对递减函数 f 反演 target，返回 s 使 f(s) == target（f(lo)>target>f(hi)）。

### `invert_increasing(f, target, lo, hi)`

对递增函数 f 反演 target，返回 s 使 f(s) == target（f(lo)<target<f(hi)）。

### `_convolution_check(s_values)`

可分离高斯卷积对照闭式：返回最大绝对误差、重叠积分与输出积分。

### `_identify()`

误差界反演：给各可观测量赋不确定度并反演 s/(η, r)，再做交叉验证。

### `build_metrics()`

重算论文条件下的量，执行反演与交叉验证，返回 metrics 字典。

### `run(output)`



## [bk_projection.py](scripts/bk_projection.py)

BK98 图2：解析曲面的连续投影与归档轮廓比较；仅Python标准库。

### `wigner(x, p, s)`

式(8)分别卷积两相干峰及干涉项；积分为1，不读取图像。

### `golden(f, left, right, sign=1)`

sign=1求极小，−1求极大。

### `envelope(u, s, factor=1, coarse=128)`



### `envelope.f(p)`



### `read_archive(path=ARCHIVE)`



### `distances(source, target, segments=False)`

x有序；横向距离大于已有最近距离即可停止，精确遍历所有可能候选。

### `percentile(values, q=0.95)`



### `stats(ds, points)`



### `interpolate(points, subdivisions)`



### `compare(paper, calc, segments)`



### `run(output, archive=ARCHIVE, levels=(1, 2, 4, 8, 16, 32))`



## [bk_scale.py](scripts/bk_scale.py)

BK98图2共同显示标尺：固定点包含与解析区间必要条件。

### `feasible(lower, upper)`

z>=a*k+b、z<=c*k+d；消去z，k>=0。

### `square_bounds(lo, hi)`



### `cos_bounds(lo, hi)`



### `w_bounds(xl, xh, pl, ph, s)`

矩形上闭式各项的解析界，外扩1e-12吸收浮点舍入。

### `fixed_constraints(data)`



### `reverse_valley(scale_range, upper, target, nu=24, np=560)`

原图u=0谷底必须由±12列内某一点达到target−12。
每个矩形用v上界，全部矩形都不可行才严格排除。
x约束被放宽到外接矩形，只会增加可行性。

### `build()`



### `run(output)`



## [bk_view.py](scripts/bk_view.py)

BK98图2：单特征显示标定与留出轮廓；不改变归一Wigner。

### `calibrate(s, target)`

只读取中心下缘；factor是像素/W系数比，不乘物理态。

### `calibrate.bottom(k)`



### `necessary_interval(data, case, s)`

矩形外包：包含条件及中心反向可达条件，均只作必要条件。

### `score(paper, calc, omit_anchor=False)`



### `build()`



### `run(output)`



## [boozer_branching.py](scripts/boozer_branching.py)

Offline Fig.12a,b four-state solid lines, quant-ph/0309133v2 Eqs.1--6.

Continues scripts/boozer_recycling.py.  The prior main model suppressed only
one radiative branch.  This study adds two separate assumptions, listed
explicitly and never replacing multilevel treatments:

  * fixed_total: the suppressed amount is transferred to the other decay
    branch of the same excited level, so the total radiation width of that
    level stays gamma;
  * scale: a common intensity calibration factor applied to both I4 and I3
    (I4=13*s, I3=9*x*13*s/7).  The paper quotes an intensity uncertainty of
    about a factor of two, so only s in {0.5,1,2} are evaluated; no fitting.

Both panels use the same four-state prediction; no experimental scatter.
Resonant f=1; gamma/(2pi)=2.6 MHz; couplings sqrt(I3), sqrt(I4),
(16/2.6)*sqrt(n+1); D[L]=2LrhoLdagger-{Ldagger L,rho}.  Fig.12c-f and
Figs.13/14 require multilevel models and are not covered.

### `rates(channel, branch, suppression=0.07)`

Return RATES with the selected radiative branch suppressed.

suppress_only scales only that branch (previous model).  fixed_total
also adds the removed amount back to the other branch of the same
excited level, keeping that level's total radiation width at gamma.

### `quantum(i3, *, i4=13.0, channel='body_e4_g3', branch='suppress_only', suppression=0.07, kappa_mhz=4.2, nmax=8)`

Return n itself and diagnostics; nmax is the inclusive cutoff.

### `quantum.couple(i, j, v)`



### `read_reference(path)`



### `physical(a)`



### `compare(reference)`



### `main(argv=None)`



## [boozer_coherence.py](scripts/boozer_coherence.py)

Feasibility of an arbitrary two-polarization coherence term (stdlib only).

### `quadratic_intervals(a, b, c, sense)`

Intervals on s>=0 satisfying a*s**2+b*s+c >=0 (or <=0).

### `quadratic_intervals.value(x)`



### `intersect(left, right)`



### `point_intervals(row, tol=TOL)`

Feasible s=sqrt(w/(1-w)); phase and coherence magnitude are free.

### `intervals_to_w(parts)`



### `json_intervals(parts)`



### `analyze(rows)`



### `norm_coherence_needed(row, tol=TOL)`



### `main(output)`



## [boozer_curves.py](scripts/boozer_curves.py)

Digitize Boozer Figs. 2, 4–6, 9, 11 from the v2 PDF (pdftocairo 26.06).

### `populations(start, step)`



### `triplet(start)`



### `pair(start, names)`



### `display(panel, y)`



### `full_scale(panel)`



### `extract(pdf)`



## [boozer_dark.py](scripts/boozer_dark.py)

Boozer quant-ph/0309133v2 Sec. V local spin dark-state check (stdlib only).

### `_fact(n)`



### `_cg(j1, m1, j2, m2, J, M)`

Condon-Shortley CG(j1 m1; j2 m2 | J M) by the Racah sum.

### `_cg_same(F, m, q)`



### `_zero(n, k=None)`



### `_dag(a)`



### `_matvec(a, v)`



### `_matmul(a, b)`



### `_norm(v)`



### `_maxabs(a)`



### `_cartesian(aq)`



### `_same_f_operators(F)`



### `_printed_eq16_operators()`

Literal printed Eq. (16): CG(3 m; 1 q | 4 m') |g3,m><g4,m'|.

### `_nullspace(a, tol=1e-11)`

RREF nullspace with partial pivoting; returns (orthonormal basis, rank).

### `_expm(a)`

Matrix exponential by scaling and squaring with a Taylor series.

### `_combine(ops, v, prefix)`



### `_cg_orthogonality_error()`



### `_selection_violations(ops)`



### `compute()`



### `write_outputs(metrics, rows, output)`



### `main()`



## [boozer_delay.py](scripts/boozer_delay.py)

Boozer et al. Theory curves, panels 13d and 14d. Time in nanoseconds.

### `extract(folder, dest)`

Read the blue paths only. Calibrated on pdftocairo 26.06.0.

### `conditional(x)`

Eq. 17 in the block diagonal subspace of the joint atom and field.

### `conditional.kron(a, b)`



### `smooth(correlation, dt)`



### `curve(x)`



### `evaluate(dest, rebuild=False)`



### `plot(path)`



## [boozer_laser.py](scripts/boozer_laser.py)

Boozer quant-ph/0309133v2 Eqs.1–6, Fig.7–8, 10 (pure standard library).

Amplitude-rate convention D[L]=2LrhoL†-{L†L,rho}; I4=3, gamma=1.
Eq.1 H3 repeated indices are read as g4/e4 per Fig.1. No fitting/training.

### `_solve(a, b)`

Complex Gaussian elimination with partial pivoting.

### `_stationary(h, jumps, charges)`

Equal-charge density blocks. Jump columns must be orthogonal.

Each jump maps source -> (destination, complex amplitude).
H preserves charge and each jump changes it by a definite amount.

### `_minimum_eigenvalue(block)`

Hermitian eigenvalue bisection using positive-definite LDL.

### `_validate(i3, f)`



### `quantum(i3, f=1.0, nmax=8, *, kappa_mhz=4.2, pump_mhz=0.0, cavity_mhz=0.0)`

Return n, normalized=n/n0, g2, Q, R, populations and diagnostics.

Largest retained photon number is nmax (inclusive); fixed default 8.
convergence() compares nmax with nmax+2. At zero output g2/R are NaN.
pump_mhz and cavity_mhz set the e3 and photon diagonal terms (MHz).
Conserved charge is n + projector onto (g3,e3).

### `quantum.couple(i, j, value)`



### `convergence(i3, f=1.0, nmax=8)`

Absolute changes of every requested observable, nmax to nmax+2.

### `semiclassical_state(i3, f=1.0, *, kappa_mhz=4.2, i4=3.0)`

Solve the 4x4 atomic steady state and real-alpha field balance.

Nonzero lasing branch when small-signal gain exceeds loss, else zero.
Bisection variable x=g*alpha is invariant under cavity-length scaling.

### `semiclassical_state.atom(x)`



### `semiclassical_state.gain(x)`



### `semiclassical(i3)`

Return |alpha|²/n0 for I4=3 (independent of f).

## [boozer_long.py](scripts/boozer_long.py)

Boozer et al., Figs. 13c and 14c, stationary intensity correlations.

### `extract(folder, dest)`

Read only the lower left theory panel, retaining vertical extents.

### `simulate(pump)`



### `summarize(rows)`



### `evaluate(dest, rebuild=False)`



## [boozer_mode_symmetry.py](scripts/boozer_mode_symmetry.py)

Discrete symmetries of the resonant Boozer two-mode model (gamma units).

### `operators(x, px=1, pz=1)`

Sparse (row, column) entries. px,pz mask only the F=3 pump.

### `operators.pair(i, j, v)`



### `residuals(x, kind)`



### `residuals.error(op, target, phase)`



### `fourth(px=1, pz=1)`



### `comparison()`



### `comparison.read(folder)`



### `steady_cross(x)`

Independent calculation of the off-diagonal first-order field moment.

### `attach(rows, archive)`



### `main(output, simulate=False)`



## [boozer_modes.py](scripts/boozer_modes.py)

Boozer et al. Fig. 12c,d. Constant phase, both linear modes and 32 Cs states.

### `dagger(a)`



### `dipole(f, e, q)`



### `operators(x, theta=np.pi / 2)`

Use gamma as frequency unit and photon indices (a,b) with b fastest.

### `class Model()`

No-jump propagation preserves n_a+n_b+1_{F=3}. Jumps change it by 0 or ±1.

### `Model.__init__(self, x)`



### `Model.split(self, v)`



### `Model.feed(self, state)`



### `Model.density(self)`



### `Model.density.action(vec)`



### `Model.steady(self)`



### `dark_residual(f)`



### `jumping(path)`

Both output modes leak at 2*kappa*n. Estimate their mean, not sum.

### `correlation(x, paper)`

Unresolved two-mode HBT, Eq. 17. Condition on either cavity leak.

### `correlation.kron(a, b)`



### `correlation.avg(step)`



### `main(path)`



## [boozer_overlap.py](scripts/boozer_overlap.py)

Compare archived Boozer long/short window readouts and predictions.

### `read_refs(path)`



### `intersect(intervals)`



### `max_satisfied(intervals)`

Maximum number of interval observations containing one shared value.

### `required_tolerance(intervals)`



### `calculate()`



### `main()`



## [boozer_polarization.py](scripts/boozer_polarization.py)

Compare Boozer Fig. 12 polarization photon-number curves (stdlib only).

### `feasible(rows, error, upper)`



### `minimax(rows)`



### `main(output)`



## [boozer_recycling.py](scripts/boozer_recycling.py)

Offline Fig.12a,b four-state solid lines, quant-ph/0309133v2 Eqs.1--6.

Resonant f=1; gamma/(2pi)=2.6 MHz; H/gamma couplings sqrt(I3),
sqrt(I4), (16/2.6)*sqrt(n+1). D[L]=2LrhoL†-{L†L,rho}.
Both panels use the same four-state prediction; no experimental scatter.
Fig.12c-f and Figs.13/14 require multilevel models and are not covered.

### `rates(channel, suppression=0.07)`



### `quantum(i3, *, i4=13.0, channel='body_e4_g3', suppression=0.07, kappa_mhz=4.2, nmax=8)`

Return n itself and diagnostics; nmax is the inclusive cutoff.

### `quantum.couple(i, j, v)`



### `read_reference(path)`



### `physical(a)`



### `compare(reference)`



### `main(argv=None)`



## [boozer_scaling.py](scripts/boozer_scaling.py)

Four-level one-atom laser, quant-ph/0309133v2. Frequencies in MHz.

### `sector(i3, i4, f, rate, nmax, delta=0)`

Restrict L to |i><j| with charge(i)-charge(j)=delta.

Within each charge q order states as g4,e4 (n=q), g3,e3 (n=q-1).
Missing end states are removed. Every jump changes both charges equally.

### `sector.add(mask, u, v, value)`



### `solve(i3, i4, f, rate, nmax, frequencies=None)`



## [bose_spin_chain.py](scripts/bose_spin_chain.py)

Bose, PRL 91, 207901 (2003): state transfer through an unmodulated spin chain.

### `chain_eigen(N)`

Single-excitation energies E_m/2J and weights a_m^2 cos(...) cos(...).

### `transition_amplitude(N, t0)`

f^N_{N,1}(t_0) = <N|exp(-i H t_0)|1> in units of J=1 (dropping the global e^{-2iBt}).

### `fidelity_from_amp(amp)`



### `find_optimum(N, t_max=T_MAX)`

Global grid scan followed by Brent refinement of |f^N_{N,1}(t)|.

### `bose_eps_reference()`

Offline digitized 79 bars + entanglement curve from QTransplot1rfinal.eps.

### `load_eps(source, name)`

Read one EPS from the arXiv source, which may be a tar archive or a directory.

### `parse_eps(tar_path)`

Extract the 79 bars and entanglement polyline from the arXiv MATLAB EPS.

### `parse_eps2(source)`

Extract the 79 Fig. 3 bars: one vertical rectangle per N, height H -> alpha = H*4/1783.

The rectangles appear as "0 H 33 0 0 -H X 2172 4 MP" (+34 width variants), ordered by N.

### `_amplitude_grid(N, t_max=T_MAX)`



### `qualifying_segments(N, mode='amplitude', f_target=None, t_max=T_MAX)`

Qualifying time segments for the Fig. 3 t0 multiplicity rule.

The paper states t0 may be ANY instance whose maximum (to 3 decimal places) is
attained within [0, T_max]. mode="amplitude" uses the paper's stated tie-break on
|f| (3 decimals); mode="fidelity" uses the 3-decimal rounding of F (optionally
the digitized Fig. 2 bar via f_target). Returns the list of [log10(2 t_lo),
log10(2 t_hi)] over each contiguous qualifying run (possibly several disjoint
peaks); an empty list means no time qualifies.

### `air_y_scaling(N)`

Large-N estimate E ~ 2|J_N(2Jt_0)| at t_0=(N+0.8089 N^{1/3})/2J.

### `run(out_path, source=None, plot=False)`



### `run._deviation(segments, alpha)`



## [bowen_teleportation_depolarizing.py](scripts/bowen_teleportation_depolarizing.py)

Bowen & Bose, PRL 87, 267901 (2001): teleportation as a depolarizing quantum channel, relative entropy and capacity.

### `bell_probabilities(rho)`

Eq. (16): p_i = Tr[E_i rho] where E_i = sigma_i |Psi+><Psi+| sigma_i.

### `depolarizing_output(rho, probs)`

Eq. (1): Lambda_T0(rho) = sum_i p_i sigma_i rho sigma_i.

### `simulate_teleportation_circuit(rho_in, rho_resource)`

Explicit 3-qubit Bell-measurement + Pauli-correction teleportation simulation.

### `relative_entropy_singlet(rho_out)`

Eq. (22)-(23): S(|Psi+><Psi+| || rho_out) = -log <Psi+|rho_out|Psi+> = -log F.

### `weyl_operators(d)`

Generalized Pauli U_{nm} = sum_k exp(2 pi i k n / d) |k><k+m|.

### `weyl_channel_output(rho, probs, ops)`



### `run(output, plot=False)`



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

## [broadband.py](scripts/broadband.py)

Broadband teleportation, PRA 62, 022309, Figs. 5–7 and Eqs. (62)–(78).

### `extract(path)`

Read only the three named EPS members, without executing PostScript.

### `archived()`



### `simulate(fig, e, w)`

Return F and the closed-form errors for fidelity, variance and swap gain.

### `compare_figures(points)`



### `compare_text()`



### `grid_diagnostic()`

Post hoc check only. The article does not specify a frequency step.

### `evaluate(points)`



### `plot(curves, path)`



### `main()`



## [broadband_cavity.py](scripts/broadband_cavity.py)

Independent cavity simulation for broadband teleportation Figs. 5 and 7.

### `_check(epsilon, omega, beta, eta2=1.0)`



### `_linear_solve(epsilon, omega, rhs1, rhs2)`



### `scattering(epsilon, omega, beta=1.0)`

Return rows of the two-output/four-input Bogoliubov matrix S.

### `scattering.output(r1, r2, subtract)`



### `squeezed_coefficients(epsilon, omega, beta=1.0)`

Coefficients of the squeezed output combination; only this channel at criticality.

### `lossless_eq29(epsilon, omega)`

Eq. (29) with gamma=2, kappa=epsilon, Omega=omega.

### `commutation_error(epsilon, omega, beta)`

Max absolute error of S diag(1,1,-1,-1) Sdagger = diag(1,-1).

### `variance_fidelity(epsilon, omega, beta=1.0, eta2=1.0)`



### `fidelity(epsilon, omega, beta=1.0, eta2=1.0)`



### `load_reference()`



### `compare_figures()`



### `evaluate()`



### `write_csv(path, rows)`



### `main()`



## [broadband_direct.py](scripts/broadband_direct.py)

Broadband teleportation variances. P. van Loock et al., PRA 62 022309, Fig.5/7, Eq.74-78.

### `direct(epsilon, omega, beta=1.0, eta2=1.0)`

Return (Vx, Vp, F). epsilon in [0,1]; beta, eta2 in (0,1]; omega real.

## [broadband_grid.py](scripts/broadband_grid.py)

Offline standard-library diagnostics for archived broadband teleportation.

### `fidelity(fig, e, w)`



### `root(fig, e)`



### `numerical_root(fig, e)`



### `curves()`



### `plot_width(points)`



### `intersect(a, b)`



### `feasible_steps(rows)`



### `rounding()`



### `evaluate()`



### `main()`



## [broadband_joint.py](scripts/broadband_joint.py)

Joint same-pump and continuous-threshold diagnosis for broadband Figs. 5-6.

### `paired_widths(common, width6)`

Exact Fig. 5 width range with both peaks, a shared threshold and Fig. 6 width.

### `paired_widths.paired(e, w)`



### `envelope_for(groups)`

Necessary threshold outer envelope; endpoint pumps can differ.

### `run()`



### `main()`



## [broadband_journal.py](scripts/broadband_journal.py)

Read PRA 62 022309, Figs. 5–7 at two fidelity levels. Keep the original tests separate.

### `spans(line)`

Closed intervals of consecutive ink pixels.

### `midpoint(pair)`



### `read_panel(fig, image)`



### `extract(pdf)`



### `width_band(row)`

Full width at one shared image row; endpoint and tick cells are closed.

### `intersects(bands, width, tol=0.0)`



### `full_width(fig, e, level)`



### `full_width.gap(w)`



### `compare(strokes)`



### `exact_fidelity(fig, pump, frequency)`

Rational evaluation of Eqs. (65), (71), independent of numeric gain search.

### `edges()`



### `common_axes(strokes, rows, fig)`

Can *both* endpoints of every width share one set of tick positions?

### `plot(rows, strokes, path)`

Intervals are graphical resolution, not confidence intervals.

### `archived()`



### `evaluate(strokes, output)`



### `evaluate.score(group, key)`



## [broadband_modes.py](scripts/broadband_modes.py)

Finite-window mode diagnostics; Python 3.11 standard library, offline.

### `fidelity(fig, e, w)`



### `radius(fig, e)`



### `intersect(a, b)`



### `mode_summary(fig, e, h, phase)`



### `allowed(rows, phase, counting)`



### `eps_summary()`



### `evaluate()`



### `main()`



## [broadband_network.py](scripts/broadband_network.py)

Independent four-mode cavity-noise simulation for Fig. 6, van Loock et al.

### `_check(epsilon, omega)`



### `scatter(epsilon, omega)`

Solve lossless coupled-cavity equations; return complex (G, h).

### `network(epsilon, omega)`

Propagate four vacuum modes, Bell relay, unit-gain output.
Returns (optimal_gain, variance_x, variance_p, fidelity); common
scattering phase rotates outputs, so X/P use |G|, |h|.

### `network.vectors(k)`



### `fidelity(epsilon, omega)`



### `scattering_check()`



### `symmetry_check()`



### `critical_check()`



### `load_reference()`



### `compare_vertices()`



### `compare_peaks()`



### `continuous_width(epsilon)`



### `discrete_width(epsilon)`



### `compare_bandwidths()`



### `evaluate()`



### `write_csv(path, rows)`



### `main()`



## [broadband_pump.py](scripts/broadband_pump.py)

Invert rounded Fig. 5/6 bandwidth and peak values to pump intervals.

### `fidelity(figure, epsilon, omega)`



### `peak(figure, epsilon)`



### `bandwidth(figure, epsilon)`



### `inverse(function, target)`



### `tolerance(metric, printed)`



### `interval(figure, metric, printed)`



### `intersect(intervals)`



### `run()`



### `main()`



## [broadband_scaling.py](scripts/broadband_scaling.py)

Offline cavity linewidth and teleportation comparison for quant-ph/9902030v2.

### `quiet(epsilon, omega, beta)`



### `spectrum(figure, epsilon, omega)`



### `bandwidth(figure, epsilon)`



### `compare()`



### `compare.add(group, metric, epsilon, omega, paper, value, tolerance)`



### `main()`



## [broadband_spectra.py](scripts/broadband_spectra.py)

van Loock 等，宽带传态图 5–7 的双侧截止与频率标尺。

### `formula(fig, e, w)`

给出式 (65)、(71)、(78) 的保真度，分数输入时保留精确结果。

### `optical(fig, e, w)`

由腔场或四模中继网络计算保真度，另查方差和中继增益。

### `source_checks()`

在原图的全部横坐标处按半个源图线宽检查谱与理想经典参照。

### `boundary(fig, pump, sign)`

在正频或负频单独二分，保留最后一对带内、带外频率。

### `boundary.inside(r)`



### `edges(fig, i)`

从两侧求宽度，在更靠近和更远离原点的位置核对阈值方向。

### `invariant()`

以有理数消去两图的共同频率倍率、泵浦倍率和各图的固定阈值。

### `polynomials(t)`

消去共同频率倍率，返回所有要求非负的二次式及其对应的两条谱。

### `feasible(t)`

严格覆盖所有阈值。返回一个共同解，或给出逐区间排除它的多项式。

### `minimax()`

二分共同误差上限，下端须有全域排除记录，上端须有可行点。

### `three_width_check()`

只用三条谱的宽度比求误差下界，独立于全域区间划分。

### `three_width_check.bounds(q)`



### `plot(data, path)`

对比正文带宽与连续解，标出每档泵浦允许的平方差范围。

### `evaluate()`

按 24 个原指标和 1,049 个绘图点比较，并单列频率标尺诊断。

### `evaluate.add(fig, e, metric, paper, v, tol)`



## [broadband_swap.py](scripts/broadband_swap.py)

Lossless identical-NOPA swapping, van Loock et al., PRA 62 022309.

Equation (68) supplies four independent vacuum amplitudes per quadrature.
No training is involved. Numerical gain minimization includes both endpoints;
equations (69)--(71) are used only by the tests as an independent reference.

### `_real(value, name)`



### `_ratio(epsilon, omega)`



### `_noise(r, gain, scaled=False)`

Euclidean norm of the four X amplitudes (P has the same norm).

Multiplying every amplitude by r preserves the gain minimizer and
avoids overflow during optimization arbitrarily close to threshold.

### `fidelity(epsilon, omega, gain)`

Unit-gain coherent-state fidelity at a real swapping gain.

At epsilon=1, omega=0 take the fixed-gain threshold limit: unity
for gain=1 and zero otherwise. Vx=Vp=sum(abs(amplitude)**2).

### `optimum(epsilon, omega)`

Return (gain, fidelity) from bounded numerical amplitude minimization.

## [broadband_threshold.py](scripts/broadband_threshold.py)

Fixed-model threshold diagnostics for quant-ph/9902030v2 Figs. 5, 6.

### `fidelity(fig, epsilon, omega)`



### `width(fig, epsilon, threshold)`



### `numerical_width(fig, epsilon, threshold)`



### `grid_width(fig, epsilon, threshold)`



### `interval(case, error=TOL, discrete=False)`



### `intersection(intervals)`



### `bounds(cases, error=TOL, discrete=False)`



### `minimax(cases)`



### `evaluate()`



### `main()`



## [broadband_window.py](scripts/broadband_window.py)

Rectangular projection of stationary spectra; Python 3.11 standard library.

### `terms(e, figure)`

N=V/2=1+sum C/(omega**2+a**2), simplified before e=1.

### `noise(e, w, figure)`



### `triangle(z, duration)`



### `projected_noise(e, w, figure, duration=T)`



### `fidelity(e, w, figure, duration=None)`



### `covariance(e, m, n, figure, h=H)`

Hermitian excess-noise covariance in [0,T] complex Fourier modes.

### `covariance.integral(z)`



### `numerical_covariance(e, wm, wn, figure, duration=T, limit=160, step=0.0025)`

Independent frequency-domain Simpson integral of N-1 times window kernels.

Vacuum overlap is analytic, so omitted tails decay as omega^-4.

### `numerical_covariance.kernel(x)`



### `cutoff(e, figure, duration=None)`



### `span(e, figure, offset=0.0, duration=T)`



### `build()`



### `main()`



## [browne_gaussification.py](scripts/browne_gaussification.py)

Browne, Eisert, Scheel & Plenio, PRA 67, 062320 (2003): driving non-Gaussian to Gaussian states.

### `step_schmidt(alpha, n_max=40)`

Eq. (6): alpha_n' = 2^{-n} sum_{r=0}^n binom(n,r) alpha_r alpha_{n-r}.

### `fidelity_with_tmsv(alpha, lam)`

Overlap squared of the normalized Schmidt state with TMSV of parameter lam.

### `step_general(A)`

Eq. (23): 2D recurrence on a truncated (M x N) Fock grid.

### `run(output, plot=False)`



## [browne_iterations.py](scripts/browne_iterations.py)

Browne et al., quant-ph/0211173. Keep the two versions of Figs. 2-4 separate.

### `paths(text, start, line)`



### `extract(src)`



### `amplitudes(lam, i)`

z^n/n! coefficients of (1+lambda*z/N)^N for N copies.

### `pure(lam, steps=3)`



### `splitter(k, n, h, t)`

Amplitude for h measured photons from |k,n>, real lossless splitter.

### `prepare(q, t, order=6)`

Trace out both clicking modes. Block d indexes |n,n+d><m,m+d|.

### `normalize(blocks)`



### `projected(blocks, cutoff)`

Vacuum projection on two copies. Factorial scaling turns the sum into convolution.

### `projected.weight(d, count, output=False)`



### `full(t, q=0.01, order=6, cutoff=17)`



### `tail_check()`



### `peak_rows()`



### `pure_curves(v)`



### `initial()`



### `distillation(v)`



### `convergence()`



### `render(out, rows, mixed, tails)`



### `run(output, source=None, plot=False)`



## [browne_limit.py](scripts/browne_limit.py)

Full-support vacuum fidelity for Browne et al.'s two-copy projection.

### `critical_input()`

Solve -log(1-x) = 2x for the nonzero root.

### `log_amplitudes(a, copies)`

Yield log of vacuum-relative amplitudes at photon numbers 2j.

### `log_norm_squared(logs, cutoff)`



### `sample(a, rounds)`



### `calculate(detailed=False)`



### `main()`



## [cavalcanti_steering_criteria.py](scripts/cavalcanti_steering_criteria.py)

Cavalcanti, Jones, Wiseman & Reid, PRA 80, 032112 (2009): experimental criteria for steering and the EPR paradox.

### `cv_variances(nbar, mu)`

Eqs. (69), (73): symmetric two-mode Gaussian CM with [x,p]=2i (vacuum variance 1).

### `cv_boundaries(nbar)`

Eqs. (71), (74), (77): entanglement, additive steering, multiplicative steering boundaries.

### `decode_gimp_raster_eps(raw)`

Decode the GIMP raster inside 2-CV_mu.eps to a (H, W, 3) uint8 array.

### `extract_fig2_runs(img)`

Locate the plot frame and ticks, then digitize the three colored curves.

Returns a dict with the frame, tick pixels, linear calibration, per-color
run centers as [nbar, mu, npix] and per-color counts of runs skipped
because they touch the top frame (clipped divergent strokes), so the
comparison denominator is explicit.

### `extract_fig2_runs.color_mask(rgb)`



### `extract_fig2_runs.longest_run_1d(flags)`



### `extract_fig2_runs.nbar_of(px)`



### `evaluate_fig2(extracted, tol=None, win=None, min_runs=None)`

Compare digitized run centers against Eqs. (71), (74), (77).

Criterion: every run center must lie within `tol` px of the analytic
curve evaluated over an x-window of +/-`win` px (the band handles
near-vertical strokes near the origin; endpoint rows are clamped to the
plot frame), and each curve must keep at least `min_runs` runs. The
calibration is refit from the stored tick pixels on every call, and
`None` parameters resolve to the current module constants, so both the
source path and the cached-JSON path recompute the verdict with the
current criterion and a stale cached pass cannot survive a tightened
criterion.

### `evaluate_fig2.px_of_nbar(n)`



### `evaluate_fig2.row_of_mu(mu)`



### `parse_fig2_eps(path)`

Decode the arXiv source EPS and return extraction plus the evaluated verdict.

### `werner_steering_values(mu)`

Direct evaluation of steering criteria LHS/RHS for rho_W = mu|psi-><psi-| + (1-mu)I/4.

### `werner_ratios(mu)`



### `werner_thresholds()`



### `threshold_from_gap(gap)`

Locate a sign change on the physical Werner interval by bisection.

### `run(output, plot=False, source=None)`



## [cavity_scale.py](scripts/cavity_scale.py)

One shared normalization test for Douglas et al. Fig. 3(b) theory lines.

### `analytic(r_over_a, detuning_ghz, linewidth_mhz=LINEWIDTH_MHZ)`

Eq. (4) at equivalent lattice sites; frequencies are divided by 2 pi.

### `read_main_lines(path)`



### `compare(groups, tolerance=TOLERANCE)`



### `main()`



## [check_peters_v1.py](scripts/check_peters_v1.py)

Paired controls for the Peters v1 simulator adapter. Do not add to production counts.

### `check(root)`



### `replay_table(root, measurements, output)`

Run the unmodified scoring script on the new population in a scratch directory.

## [christandl_arbitrary_transfer.py](scripts/christandl_arbitrary_transfer.py)

Christandl et al., PRA 71, 032312 (2005): perfect transfer of arbitrary states in spin networks.

### `cartesian_power_p3(d)`

Adjacency matrix of P_3^{x d} (3^d vertices).

### `antipodal_transfer_prob(A, t)`



### `classical_hitting_time_exact(d)`

Exact mean hitting time from (1,...,1) to (3,...,3) on P_3^{x d} via (I-Q)^{-1} 1.

### `uniform_chain_spectrum(N)`



### `run(output, plot=False)`



## [christandl_perfect_transfer.py](scripts/christandl_perfect_transfer.py)

Christandl, Datta, Ekert & Landahl, PRL 92, 187902 (2004): perfect state transfer.

### `uniform_chain_hamiltonian(N)`

Single-excitation Hamiltonian of the uniform XX chain, Eq. (eq:xxham).

### `uniform_chain_amplitude(N, t)`

Analytic sine-sum F(t) for the uniform chain.

### `engineered_chain_hamiltonian(N, lam=2.0)`

Tridiagonal chain with J_n = (lambda/2) sqrt(n (N - n)), Eq. (eq:hamhopp).

### `engineered_chain_amplitude(N, t, lam=2.0)`

Eq. (eq:transferamplitude): F(t) = [-i sin(lambda t / 2)]^{N-1}.

### `hypercube_adjacency(d)`

Adjacency matrix of the d-dimensional hypercube K_2^{x d} (N = 2^d vertices).

### `path3_product_adjacency(d)`

Adjacency of P_3^x d, built directly as a Cartesian graph product.

### `column_projection(A, d)`

Project the hypercube adjacency matrix onto Hamming-weight column states.

### `transfer_prob(H, t)`

|F(t)|^2 between sites 0 and N-1 from matrix evolution in the single-excitation subspace.

### `maximize_bounded(func, lo, hi, tol=1e-12)`

Golden-section maximization on one grid-local interval.

### `heisenberg_single_excitation(J, B)`

Single-excitation matrix of H = (1/2) sum J_j sigma_j.sigma_{j+1} + sum B_j sigma_j^z.

### `run(output, plot=False)`



## [cirac_branches.py](scripts/cirac_branches.py)

固定 Cirac 图 3 演化，检验三类跳跃分支的公共基态返回率。

### `clip(vertices, a, b, c)`



### `edge_points(vertices)`



### `pmax(vertices)`



### `ppoint(vertices)`



### `polygon(rows, lo, hi, tol, physical=False)`



### `fidelity(row, r, m, n)`



### `evaluate(rows, r, m, n)`



### `fixed(rows, r)`



### `worst(row, r)`



### `bisect(rows, lo, hi, physical)`



### `grid(rows)`



### `branch(rows)`



### `paircert(rows, tol)`



### `summ(rows, vals)`



### `load()`



### `analyze()`



### `main()`



## [cirac_channel.py](scripts/cirac_channel.py)

固定归档演化，计算接收原子 CPTP 振幅阻尼通道（仅标准库）。

### `kraus(p, r)`

基序(g,e)；Im z取正根，其符号不影响本次保真度。

### `evolve(p, r, rho)`



### `fidelity(p, r, w, phase=0.0)`



### `coefficients(p, r)`



### `average(p, r, m, n)`



### `worst(p, r)`



### `analyze()`



### `main()`



## [cirac_distributed_qc.py](scripts/cirac_distributed_qc.py)

Distributed phase estimation. Cirac et al., quant-ph/9803017v2, Figs. 2 and 3.

### `cost_ratio_ideal(n, X, Y, Z)`



### `n_min_approx(X, Y, Z)`



### `exact_n_min_ideal(X, Y, Z)`



### `cost_ratio_noisy(n, P0, Y, Z, xn, gtc=0.0)`

Eqs. (18), (27). P0 is already the cost per pair.

### `r1_dephasing(phi, phi1, n, gtc, eps)`



### `r2_dephasing(phi, phi2, n, F, gtc, eps)`



### `repetitions(copies, k, contrast, theta, eps=0.01)`

Invert the binomial variance with a complex-step phase derivative.

### `repetitions.prob(delta)`



### `check_probabilities()`



### `window(logcost, lower_bound, rate)`

All integer advantages. For n>1/rate, the positive cost prefactor
before exp(rate*(n-1))/n is increasing, hence no missed later window.

### `purification()`



### `extract(source)`



### `coordinates(figures)`



### `model(n, params, deph, variable)`



### `fit(pts, variable)`



### `fit.residual(par)`



### `comparison(figures)`



### `comparison.compare(key, label, calc, fit=False)`



### `plot_curves(out, figures, stats)`



### `run(output, plot=False, source=None)`



## [cirac_flux.py](scripts/cirac_flux.py)

Independent standard-library generator and probability-flux audit of Cirac Fig. 3.

### `pulse(t)`



### `coefficients(gamma, mode)`



### `node(a, b, u, c, f, r)`



### `channel_flux(a, b, u, c, mode)`



### `rhs(t, y, x, gamma, mode)`



### `integrate(x, gamma, mode, h=0.005, window=40)`



### `overlap(y)`



### `run()`



### `main()`



## [cirac_inputs.py](scripts/cirac_inputs.py)

固定 Cirac 正文演化，检验任意同一输入的未归一无跳跃投影。

### `projection(p, r, m, n)`



### `physical(m, n)`



### `clip(vertices, a, b, c)`

将凸多边形裁至 a*m+b*n<=c，不另加判定容差。

### `feasible(rows, tolerance)`



### `load()`



### `analyze()`



### `main()`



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



## [cirac_pulses.py](scripts/cirac_pulses.py)

Cirac et al. Fig. 2, s=kappa*t. No population data enter the drive.

### `pulse(s)`



### `interp(line, t)`



### `drive(line, mode)`



### `drive.u(t)`



### `propagate(u, window=40)`



### `gap(line, t, y)`



### `compare(ref, values, writer, mode, name)`



### `run(output)`



### `run.crossing(p, r)`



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



## [cochrane_conditional_epr.py](scripts/cochrane_conditional_epr.py)

Cochrane, Ralph & Milburn, PRA 65, 062306 (2002): conditional two-mode squeezed vacuum teleportation.

### `entropy_tmsv(lam)`

Von Neumann entropy (ebits) of standard TMSV with lambda = tanh r.

### `entropy_photon_subtracted(lam, n_max=512)`

Eq. (1): S = -sum p_n log2 p_n with p_n = (1-lam^2)^3/(1+lam^2) * (n+1)^2 lam^{2n}.

### `phase_sum_prob(phi, lam, n_max=512)`

Eq. (52): joint phase probability P(phi_+) for photon-subtracted EPR state.

### `number_phase_fidelity(lam, alpha, k, kind='ps', n_max=60)`

Eqs. (54)-(63): number-difference/phase-sum teleportation fidelity for coherent input alpha.

### `run(output, plot=False)`



## [cochrane_protocols.py](scripts/cochrane_protocols.py)

Cochrane et al., quant-ph/0108051v1. Original path extraction and two CV protocols.

### `eps_curves(text, n)`



### `extract(source)`



### `camera(ticks)`



### `camera.world(box)`



### `camera.project(box)`



### `phase(phi, lam)`



### `phase_mesh(data)`



### `coherent(lam, g, gamma, subtracted, alpha=3.0)`

Complete the square in u=alpha-beta, retaining the full (1+lambda u v*) factor.

### `integrate(lam, g, gamma, subtracted, alpha, parity=0, order=64)`

Integrate the transition amplitude from displaced coherent states, including their phases.

### `number(lam, k, kind, literal=False)`



### `source_entropy(lam, subtracted)`



### `curves(data)`



### `characteristic(lam, alpha, parity, subtracted)`

Independent unit-gain comparison using the resource characteristic function.

### `examples()`



### `herald(lam, theta)`

Two lossless taps. Reflectivity angle theta, condition on the same event at each tap.

### `gain_scan()`



### `quantum_window()`



### `quantum_window.improvement(l)`



### `stats(rows)`



### `diagnostic_stats(rows)`



### `diagnostic_stats.select(f, name=None)`



### `plot_results(out, rows)`



### `save(path, rows)`



### `run(output, source=None, plot=False)`



## [compare_boozer_scaling.py](scripts/compare_boozer_scaling.py)

Reproduce the additional four-level curves in quant-ph/0309133v2.

### `grid(panel)`



### `reference(path)`



### `interpolate(curves, panel, name, x)`



### `conditions(panel, name, x)`



### `compare(curves, rate)`



### `compare.quantum(i3, i4, f, spectrum=None)`



### `compare.semiclassical(i3, i4)`



### `summary(rows, convergence)`



### `summary.count(group)`



### `plot(curves, rows, path)`



### `cutoff_diagnostic(rows, rate, cutoff)`

Repeat Fig. 5 on a deliberately limited photon basis, post hoc only.

### `main()`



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



## [compare_optics.py](scripts/compare_optics.py)

Pointwise tests against the original curves, shared by the two models.

### `read_curves(path)`



### `qnd_value(model, fig, name, x)`



### `qnd_checks(model, curves, out)`



### `converged_state(model, i, f, kappa, pump=0.0, cavity=0.0)`



### `laser_grid(model, out)`



### `sensitivity(states, rows, out)`

Post hoc checks, each changing just one assumption of Figs. 7 and 8.

### `detuning_scan(model, group, out)`

Fig. 10 tests both linewidths with each detuning convention separately.

### `compare(paper, model, curves, out)`



### `plot(paper, curves, stats, rows, out)`



### `main(paper, model)`



## [cpf_bins.py](scripts/cpf_bins.py)

Duan & Kimble quant-ph/0309187v1 Fig. 2 -- independent recalculation on a
discrete field-time grid (cpf = cavity phase flip).

Single-excitation model (kappa = 1, Delta = 0), amplitudes as in the paper:

    c'(t) = -c(t)/2 - i g e(t) - f(t)     cavity amplitude
    e'(t) = -a gamma_s e(t) - i g c(t)    atomic excited amplitude
    out(t) = f(t) + c(t)                  reflected field

Input pulse: f(t) = N exp(-((t - T/2)/(T/5))^2) on [0, T], zero outside,
normalised so int_0^T |f|^2 dt = 1, with c(0) = e(0) = 0.  The cavity still
emits after the pulse, so the grid is continued to T + tail and that trailing
wave is included in every norm and overlap (stored energy at the end ~ 0).

Numerics: second-order symmetric operator split (Strang, no RK4).  One bin of
length dt advances the pair (c, e) as

    half atom-cavity rotation (unitary beam splitter, angle g dt / 2)
    exact cavity decay + resonant input drive
    excited-state decay (spontaneous loss accumulated on the spot)
    half atom-cavity rotation

so the energy balance up to splitting and quadrature errors is: input = output + spontaneous loss + stored.

Reported per row (a, T, g, gamma): F and Ps

    F  = |(2 - <f|empty_norm> + <f|coupled_norm>)/4|^2
    Ps = 1 - ||coupled output||^2        (total loss, tail included)
with <f|g_norm> = <f|g>/||g|| and the output of the empty (g = 0) and coupled
(g > 0) branches taken over the full horizon [0, T + tail].

Output: fine-grid values in a JSON array on stdout with one object per line.  22 rows
(a in {1, 0.5}); Fig. 2b: T = 100, 120, 150, 180, 240, g = 3, gamma = 1;
Fig. 2c: T = 120, gamma = 1, g = 2..6;  experimental row:
T = 120, gamma = 5.2/8, g = 25/8 (Pe = Ps/4 by the paper's circuit average).
Two resolutions (BASE_N, FINE_N) are run; the per-row convergence fields dF,
dPs = |value(fine) - value(base)| are added.  Standard library only.

### `gauss_env(t, T)`



### `pulse(T, N)`

Normalised input samples on the integer grid t_k = k dt, k = 0..N.

Trapezoid rule over [0, T] so sum |f|^2 dt = 1.  Returns (dt, f, n_inv)
where n_inv is the multiplicative normalisation factor of the unnormalised
envelope (used to evaluate f at mid-bin times for the drive).

### `branch(T, g, gamma_s, a, N, tail=TAIL)`

One reflection branch (empty g = 0, or coupled g > 0).

Returns the integrated output energy, the accumulated spontaneous-emission
loss, the residual stored energy and the complex overlap <f | out>.

### `branch.f_amp(t)`



### `branch.integ(seq)`



### `metrics(T, g, gamma_s, a, N, cache)`

Fidelity F and coupled-branch loss Ps for one (a, T, g, gamma) row.

cache: {T: empty-branch result}; the empty branch is independent of g and a
(e stays zero when g = 0), so it is reused for all rows with the same T.

### `rows_config()`

The 22 (a, T, g, gamma) configurations (11 per value of a).

### `compute()`

Base and fine resolution over all 22 rows; returns rows, max dF, max dPs.

### `main()`



## [cpf_conditional.py](scripts/cpf_conditional.py)

Per-input survival-normalised CPF expectation; Python 3.11 stdlib.

### `curvature(N, D, lo=0.0, hi=1.0)`

Exact formula, analytic supremum of |F''| on an interval.

### `sample(row, metric, segments=SEGMENTS)`



### `hull(points)`

Counterclockwise planar convex hull, collinear interior removed.

### `hull.cross(a, b, c)`



### `certificate(rows, metric, papers, tolerance, segments=SEGMENTS)`

Sufficient exclusions for every probability measure on [0,1].

### `run(output)`



## [cpf_delay.py](scripts/cpf_delay.py)

Coherent common-bypass-delay diagnostic; Python 3.11 standard library.

### `kernel(a, T, samples=4096, padding=8, cutoff=32.0)`

Positive-frequency pairing, with actual quadrature weights.

### `evaluate(data, d, matrices=False)`



### `derivative_bounds(a_lo, a_hi, T=100, **kw)`

Uniform bounds for a derivative and delay second derivative of F.

D modulus >= g²+a_lo/2-w² on the low band. Else use
|D|²=(g²-w²)²+w²/4+g²a+(w²+1/4)a², increasing in a.
|d_a R|=g²/|D|². Normalizing a mode costs at most 2||u'||/||u||.
F=||-u0+2v+u1||²/16; normalized sum norm <=4.
For physical conditional F=N/p: |N'|<=||u1'||/2,
|p'|<=||u1'||/2, p >=(3+min P1)/4.

### `cover(a_lo, a_hi, **kw)`

Every rectangular cell bounded by center, exact d derivative and F''.

### `run(output)`



## [cpf_ensemble.py](scripts/cpf_ensemble.py)

Common emitted atomic pure-state ensembles; Python 3.11 standard library.

### `mean_value(N, D, mu, v)`



### `band(N, D, target, tol)`

Each returned (c,b,a) means c+b*mu+a*v >= 0.

### `real_roots(c, b, a)`



### `replay(mu, v)`

Two emitted atoms: p=0 or p=v/mu; phase may be fixed.

### `feasible(planes)`

Vertical decomposition of a closed convex moment region.

Boundary order changes only at line-line or line-parabola intersections.
Check every critical abscissa as well as open-cell midpoints, including
isolated feasible points and vertical constraints.

### `feasible.section(x)`



### `compare_regions(fine, coarse)`



### `run(output)`



### `run.record(fig, x, a, metric, ensemble, mu, v, paper, value, tol)`



## [cpf_gate.py](scripts/cpf_gate.py)

Duan & Kimble, quant-ph/0309187v1, Eq. (1) and Fig. 2. Units kappa=1.

### `basis(j, k)`

Track the two signed atomic amplitudes, without discarding global signs.

### `basis.reflect(p, x, y)`



### `basis.rotate(theta, x, y)`



### `evolution(g, decay, h)`

RK4 step as a 2 x 5 linear map of c, B, f_start, f_mid, f_end.

### `evolution.rhs(state, f)`



### `branch(T, g, decay, h=DT)`

Integrate through T and then for 80/kappa with zero drive.

Store T twice for the left and right limits of the reflected field.
The two one-sided endpoint weights are both h/2.

### `solve(a, T, g, gamma=1.0, h=DT)`



### `shape_scan(a)`



### `peaks(wave)`



### `cases()`



### `key(row)`



### `check_rows(rows, reference)`



### `independent(name)`



### `compare(table, peak)`

First access to figure data. Use a=1 throughout for scoring.

### `plot(path, comparisons, wave, atom)`



### `write_csv(path, rows)`



### `main(output)`



## [cpf_inputs.py](scripts/cpf_inputs.py)

Common atomic input weight for Duan--Kimble Fig.2b (stdlib only).

### `evaluate(coeff, p)`



### `coefficients(modes, weights)`

F(p)=||B+p(A-B)||^2, projected onto f or traced over time.

### `solve(a, T, g=3, gamma=1.0, h=0.0125)`



### `value_range(coeff)`



### `roots(coeff, target)`



### `windows(coeff, paper, tolerance)`

Closed feasible subsets of [0,1], including singleton solutions.

### `intersect(groups)`



### `endpoint_difference(left, right)`



### `run(outdir)`



### `run.compare(fig, x, a, condition, p, paper, value, tolerance)`



## [cpf_joint.py](scripts/cpf_joint.py)

Duan--Kimble photonic CPF: can one attenuation reproduce all three panels?

Run (from research/quantum-paper-lab/directions/control):
    python3 -B scripts/cpf_joint.py --output results/cpf-joint-20261215/metrics.json

Python 3 standard library only; deterministic (no randomness, no selection).

Question and primary metric
---------------------------
Paper: Duan & Kimble, PRL 92, 127902 (quant-ph/0309187v1), Eq. (1)-(5), Fig. 2.
The three panel targets that must be reproduced with ONE common attenuation a>0:

  Fig. 2b  shape fidelity F(T) at T in (100,120,150,180,240), g=3, gamma_s=1,
           tolerance 6e-4; F = ((2 - m_T + n_T)/4)^2.
  Fig. 2c  spontaneous-emission loss P_s(T=120, g) at g in 2..6, tolerance 4e-3,
           P_s = int 2 a gamma_s |B|^2 dt.
  Text    average single-atom-photon leakage P_e = P_s/4 at (g,gamma_s) =
           (25/8, 5.2/8), paper approximately 0.8 %, tolerance 1e-3.

Baseline: the digitized Fig. 2b/2c points in
results/kimble-crosscheck-20261214/original.csv (see the README there) and the
Pe=0.008 text value.  Model and tolerances are carried over unchanged from
PHOTONIC_CPF_COMPARISON.md and CPF_MODES_COMPARISON.md.

Model (kappa=1, Delta=0), field/atomic amplitudes
    c' = -c/2 - g B - f,     B' = g c - a gamma_s B,     r = f + c,
with f(t) proportional to exp[-(t-T/2)^2/(T/5)^2] on [0,T], unit norm.
m_T is the empty-cavity branch overlap (g=0, independent of a), n_T the
coupled-branch overlap (g, a gamma_s).  In the frequency domain the resonant
transfer is
    D(w) = (1/2 + iw)(a gamma_s + iw) + g^2,
    R = 1 - (a gamma_s + iw)/D,   E = i g / D,   with |R|^2 + 2 a gamma_s |E|^2=1.

The diagnostic searches a>0. First exclude large a with two loss windows,
then use monotonicity on [0, 0.3]. Bound F on an outward-rounded interval
that contains every remaining a, using spectral weights of the stated DFT.

### `empty_and_coupled(a, T, g, gamma, samples=4096, padding=8, cutoff=32.0)`

Return dict of spectral sums for the empty and coupled branches.

### `overlaps(a, T, g, gamma, **kw)`

m (empty), n (coupled), Ps, and F for one parameter row.

### `solve_eval(a, T, g, gamma, **kw)`



### `loss_kernel(T, g, samples=4096, padding=8, cutoff=32.0)`



### `loss_ps(a, T, g, gamma, **kw)`



### `monotone_proof(a_max)`

Check d/da P_s >= 0 for all a in [0, a_max], all w in R, g>=2.

With x = a gamma, Q(w) = g^2 x / |D|^2 and
    sign(dQ/da) = sign( u^2 - B u + C ),   u = w^2,
    B = 2 g^2 - 1/4 + x^2,   C = g^4 - x^2/4.
The quadratic is >=0 for all u>=0 iff it is >=0 at u=B/2 and at u=0.

### `_mono_row(g, gamma, a_max)`



### `bisect(target, lo, hi, f, iters=BISECT_ITERS)`



### `loss_intervals(**kw)`

Return a_lo/a_hi for Fig.2c and for P_e, and the joint interval.

### `band_tail(Omega, T, samples=4096, padding=8, cutoff=32.0)`

Band and tail spectral mass for |w| <= Omega.

### `exclude_large_decay(**kw)`

Bound losses on the rest of the positive axis, outside monotonicity.

### `min_re_on_band(g, gamma, a_lo, a_hi, Omega)`

Conservative lower bound, with x=a*gamma and u=w^2.
Re R = 1 - (g^2*x + (x^2+u)/2) / |D|^2. Bound numerator
above and |D|^2 below independently throughout the whole box.

### `fidelity_lower_bound(a_lo, a_hi, Omega=0.2, T=100, g=3.0, gamma=1.0, **kw)`

Strict lower bound on F(a,T) for all a in [a_lo,a_hi].

n = s / sqrt(mass - P_s) with s = sum w Re R.  Lower bound uses
  s >= min(Re R on band)*M_band - M_tail   and
  sqrt(1 - P_s) <= sqrt(1 - P_s(a_lo))     (P_s increasing in a).

### `fidelity_upper_bounds(**kw)`

Cauchy upper bound F(a,T) <= ((3 - m_T)/4)^2 (n <= 1).

### `reference_values()`



### `comparison_rows(refs, a_lo, a_hi, **kw)`



### `main(output)`



## [cpf_linewidth.py](scripts/cpf_linewidth.py)

Joint test of cavity-linewidth conventions for Duan--Kimble Fig. 2.

Run from the control directory:
    python3 -B scripts/cpf_linewidth.py --output replay/cpf-linewidth/metrics.json

Python 3.11 standard library only.  Keeps T,g,gamma at k=1 values while
changing total intensity decay k in c'=-k/2 c-g B-sqrt(k) f, B'=g c-a gamma B.

### `spectral(T, samples, padding, cutoff)`



### `loss_kernel(k, g, T, samples, padding, cutoff)`



### `loss_ps(a, k, g, gamma=1.0, grid=COARSE)`



### `loss_interval(a1, a2, k, g, gamma, grid)`



### `bisect(target, lo, hi, f)`



### `derivative_margin(k, g, gamma, xmax, grid=COARSE)`



### `constraints()`



### `exclude_high(k, start, end, cons, grid)`



### `loss_analysis(k, grid=COARSE)`



### `empty_stats(k, T, grid)`



### `band_masses(T, grid, omega)`



### `fidelity_bounds(k, info, grid)`



### `fidelity_row(a, k, T, g=3.0, gamma=1.0, grid=COARSE)`



### `rk4(c, b, g, x, k, h, f0, fm, f1)`



### `rk4.rhs(c, b, f)`



### `peak(ts, ys, h)`



### `time_domain(k, a, T, g, gamma=1.0, h=H_FINE, tail=TAIL)`



### `time_domain.half(t)`



### `unit_invariance()`



### `fmt(v)`



### `run(output)`



## [cpf_modes.py](scripts/cpf_modes.py)

Time-mode trace of Duan--Kimble CPF; Python standard library only.

### `inner(x, y, weights)`

<x|y>, including complex waveforms.

### `density(modes, weights, branch_normalize=False)`

Return unnormalized survival block, or shape-only normalized block.

### `fidelity(rho)`



### `rk4(c, b, g, decay, h, f0, fm, f1)`



### `rk4.rhs(x, y, f)`



### `waves(T, g, decay, h)`



### `solve(a, T, g, gamma=1.0, h=0.0125)`



### `run(output)`



## [cpf_reservoir.py](scripts/cpf_reservoir.py)

Finite, equally spaced Schrödinger bath for Duan & Kimble (kappa=1).

### `transform(values, size, inverse=False)`



### `truth_table()`



### `kernel(period, bands, n)`

Gram column of the integrated bath modes, in units of step h.

j=-bands*period ... bands*period. Fold only after integrating
exp(i omega t) over a step. Both endpoint weights vanish.

### `dot(x, y)`



### `class Pulse()`



### `Pulse.__init__(self, T, h, column, tail=80)`



### `Pulse.__init__.series(v)`



### `Pulse.project(self, v)`



### `Pulse.branch(self, g, decay)`



### `Pulse.branch.recover(v)`



### `Pulse.branch.final_sq(mid)`



### `peak(y, h)`



### `simulate(grid)`



### `table(rows)`



### `comparison(main, truth)`



### `comparison.item(a, fig, series, x, target, value, tol, upper=False)`



### `continuum_bounds()`

Grid-independent lower bounds for all a in [1/2, 1], see report.

### `continuum_bounds.loss_floor(g, gamma)`



### `run(output)`



### `run.differences(other)`



## [cpf_spectrum.py](scripts/cpf_spectrum.py)

Independent frequency-domain Fig. 2 calculation, Python standard library only.

Run: python3 research/quantum-paper-lab/directions/control/scripts/cpf_spectrum.py
Fourier convention exp(-i*w*t): D=(1/2+iw)(a*gamma+iw)+g*g,
C/F=-(a*gamma+iw)/D, E/F=ig/D, R=1+C/F.
Parseval integrates the entire causal output, including its post-T tail.
The DFT samples the continuous spectrum with spacing 2*pi/(padding*T).
Zero padding controls periodic-image error; midpoint sampling controls aliasing.
No original.csv values or empirical loss formula enter this calculation.

### `fft(values)`

Unnormalised radix-two forward FFT.

### `spectrum(T, samples=4096, padding=8)`

Unit-input-energy spectral quadrature (angular frequency, weight).

### `transfer(w, g, gamma, a)`



### `solve(a, T, g, gamma=1.0, samples=4096, padding=8, cutoff=32.0)`



### `cases()`



### `main()`



## [cpf_survival.py](scripts/cpf_survival.py)

Physical survival-block fidelity for Duan--Kimble CPF Fig. 2b (stdlib).

For an atomic input weight p, |Phi_ai(p)> = sqrt(p)|0> + sqrt(1-p)|1>,
the surviving output modes u = (r0, f, r1, f) are NOT branch normalised.
Each basis component carries amplitude a_i(p) with |a_i|^2 = w_i(p):
  w_0h = w_0v = p/2,  w_1h = w_1v = (1-p)/2.
The unnormalised joint output rho_un(p) = sum_ij a_i a_j* |i><j| otimes |u_i><u_j|.
Tracing the time mode gives the reduced atomic x polarisation state; its
overlap with the ideal reduced state defines F_trace(p).  Projecting the
(conditional, pure) output onto the ideal state defines F_proj(p).  Both are
divided by the physical survival probability D(p) = sum_i w_i <u_i|u_i>,
so they are ratios of a quadratic by a linear function of p.

Projection and trace numerators are computed analytically from the Gram matrix
of the four output modes together with the input-shape overlaps <f|u_i>; the
feasible p sets are closed intervals on [0,1] solved from the quadratic
N(p) - target*D(p) = 0 with the same cut-and-check algorithm as cpf_inputs.

Per-branch normalisation is deliberately not recomputed: it is reported in
CPF_INPUTS_COMPARISON and CPF_MODES_COMPARISON.  This script only adds the
physical survival-block joint normalisation for the same model.

### `quadratic(coeff, p)`



### `evaluate(N, D, p)`



### `rationals(modes, weights)`

Coefficients of F_proj, F_trace and the survival denominator in p.

Returns numerator quadratics 'projection' and 'trace', the linear
denominator 'survival', the Gram matrix and the input-shape overlaps.

### `solve(a, T, g=3.0, gamma=1.0, h=0.0125)`



### `value_range(N, D)`

Min/max of F(p)=N(p)/D(p) on [0,1] (D>0, no poles).

### `windows_rational(N, D, paper, tolerance)`

Closed subsets of [0,1] where |N(p)/D(p)-paper| <= tolerance.

### `run(output)`



### `run.compare(fig, x, a, condition, p, paper, value, tolerance)`



## [dellanno_nongaussian_teleportation.py](scripts/dellanno_nongaussian_teleportation.py)

Dell'Anno et al., PRA 76, 022301 (2007): CV teleportation with non-Gaussian resources.

### `xi_transform(alpha1, alpha2, r)`

Eq. (13) with phi = pi; in the BK map we evaluate chi_12(-lam, -lam*) for EPR correlations.

### `chi_resource(kind, lam, r, delta=math.pi / 4.0)`

Characteristic functions Eqs. (12), (11), (14), (15), (23) evaluated at (-lam, -lam*).

### `chi_in_product(input_kind, lam, s=0.8, beta=0.3)`

chi_in(lam) * chi_in(-lam) divided by the vacuum weight exp(-|lam|^2) already in GW.

### `fidelity(kind, input_kind, r, delta=math.pi / 4.0)`



### `fidelity_coherent_analytic(r, delta)`

Closed-form Gaussian integral of Eq. (9) for coherent input and squeezed Bell-like resource.

### `delta_opt_coherent(r)`

Eq. (25).

### `delta_opt_fock(r)`

Eq. (26).

### `q_safe(e2)`



### `check_optimal_angles()`



### `run(output, plot=False)`



## [dellanno_properties.py](scripts/dellanno_properties.py)

Dell'Anno et al. (0706.3701v1), unit-gain teleportation and pure resources.

### `extract(source)`



### `matrix(inp, r)`



### `optimal(m)`



### `fixed(m, d)`



### `angle(kind, r)`



### `probabilities(r, d, cutoff=160)`

Squared Schmidt amplitudes for S(-r)(cos d |00> + sin d |11>).

### `entropy(r, d, cutoff=160)`



### `non_gaussian(d)`

Eq. (28), undo common squeezing and diagonalize the reference covariance.

### `affinity(d)`



### `compute(fig, key, x)`



### `compare(vertices)`



### `scan()`



### `diagnostics()`



### `diagnostics.properties(name)`



### `plot_curves(out, rows)`



### `run(output, source=None, plot=False)`



## [dense_baselines.py](scripts/dense_baselines.py)

Braunstein--Kimble single-mode baselines, in nat/use (no training).

Source: quant-ph/9910010v1, Eqs. (12), (15), (16), catalog source
kimble-publication-ar1s5-xbt97. Vacuum variance is 1/4 per quadrature.
Gaussian channel entropies are integrated by deterministic Gauss--Hermite
quadrature; no Monte Carlo noise or closed-form capacities enter the model.

### `_energy(n: float) -> float`



### `_normal_entropy(variance: float) -> float`

Integrate -p(x) log p(x) for the modeled Gaussian distribution.

### `thermal(n: float) -> float`

Ideal photon-counting entropy, summing the unnormalized geometric law.

Retain k=0,...,511 with p_k=(1-q)q**k, q=n/(1+n).
Omitted entropy is exactly q**512 * [log(1+n)-(512+n)log(q)].
It increases with n on this domain and is <3.4e-20 nat at n=10.
Renormalizing the retained probabilities would change the model.

### `coherent(n: float) -> float`

Two independent displacement axes with heterodyne vacuum noise.

### `squeezed(n: float) -> tuple[float, float]`

Optimize one-axis Gaussian displacement with ideal homodyne detection.

Squeezing costs sinh(r)**2 photons; the remaining energy is displacement
variance. Compare both endpoints with the bounded optimizer result.

### `squeezed.capacity(r: float) -> float`



## [dense_bounds.py](scripts/dense_bounds.py)

Certified dense coding bounds; Python 3.9 standard library only.

### `add(a, b)`



### `mul(a, c)`



### `sub(a, b)`



### `series(x)`

Outward fixed-point 2 atanh(z), including geometric remainder.

### `log_bounds(x)`



### `gap(n)`



### `coordinate(n, key)`



### `bisect(function, target, lo=Q(1), hi=Q(3))`



### `text(x)`



### `interval(a)`



### `evaluate()`



### `main()`



## [dense_coding.py](scripts/dense_coding.py)

Braunstein & Kimble (2000), PRA 61, 042302. Capacities in nats per use.

### `optimum(n)`

Spend only the photons in the displaced arm, including its squeezed vacuum.

### `optimum.rate(r)`



### `integral(r, sigma2)`

Eq. (9) independently of the optics module, in four standard normals.

### `photon_entropy(n)`

Sum entropy by binary digits of the geometric photon number at large n.

### `grid_point(n)`



### `intersection(name)`



### `intersection.gap(n)`



### `large_squeezing()`



### `evaluate()`



### `plot(grid, roots, path)`



### `main()`



## [dense_crossings.py](scripts/dense_crossings.py)

Braunstein & Kimble, PRA 61 042302. Rates in nats per use.

### `budget(r)`



### `gap(r, name)`

Eq. (9) along the optimum, before substituting the dense capacity.

### `crossing(name)`



### `optimum(n, squeezed=False)`

Optimize the scalar SNR factor shared by both Gaussian channels.

### `optimum.score(r)`



### `coherent(n)`

Two quadratures. Two-node normal quadrature integrates the quadratic log ratio.

### `grid(thermal_root)`



### `archived_optics()`



### `asymptotes()`



### `evaluate()`



### `main()`



## [dense_fock.py](scripts/dense_fock.py)

Finite-Fock maximum-entropy lower bounds for ideal dense-coding counts.

### `finite_max_entropy(mean, cutoff)`

Return entropy and checks for the exponential-family maximizer.

### `dense(n)`



### `thermal(n)`



### `bisect_root(fn, left, right)`



### `finite_gap_bounds(q, cutoff)`

Exact finite mean and outward bounds for D-H at rational q.

### `finite_gap_bounds.log_interval(x)`



### `certify_finite(q, cutoff)`



### `calculate()`



### `summarize(rows, gibbs)`



### `run(output)`



## [dense_optics.py](scripts/dense_optics.py)

Dense coding for continuous variables (Braunstein & Kimble, PRA 61 042302).

Simulation of the Gaussian dense-coding channel in the phase-space picture.

The shared two-mode squeezed state (paper Eq. (3)) is passed through the
balanced beam splitter *before* homodyne detection, so it is most naturally
represented in the beam-splitter-output basis ``(X+, X-, P+, P-)`` where::

    X+ = (x1 + x2)/sqrt(2)   (sum beam x)
    X- = (x1 - x2)/sqrt(2)   (difference beam x)
    P+ = (p1 + p2)/sqrt(2)   (sum beam p)
    P- = (p1 - p2)/sqrt(2)   (difference beam p)

In that basis the EPR-state covariance is exactly diagonal::

    V_out = 1/4 diag( e^{-2r}, e^{2r}, e^{2r}, e^{-2r} )

Quadratures are normalized so the vacuum variance is ``1/4`` per axis.  Alice
encodes a displacement ``alpha = x + i p`` on beam 1, each quadrature being an
independent Gaussian of variance ``sigma2/2`` (so the alphabet mean photon
number is ``sigma2``).  Bob measures the sum-beam x and the difference-beam p.

The mutual information is computed from the propagated covariances.

### `_epr_output_covariance(r, flip=False)`

Propagate Eq. (3) in its independent sum and difference coordinates.

### `channel(r, sigma2, *, flip=False, swap=False)`

Simulate the dense-coding Gaussian channel.

Parameters
----------
r : float
    Squeezing parameter of the shared two-mode squeezed state.
sigma2 : float
    Mean squared complex displacement. Each quadrature has variance sigma2/2.
flip : bool
    Apply a pi phase flip to the second beam (mode 2) before the beam
    splitter.
swap : bool
    Measure difference-beam x and sum-beam p instead of sum-beam x and
    difference-beam p.

Returns
-------
gain : ndarray, shape (2, 2)
    Conditional mean ``E[m | s] = gain @ s`` of the measured vector ``m``
    given the encoded displacement ``s = (x_s, p_s)``.
noise : ndarray, shape (2, 2)
    Conditional covariance of ``m`` given ``s`` (state / measurement
    quantum noise).
marginal : ndarray, shape (2, 2)
    Total covariance of the measured vector, including the encoded
    displacement variance.

### `information(r, sigma2, *, flip=False, swap=False)`

Mutual information (in nats/symbol) of the dense-coding channel.

Computed from the simulated covariance matrices of the Gaussian channel
``m = gain @ s + quantum_noise``:

    I = 1/2 ln( det(marginal) / det(noise) ).

Returns
-------
float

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



## [digitize_peters_v1.py](scripts/digitize_peters_v1.py)

Read the curves and the log-density panels directly from Peters v1, pp. 5-6.

### `numbers(s)`



### `coordinates(points, axis)`



### `paths(pdf, dest, page)`



### `curves(pdf, dest)`



### `histogram(dest, offset)`



### `histogram.read(i)`



### `histogram.centers(a)`



### `digitize(pdf, output)`



## [domains.py](scripts/domains.py)

PRA 64, 022321 (2001). Compare the original CHSH and teleportation protocols.

### `axes(panel)`



### `eps_curves(text)`

Read only MATLAB's solid polylines, undo reverse-stack relative moves.

### `raster_points(ink, panel)`



### `check_hash(path, digest)`



### `extract(source, pdf)`



### `references(source, pdf, out)`



### `conditions(panel, i)`



### `simulation(panel, i, n, errors)`

Sample uniformly in J (Fig. 2) or r. Check analytic values on the full grid.

### `simulation.compare(key, actual, expected)`



### `project(points, model)`

Nearest point on a densely sampled, smooth, non-self-intersecting curve.

### `compare_curves(groups, n)`



### `landmarks()`



### `evaluate(errors, curves, checks)`



### `draw(plots, checks, path)`



### `main()`



## [domains_bell.py](scripts/domains_bell.py)

BFKvL PRA 64 022321 (2001) 图 2-4 原协议 CHSH 数值复现（仅 Python 3.11 标准库）。

模型：两模压缩真空 |r>，经对称损耗后（两路透射率同为 eta，热噪声为零）。
在 x,p 协方差下的位移宇称为式 47：
    s± = sigma²± = 1 - eta + eta*exp(±2r)
    Π(x1,p1,x2,p2) = exp(-[(x1+x2)^2+(p1-p2)^2]/s+
                          -[(x1-x2)^2+(p1+p2)^2]/s-) / (s+ * s-)
式 48（J>=0，均取 p1=p2=0）：
    B(J) = Π(0,0,0,0) + Π(√J,0,0,0) + Π(0,0,-√J,0) - Π(√J,0,-√J,0)
闭式（对照用）：
    B(J) = (1 + 2*e^{-A J} - e^{-4J/s-}) / (s+ * s-)，A = 1/s+ + 1/s-
驻点 B'(J)=0 唯一解 J* = ln(2/(A*s-)) / (4/s- - A)；r=0 时驻点落在边界 J=0。

### `_s(r, eta)`

式 47 的 s± = 1 - eta + eta*exp(±2r)，返回 (s+, s-)。

### `parity(r, eta, x1, p1, x2, p2)`

式 47：经对称损耗两模压缩真空的位移宇称 Π（标量 float）。

### `chsh(r, eta, j)`

式 48：原协议 CHSH 关联 B(J)，要求 J>=0。

### `optimize(r, eta)`

二分求 B'(J)=0，返回原文四个位移设置下的 (J_max, B_max)。

## [domains_gain.py](scripts/domains_gain.py)

PRA 64 022321：零热噪声、对称纯损耗的高斯传态，无训练。

### `_validate(r: float, eta: float, lam: float=1.0) -> None`



### `_q(r: float, eta: float, g: float) -> float`



### `fidelity(r: float, eta: float) -> float`

单位增益保真度（式 45），与输入振幅无关。

### `mean_fidelity(r: float, eta: float, lam: float, g: float) -> float`

对 lam/pi * exp(-lam*|beta|²) 先验精确平均。

### `optimize(r: float, eta: float, lam: float) -> tuple[float, float]`

数值搜索严格凸二次分母的极小点，返回 (g, Fbar)。

### `optimize.denominator(g: float) -> float`



## [douglas_photonic_crystal.py](scripts/douglas_photonic_crystal.py)

Douglas et al., Nature Photonics 9, 326 (2015): quantum many-body models with cold atoms coupled to photonic crystals.

### `delta_cubic(delta_over_beta, delta_atom_over_beta)`

(delta - Delta)*sqrt(delta) = 2*beta^(3/2) in units of beta.

### `bound_state_delta(Delta_beta)`

Positive root of (delta-Delta)*sqrt(delta)=2*beta^(3/2) (in units of beta).

### `cavity_params(Delta_beta, alpha=10.6, k0a=math.pi)`

Effective cavity detuning, decay length L/a, atomic population P_e and photonic population P_p.

### `momentum_space_bound_state(Delta_beta, alpha=10.6, k0a=math.pi, n_k=4000)`

Solve the pole by quadrature in the continuum quadratic band.

### `momentum_space_bound_state.pole_eq(delta)`



### `run(output, plot=False)`



## [duan.py](scripts/duan.py)

Duan & Kimble (2003), PRL 90 253601. Exact counts in the equal-path model.

### `distinct_counts(n, m)`

Count assignments of labelled photons to distinct h and v paths.

### `probabilities(n, m, eta)`

Printed model and direct counts; probabilities include losses unless noted.

### `examples()`



### `pair_rows()`



### `plot(paths, filename)`



### `packet(scale)`

Page 2, kappa=1, illustrative slow envelope shared by both modes.

### `summarize(pairs, states, rows, paths)`



### `main()`



## [duan_clicks.py](scripts/duan_clicks.py)

Conditional h/v click probabilities, Duan & Kimble (2003) Eqs. (5)-(6).

N distinct pulses each emit one photon; uniform lossless collective coupling.
A click record applies collective raising operators on the symmetric subspace,
and Born normalization is taken over all 2^N records.  Stdlib only.

### `forward(n, factors)`

Unnormalized symmetric state; index k = number of |0> atoms.

### `channel(theta, phi, mu, printed=False)`

Row mu of physical R (or conjugate printed P).

### `ghz_factors(n)`



### `ghz_settings(n)`



### `norm2(v)`



### `fidelity(v, target)`



### `evaluate(n, settings, target, printed=False)`



### `full_amplitudes(n, factors)`



### `full_space_check()`



### `build()`



### `main()`



## [duan_complex_clicks.py](scripts/duan_complex_clicks.py)

Conditional probabilities for Duan-Kimble complex superpositions.

### `poly_value(coeff, z)`



### `roots(coeff)`

Durand-Kerner roots for ascending coefficients; stdlib only.

### `multiply(a, b)`



### `target_coefficients(n)`



### `design(target)`



### `settings_for(factors)`



### `probabilities(n, settings, target)`



### `one_case(n)`



### `build()`



### `main()`



## [duan_conditional.py](scripts/duan_conditional.py)

Duan–Kimble symmetric conditional states, aggregated over click prefixes.

### `entropy(probabilities)`



### `check_prefix(n, m)`

Independent amplitude path, one nonzero Dicke coordinate per record.

### `compute_n(n)`



### `build()`



### `main()`



## [duan_detector.py](scripts/duan_detector.py)

Duan & Kimble (2003), PRL 90 253601: detector recording rules and
occupancy-only acceptance.  Exact Fractions; stdlib only.  Writes metrics.json
and comparison.csv next to --output; default input is located from this script.

### `frac(x)`



### `falling(m, k)`



### `binom_pmf(n)`



### `rule_values(n, m, eta, rule)`



### `g_occ(x)`



### `load_examples(path)`



### `summarize(n, m, eta, rule)`



### `small_case(n, m)`



### `build_metrics(input_path=DEFAULT_INPUT)`



### `fmt(x)`



### `csv_rows(metrics)`



### `write_output(output, metrics)`



### `main()`



## [duan_dicke.py](scripts/duan_dicke.py)

Collective excitation and phase conventions, Duan & Kimble (2003), Eqs. 5–6.

### `unit(x)`



### `c(n, k)`



### `forward(n, factors)`



### `design(t)`

Factor the homogeneous target polynomial in the two raising operators.

### `channel(theta, phi, mu, printed=False)`



### `angles(a, b, mu)`

Invert the printed P operator up to a common phase.

### `fidelity(x, y)`



### `full(n, factors)`



### `state_rows()`



## [duan_duration.py](scripts/duan_duration.py)

Duan–Kimble geometric waiting times and integer pulse budget (stdlib only).

### `falling(x, n)`



### `paper_probability(n, m, eta)`



### `detector_probability(n, m, eta)`

Exact independent-path occupancy count, excluding k=0 and k=n.

### `waiting_quantile(p, q)`



### `optimize_pulses(n, eta)`

Minimize M/p(M); stop when M/eta**N bounds every later candidate.

### `analyze(case)`



### `run()`



### `write_csv(path, result)`



### `main()`



## [duan_efficiency.py](scripts/duan_efficiency.py)

Duan–Kimble print precision and eta interval analysis (stdlib only).

### `falling(x, n)`



### `analyze(case)`



### `run()`



### `main()`



## [duan_endpoints.py](scripts/duan_endpoints.py)

Invert endpoint misacceptance needed to match the two Duan–Kimble examples.

### `falling(x, n)`



### `intersect(a, b)`



### `target_probability(case)`



### `evaluate(case, base, endpoint_coeff, x)`



### `analyze(case)`



### `discrete_grid(cases, model, unordered=False)`

Smallest common integer-grid fraction, using exact printed decimals.

### `run()`



### `main()`



## [duan_gaussian_purification.py](scripts/duan_gaussian_purification.py)

Duan, Giedke, Cirac & Zoller, PRL 84, 4002 (2000): purification of Gaussian CV entanglement.

### `tmsv_entropy(r)`

Von Neumann entropy (ebits) of a two-mode squeezed vacuum with squeezing r.

### `f_j(j, m)`

Number of ways to distribute total excitation j among m pairs: binom(j+m-1, j).

### `outcome_dist(lam, m, loss_exp=0.0, j_max=400)`

p_j = (1-lam^2)^m lam^{2j} f_j^{(m)} exp(-loss_exp * j).

### `run(output, plot=False)`



## [duan_ghz_counts.py](scripts/duan_ghz_counts.py)

Enumerate uncorrected accepted records for endpoint Dicke superpositions.

### `target_endpoint(n: int, ratio: float) -> list[complex]`

(D_0 + ratio*D_N)/sqrt(1+ratio^2), symmetric-basis amplitudes.

### `polynomial_factors(n: int, ratio: float) -> list[tuple[complex, complex]]`

Normalized factors of 1 + ratio*x**n; each root has multiplicity one.

### `settings_from_factors(factors: list[tuple[complex, complex]]) -> list[tuple[float, float]]`



### `enumerate_target(n: int, ratio: float) -> dict`



### `baseline(n: int, ratio: float) -> dict`



### `build() -> dict`



### `main() -> None`



## [duan_giedke_inseparability.py](scripts/duan_giedke_inseparability.py)

Duan, Giedke, Cirac & Zoller, PRL 84, 2722 (2000): inseparability criterion for CV systems.

### `dgcz_variance(n, c, cp, a=1.0)`

Total variance of u = |a| x1 + x2/a, v = |a| p1 - p2/a (with c, cp correlations in standard form I).

In [x,p]=i units, single-mode vacuum variance is 1/2. For symmetric standard form n=m,
<x1^2>=<x2^2>=<p1^2>=<p2^2>=n/2, <x1 x2>=c/2, <p1 p2>=cp/2.

### `dgcz_bound(a=1.0)`

Eq. (3): separable bound a^2 + 1/a^2 in [x,p]=i units.

### `simon_symplectic_eigenvalue(n, c, cp)`

Smallest PT symplectic eigenvalue in [x,p]=i units (vacuum = 1/2).

### `thermal_loss_crit_time(r, eta, n_bar)`

Eq. (20): critical transmission time t_crit = 1/(2 eta) ln(1 + (1 - e^{-2r})/(2 n_bar)).

### `run(output, plot=False)`



## [duan_hot_atoms.py](scripts/duan_hot_atoms.py)

PRA 67, 032305 (2003), Figs. 2–8 and noise estimates for hot trapped atoms.

### `write_table(path, rows)`



### `ideal_pulse(t, T, um)`

Equation (18) with kappa=1 and Gaussian alpha(t) of width t_w=T/5.

### `simulate(g, um, T, gamma_s=1.0, delta=0.0, n_modes=600, bandwidth=30.0, omega_m=None, moving=False, gauss_moving=False, phi0=0.0)`

Integrate Eqs. (20)–(23) for stationary or moving atom in units of kappa=1.

moving=False: stationary atom with Gaussian driving of peak Omega_m = g*um.
moving=True: g(t) = 6k sin(4 pi t/T + phi0); present scheme keeps Omega = um*g(t),
while usual scheme fixes Omega_m = omega_m (with optional Gaussian envelope).

### `simulate.rhs(t, y)`



### `dash_kind(line)`



### `calibrate(fig, x_eps, y_eps)`

Map CorelDRAW EPS coordinates to paper axes.

### `extract_reference(archive)`

Read vector curves and Fig. 4 circles from quant-ph/0208051 without running PS.

### `load_reference()`



### `curves_by_name(ref)`



### `display_scale(T)`

Inferred 256-point normalization convention used by the authors' plotting scripts.

### `run(output, source=None)`



### `run.compare_curve(fig, name, t, values, kind)`



### `run.get_sim(key, **kw)`



### `plot(path)`



## [duan_pair.py](scripts/duan_pair.py)

Duan & Kimble PRL 90, 253601 (2003) two-cavity entanglement preparation.

Each cavity emits (g0|0,h> + g1|1,v>)/sqrt(|g0|^2+|g1|^2)  (Eq. (3)).
The two photons are recombined on a polarising beam splitter with an h<->v
swap convention on the right photon (no relative minus sign); the PBS
transmits h and reflects v.  Conditioning on one photon leaving each PBS
output port yields in the original (pre-swap) labels the entangled state
(Eq. (4)):

    (|01,hv> + |10,vh>)/sqrt(2).

Reading each output port in the 45-degree +/- basis projects the two cavities
onto (|01> +/- |10>)/sqrt(2); a known local phase correction recovers the
Bell state (|01> + |10>)/sqrt(2)  (Eq. (1)).

Only the Python standard library is used.

### `_idx(c1, c2, p1, p2)`



### `_single_amp(g0, g1, norm, c, p)`

Amplitude of one cavity after Eq. (3) normalisation.

### `_build_joint(g0, g1)`

Tensor product of the two single-cavity states of Eq. (3).

### `_swap_photon2(st)`

Swap h<->v of the right (second) photon, convention: no relative sign.

### `_norm2(st)`

Squared norm <st|st>.

### `_fidelity(a, b)`

Fidelity |<a|b>|^2 / (<a|a><b|b>) for two state vectors.

### `_project_coin(st)`

PBS coincidence: one photon at each output port.

Given the h<->v swap convention this selects the two photons to have
equal polarisations, i.e. (p1, p2) in {(h,h), (v,v)}.

### `_eq4_original()`

Ideal Eq. (4): (|01,hv> + |10,vh>)/sqrt(2) in original labels.

### `_target_eq1()`

Ideal Eq. (1): (|01> + |10>)/sqrt(2) over the two cavity qubits.

### `_project_photons_plusminus(phi, s1, s2)`

Project both photon ports onto the +/- basis.

s = +1 for '+', -1 for '-'.  |+> = (|h>+|v>)/sqrt2,
|-> = (|h>-|v>)/sqrt2, so <r|h>=1/sqrt2 and <r|v>=s/sqrt2.
Returns the unnormalised two-cavity state (index c1*2 + c2).

### `_fidelity_to_eq1(cav)`

Fidelity of a two-cavity state to Eq. (1).

### `_phase_correct_fidelity(cav, s1, s2)`

Fidelity to Eq. (1) after the local phase correction.

For outcomes with opposite signs (+-, -+) the measured state is
(|01>-|10>)/sqrt2; a sigma_z on cavity two maps it back onto
(|01>+|10>)/sqrt2.

### `_check_inputs(g0, g1, eta)`



### `pair(g0, g1, eta)`

Two-cavity entanglement probabilities and fidelities.

Returns a JSON-serialisable dict with keys:
  four_fidelity : fidelity of the conditional Eq. (4) GHZ state
  single        : probability that both ports register '+'  (++ outcome)
  total         : total probability of collecting all four readouts
  outcomes      : list over ++, +-, -+, --, each with
                  signs, probability, fidelity (phase-corrected to Eq. (1))
                  and raw_fidelity (fidelity to Eq. (1) before correction)

Raises ValueError for inputs with no valid conditional state.

## [duan_paths.py](scripts/duan_paths.py)

Duan & Kimble (2003), PRL 90 253601.

Non-uniform 2M-path model: N photons each choose i.i.d. one of 2M paths with
arbitrary probabilities p_i.  Threshold detectors register a path at most once,
so a run succeeds only when all N photons are detected (efficiency eta) and
occupy N distinct paths.  Let the M horizontal paths have probabilities
a_1..a_M and the M vertical paths b_1..b_M, with A=sum(a), B=sum(b), A+B=1.

Exact joint probability of success with exactly k horizontal clicks

    P_k = eta^N * N! * e_k(a) * e_{N-k}(b),

where e_k is the degree-k elementary symmetric polynomial, and

    p_succ = eta^N N! e_N((a,b)),   p_en = p_succ - eta^N N!(e_N(a)+e_N(b)).

This module states and re-checks, with exact Fractions:

  1. Global upper bounds (grouped Maclaurin / symmetric polynomials)
      p_succ <= eta^N (2M)_N/(2M)^N
      p_en   <= eta^N N! [C(2M,N)-2C(M,N)]/(2^N M^N)
     for the two paper examples both attained if and only if all 2M paths are equal (uniform; no pulse
     intensity spread, no polarisation bias).  Hence any non-uniformity only
     lowers the no-collision probability and the entanglement probability.

  2. Binomial joint distribution is unreachable for N>=2.  The endpoint ratios are  P_0/P_1 = 1/N  and  P_N/P_{N-1} = 1/N  for a binomial,
     which require A/B >= M/(M-N+1) and A/B <= (M-N+1)/M simultaneously; the
     lower bound exceeds the upper bound, so the horizontal-click histogram can
     never be binomial, whatever pulse intensities or polarisation bias.

  3. Cross-validation: full enumeration over a probability grid of the simplex
     for small (N,M) shows the bounds are attained at the uniform point and
     that no grid point reproduces the binomial vector exactly.

Stdlib only (math + fractions + itertools).  Writes metrics.json and
comparison.csv next to --output, creating the parent directory.

### `elementary(vals, k)`

Exact elementary symmetric polynomial e_k over a non-negative Fraction vector.

### `uniform_counts(n, m)`

Number of labelled-photon assignments to distinct paths with k horizontal.

### `uniform_model(n, m, eta)`

Uniform 2M-path model: paper (binomial) and direct-count quantities.

### `global_bounds(n, m, eta)`

Analytic global upper bounds for p_succ and p_en (uniform is the argmax).

### `joint_error_floor(n, m, target_success)`

Lower bound max_k |P_k - target_success * C(n,k)/2^n| for arbitrary paths.

If A >= B, Newton gives P_0 <= q P_1/n, including zero endpoints.
Otherwise use the reflected pair. Compare both to the binomial target.

### `binomial_ratio_interval(n, m)`

Necessary A/B interval for a binomial joint vector, from Newton's inequality.

Binomial requires P_0/P_1 = 1/N and P_N/P_{N-1} = 1/N, i.e.
    e_N(b)/e_{N-1}(b) = A/N  ;  e_N(a)/e_{N-1}(a) = B/N.
Newton gives e_N/e_{N-1} <= (group sum / M)(M-N+1)/N on each group, so
    A/B >= M/(M-N+1)  and  A/B <= (M-N+1)/M.
Returns (lo, hi, empty, note).

### `newton_ratio_ub(vals, k)`

Newton/Maclaurin upper bound for e_k/e_{k-1} of a non-negative vector.

### `composition_points(npaths, denom)`

All grid points (Fraction, step 1/denom) of the npaths-simplex.

### `composition_points.rec(rem, cur, idx)`



### `enumeration_case(n, m, denom)`

Exhaustive grid check of the bounds and of reachability of the binomial.

### `example_rows(n, m, eta)`



### `build_metrics()`



### `write_output(output, metrics, csv_rows)`



### `main()`



## [duan_polarization_bias.py](scripts/duan_polarization_bias.py)

Duan–Kimble polarization-bias occupancy diagnostic (standard library).

### `c(n, k)`



### `p(n, m, eta, t, endpoints=False)`



### `bisect_level(fn, level)`



### `analyze(n, m, eta, target, ptol, mean, mtol)`



### `run()`



### `main()`



## [duan_pulses.py](scripts/duan_pulses.py)

Duan–Kimble pulse-count diagnostic; Python standard library only.

### `comb(n, k)`



### `probabilities(n, m, eta)`

Closed forms and two independent occupancy-count evaluations.

### `assess(case, model, m)`



### `run()`



### `ranges(values)`



### `main()`



## [duan_split.py](scripts/duan_split.py)

Exact Fock-state split/loss/threshold clicks and polarization-prior inversion.

Duan & Kimble, PRL 90, 253601 (2003), Fig. 2 and page-3 examples.  For k
photons in one polarization, uniformly split into M paths, independently lost
with probability 1-eta and detected by threshold paths, the click count c obeys
the exact recursion below.  A diagonal prior p_k over horizontal photon number
gives P(i,j)=sum_k p_k F_k(i)F_{N-k}(j).  The N-click weight is
q_k=(M)_k(M)_{N-k}eta^N/M^N.  Exact Fractions; summaries only in JSON.

### `frac(x)`



### `falling(m, k)`



### `binomial_prior(n)`



### `uniform_prior(n)`



### `sector(k, m, eta)`

Distribution of threshold clicks from k photons in M equal paths.

### `sectors(n, m, eta)`



### `q_weights(n, m, eta)`



### `paper_total(n, m, eta)`



### `joint(n, m, eta, prior, fs=None)`



### `summarize(n, m, eta, prior, fs=None)`



### `invert(n, m, eta)`

Unique normalized prior giving binomial conditional counts at N clicks.

### `paper_cmp(value, target, tol)`



### `build_metrics()`



### `csv_rows(m)`



### `write_output(output, metrics)`



### `main()`



## [duer_vidal_cirac_ghz_w.py](scripts/duer_vidal_cirac_ghz_w.py)

Duer, Vidal & Cirac, PRA 62, 062314 (2000): three qubits can be entangled in two inequivalent ways.

### `state_vec(bits)`



### `three_tangle(psi)`

Coffman-Kundu-Wootters 3-tangle tau = |sum ...| for a 3-qubit pure state.

### `reduced_two_qubit(psi, keep=(0, 1))`



### `concurrence_2q(rho)`



### `w_n_state(n_qubits)`



### `apply_local_maps(psi, maps)`



### `run(output, plot=False)`



## [dur_loops.py](scripts/dur_loops.py)

Dür et al., quant-ph/9808065v1. Bell basis Phi+, Psi-, Psi+, Phi-.

### `initial(f, shape='W')`



### `connect(x, p)`

Two copies, two independent readouts. X and Z errors each flip one bit.

### `step(x, y, p)`

DEJMPS with unequal input pairs. Keep the first pair on reported agreement.

### `fixed(x, p, pump)`



### `loop(x, target, p, scheme)`



### `expected(probs)`



### `costs(level)`



### `levels(scheme, shape, p=0.995, target=0.96)`



### `simulate(rows, seed, count, offset=0)`

Empirical waiting time recursion (27), redraw BOTH child links for every pair.

### `table()`



### `polylines(folder, name)`



### `forward(folder, name)`



### `references(folder)`



### `minimum_b(p)`

Threshold for a Werner input to enter B's upper basin.

### `faithful(fig, s, p, x)`



### `compare_figures(refs)`



### `summary(rows)`



### `shape_grid(n=200)`

Diagnostic only: all Bell error splits in units of 0.04/n.

### `write_rows(path, rows)`



### `close_example(p, f=0.87)`

Fig. 12, L=3 and ideal readout. Stop on return to the original fidelity.

### `working_region()`



### `run(output, folder=None)`



## [dur_quantum_repeaters.py](scripts/dur_quantum_repeaters.py)

Dur, Briegel, Cirac & Zoller, Phys. Rev. A 59, 169 (1999): quantum repeaters based on entanglement purification.

### `werner(F)`



### `bell_diag(A, B, C, D)`



### `bell_weights(rho)`



### `measure_pair_even(rho, eta)`

Measure qubits 2,3 (the target copy) in computational basis; keep 00 or 11 with POVM Eq. (7).

Returns (rho_kept, p_even).

### `purify_step_exact(rho, p2=1.0, eta=1.0, scheme='A')`

One bilateral purification step on two identical states.

### `dur_eq9(F, p2, eta)`

Eq. (9): analytic Scheme A purification fidelity F'.

### `dur_fixed_points(p2, eta)`

Eq. (11): F_min, F_max.

### `purification_rounds(rho, p2, eta, target, scheme)`

Return the final state and physical postselection probabilities, or None on failure.

### `resources_scheme_ab(p2, eta, F_start, F_target=0.96, scheme='A')`

Eq. (10): expected inputs per successful output at the first target crossing.

### `swapping_fidelity(F, N, p1=1.0, p2=1.0, eta=1.0)`

Eq. (19): fidelity after connecting N Werner pairs in series.

### `swap_pair(left, right, p1, p2, eta)`

Project the middle qubits onto Bell outcomes and correct the end pair.

### `simulate_swapping(F, N, p1=1.0, p2=1.0, eta=1.0)`



### `nested_ab(n_levels, p2, eta, target, scheme)`

Parallel scheme with a fixed target and the actual output state at each level.

### `table_checks(computed, times, paper)`



### `run(output, plot=False)`



## [eisert_nems_entanglement.py](scripts/eisert_nems_entanglement.py)

Eisert, Plenio, Bose & Hartley, PRL 93, 190402 (2004): entanglement in NEMS chains.

### `chain_K(N, c, periodic=True, self_term=True)`

Spring constant matrix K for H = 0.5 sum p_k^2 + 0.5 q^T K q (omega=1).

### `_mode_step(omega, dt)`



### `_covariance_samples(K, times, switching_time=0.0)`

Yield covariances at ascending times, ordered as all q then all p.

### `evolve_cm(K, t, c, switching_time=0.0)`

Evolve the uncoupled vacuum, optionally ramping linearly to the final K.

### `log_negativity_pair(Gamma, i, j, N)`

Logarithmic negativity E_N = max(0, -ln(nu_tilde_-)) in units where vacuum CM = I.

### `matlab_paths(raw)`

Unpack MATLAB MP/AP blocks, retaining integer coordinates and colors.

### `matlab_paths.close()`



### `parse_matlab_eps_curves(raw, name)`

Replay the original shared-axis diagnostic, superseded by eisert_switch.

### `parse_matlab_eps_curves.to_data(pts)`



### `damped_quench_G(K, t_max=50.0, dt=0.02, kappa=None, G0=None)`

Yield the covariance matrix of the damped quench at each time step.

Zero-temperature local amplitude damping with energy decay rate kappa
(the paper says the bath coupling is chosen so this rate equals 1/Q):
both quadrature blocks damp at kappa/2 and the diffusion kappa I keeps
the vacuum (Gamma = I) steady for an uncoupled oscillator
(dG/dt = A + A^T + D = 0).

### `damped_quench_G.rhs(G)`



### `damped_quench_en(K, pair, N, t_max=50.0, dt=0.02, kappa=None)`

Endpoint log-negativity of the damped quench; see damped_quench_G.

### `_first_peak_time(times, values)`



### `run(output, plot=False, source=None)`



## [eisert_switch.py](scripts/eisert_switch.py)

Recompute lossless NEMS entanglement curves on the MATLAB source grids.

### `extract(source)`

Read the upper edge in color order. Preserve clipped vertices separately.

### `ramp(omega, duration)`

Exact linear-ramp solution of q'' + (1 + alpha*t) q = 0, alpha >= 0.

### `ramp.fundamental(frequency)`



### `staircase(omega, count, dt=0.1, denominator=None)`

Diagnostic: update coupling every 0.1 with count endpoint-inclusive levels.

### `class Pair()`

Two exchange-symmetric sites. Return log2 negativity in the vacuum-I convention.

### `Pair.__init__(self, K, second)`



### `Pair.curve(self, time, state=None, signed=False)`



### `Pair.curve.cross(x, y)`



### `compare_quench(source)`



### `peaks(pair, state)`



### `peaks.refine(i)`



### `switches(source)`



### `long_pair(n, geometry, size=4096)`

Fourier/cosine or sine quadrature for the 1,n reduced state.

### `front(pair, t0)`



### `distances()`



### `edge()`



### `independent_check(n=501, time='2764.32', size=4096)`

Full two-site PT spectrum without exchange-block reduction.

### `calibration(rows)`



### `discrete_checks(source)`



### `noisy_peaks(source)`

Local thermal Markov diagnostic, not the finite-bath model.

### `plot(out)`

The printed peak rule and the resolution-sensitive distance check.

### `plot.data(name)`



### `run(out, directory=None)`



### `run.save(name, data)`



### `run.table(name, columns, rows)`



## [encoding_order.py](scripts/encoding_order.py)

Figure 4 projection bounds and deterministic single-qubit RX synthesis.

### `target(x, caption=False)`



### `basis(x, order)`



### `rmse(residual)`



### `spectral_factor(series)`



### `rot_angles(unitary)`



### `synthesize(coeff)`

Real DC/cos/sin coefficients with a strict triangle bound below 1.

### `serial(x, angles)`

Evolve |0> with explicit RX and PennyLane-convention Rot matrices.

### `calculate()`



### `main()`



## [entropy_inversion.py](scripts/entropy_inversion.py)

Adesso, Serafini & Illuminati, quant-ph/0402124v3. Vacuum I. Logs in nats.

### `power(p, nu)`



### `entropy(p, *values)`



### `inverse(p, sp)`



### `spectrum(p, sp, d=0.0, u=0.0)`

u=0 GLEMS, u=1 GMEMS; fill the interval keeping Sp fixed.

### `en(a, b, x, y)`



### `matrix(a, b, x, y)`

Construct both correlations from symplectic invariants and verify by diagonalization.

### `node(p, a, b, printed=True)`

Eqs. (83)-(85), including the repeated mu1 of the v3 text.

### `equal_s(p, sp, d)`

At fixed Sp, solve for PT^2 common to both endpoint spectra.

### `at_ratio(p, r)`



### `error(p, r)`



### `certify()`

Independent scalar calculation at fixed Tr rho^4=1/2 and a=b=1419/1000.

### `slices()`



### `hierarchy()`



### `purity()`



### `paths(chunk)`



### `extract(source)`



### `width(p, sl)`



### `axes(key)`

Map tick positions to data. Widths read from EPS strokes.

### `compare(figs)`



### `partition()`



### `plot(out, cloud, figures, certificate)`



### `run(output, source=None, draw=False)`



### `run.save(path, data)`



### `run.summary(key)`



### `run.crossings(p)`



## [extract_nonlocal_gates.py](scripts/extract_nonlocal_gates.py)

Read the signed two-ended edges from the four arXiv:2511.04648v1 vector figures.

### `rgb(d)`



### `center(d)`



### `extract(path, panels)`



### `extract.locate(p)`



## [fiurasek_gaussian_cp_maps.py](scripts/fiurasek_gaussian_cp_maps.py)

Fiurášek, PRL 89, 137904 (2002): Gaussian transformations and distillation of Gaussian states.

### `schur_output_cm(Gamma_chi, Gamma_in)`

Eq. (7): Gamma_out = B - C^T (A + R Gamma_in R)^{-1} C, with vacuum CM = 1/2.

### `sympl_min_eig(Gamma)`



### `pt_min_eig(cm)`



### `independent_copies(cm)`

Two independent inputs in mode order A1,A2,B1,B2.

### `vacuum_project(cm)`

Project A2 and B2 onto vacuum and retain A1 and B1.

### `tmsv_cm(r)`



### `run(output, plot=False)`



## [fiurasek_optimum.py](scripts/fiurasek_optimum.py)

Fiurášek quant-ph/0204069v1, Figs. 1 and 2. Gamma = twice the covariance.

### `omega(n)`



### `err(x)`



### `least(x)`



### `sympl(n, rng)`



### `pairs()`



### `joint(a, b)`

Local Choi matrices, input modes first and output modes last.

### `bell(chi, g)`

Eqs. (9)-(10). Returns output, feed-forward gain, doubled outcome covariance.

### `precision(chi, g, d, reflected=True)`

Integrate W_in(x) W_chi(d + R x, y) directly, without Schur output formula.

### `feedback(chi, g, k)`

Evaluate the unconditional channel with displacement -K d.

### `mix(pure, g, noise, d)`

Eq. (12), posterior over the displacements given the Bell result d.

### `sqrt_pos(v)`



### `split(chi)`

Recover S_i, S_o and Eq. (13) from a pure 2+1 mode Choi matrix.

### `reduce_map(chi)`



### `project(g, sa, sb)`

Figure 2. Eight-port outcomes have one extra vacuum unit of noise.

### `logneg(g)`



### `bound_slack(g, nu)`



### `trial(rng, label, pair, n, i)`



### `optimum(label, pair)`



### `run(path, draw=False)`



### `run.values(k)`



### `plot(path, rows, bounds)`



## [fujii_background.py](scripts/fujii_background.py)

Fig.14 background coefficient diagnosis; Python 3.11 standard library.

### `npy(data)`

Decode numeric C-order NPY only; never evaluate code or unpickle.

### `load(path)`



### `polynomial(samples, original, ref, sd, margin)`



### `observe(p, c)`



### `roots(a, b, c)`



### `intervals(p)`



### `contains(interval, c)`



### `candidates(groups)`



### `sweep(groups)`



### `intersect(a, b)`



### `optimize(pairs)`



### `summary(polys, cs)`



### `run(output, source=ROOT)`



### `intersect_all(groups)`



## [fujii_capacity_sweep.py](scripts/fujii_capacity_sweep.py)

Fig. 5 right: total capacity vs input interval for V=10 at five coupling strengths.

### `reference(pdf, coupling)`



### `simulate(coupling)`



### `compare(trials, paper, omit_zero=False)`



### `plot(result, output)`



## [fujii_chain.py](scripts/fujii_chain.py)

Fujii & Nakajima, arXiv:1602.08159v2, Fig. 6 (p. 9): the five-qubit 1D
open-chain nearest-neighbour Ising reservoir (STM and PC capacities).

Compare six V at fixed tau. Clipped points cannot pass a complete curve.
The PC sensitivity without d=0 does not enter the paper comparison.

### `mean(values)`



### `sample_std(values)`

Sample standard deviation (ddof=1), matching the existing comparisons.

### `expected_combinations()`

Set of (task, tau, v) keys the reference CSV must contain exactly.

### `load_reference(path)`

Read the 84-line reference CSV into a dict keyed by (task, tau, v).

Returns {key: {"task", "tau", "v", "paper", "paper_sd"}}.  Parsing and
finite-value checks happen here; completeness is checked separately by
validate_reference.

### `validate_reference(reference)`

Require exactly the 84 expected combinations, no more and no less.

### `evaluate_point(local_mean, local_sd, paper, paper_sd, task, n_instances=N_INSTANCES)`

Per-point tolerance: delta and the 3-combined-mean-SE limit + allowance.

### `line_rmse(deltas)`



### `aggregate_local(trials)`

Per-(task, tau, v) mean, sample SD and per-instance totals.

``trials`` is the list of per-instance dicts produced by simulate().

### `build_comparison_rows(local, reference)`

One comparison row per reference point, in a fixed output order.

### `summarize_curves(rows)`

Compare visible points. Only complete curves can pass.

### `pc_sensitivity(trials, reference)`

Same fitted model, remove the background-adjusted zero-delay term.

### `_require_numpy()`



### `_spawn_rngs(index)`



### `chain_hamiltonian(rng, coupling_scale=COUPLING_SCALE, h_delta=H_DELTA)`

Five-qubit 1D open-chain nearest-neighbour Ising Hamiltonian.

Diagonal: h_delta * sum_i Z_i (Z-eigenvalue +1 for |0>, -1 for |1>), which
is the same transverse-field convention as
fujii_reservoir_capacity.hamiltonian.  Off-diagonal: exactly one
uniform[-0.5, 0.5] coupling per nearest-neighbour edge, acting as a
bit-flip on the two spins (XX-style hopping), with coupling_scale = 1.

### `simulate_instance(index)`

One random instance across all 7 tau and 6 V values.

Returns a JSON-safe dict: couplings, per-tau rows with trace errors, the
direct full-state verification on instance 0, and the per-V scores
(rank + STM/PC totals) = the per-seed per-point capacities.

### `simulate(n_instances=N_INSTANCES, workers=1)`

Run n_instances random reservoirs, optionally in parallel by instance.

Instance order is fixed (index 0..n-1) regardless of ``workers``.

### `collect_physical(trials)`

Trace-drift maximum and the instance-0 full-state verification.

### `build_metrics(trials, local, rows, summaries, physical, reference, reference_path)`



### `write_outputs(metrics, rows, output_path)`



### `main(argv=None)`



## [fujii_delay.py](scripts/fujii_delay.py)

Offline paired zero-delay sensitivity, Python 3.9 standard library.

### `roots(a, b, c)`

Real roots of a*x*x+b*x+c, using stable quadratic evaluation.

### `value(poly, x)`



### `intersect(left, right)`



### `feasible(cuts, predicate)`

Partition at every analytic boundary; also test singleton roots.

### `moments(totals, zeros, reference)`



### `point_constraint(m, allowance)`



### `rmse_constraint(ms, limit)`



### `common(constraints)`



### `conflict(constraints)`

An inclusion-minimal conflicting set; not a minimum-cardinality claim.

### `analyse(archive=ARCHIVE)`



### `main()`



## [fujii_error_bars.py](scripts/fujii_error_bars.py)

Compare Fig. 8 means and error bars under SD and hypothetical SEM readings.

### `load_reference(path)`



### `summarize(trial_path=TRIALS, reference_path=REFERENCE)`



### `main()`



## [fujii_esn.py](scripts/fujii_esn.py)

Compare all Fig. 14 points, in PDF drawing order, against paired ESNs.

### `load_trials(path)`



### `references(path)`



### `with_window(x, path)`



### `compare(x, paper)`



### `summary(rows)`



### `run(reference, trials, window, output)`



## [fujii_esn_window.py](scripts/fujii_esn_window.py)

Evaluate the shorter Fig. 5 plotting windows on the Fig. 14 ESNs.

### `draw(job)`



### `simulate(folder, workers)`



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



## [fujii_joint.py](scripts/fujii_joint.py)

Joint Fig.14 reordering/background diagnosis; Python 3.11 standard library.

### `possible(intervals, lo, hi)`

Conservative closed envelope, including numerical boundary padding.

### `solve(graphs)`



### `total(certs)`



### `graph(edges, lo, hi, polys=None)`



### `bound(edges, lo, hi)`



### `search(edges, polys, bins=32, budget=128)`



### `search.probe(c)`



### `prepare(values, groups, rule)`



### `run(output, source=bg.ROOT)`



## [fujii_lag.py](scripts/fujii_lag.py)

Check whether v2 Fig. 4c and Table II can describe the same autonomous trajectories.

### `extract(pdf, directory, ref)`

Keep only subpath lengths and calibrated time vertices absent from the old archive.

### `extract.parts(i)`



### `stitch(points, lengths, epsilon=0.0001)`

PDF reverses the subpath order, but draws each subpath forwards.

### `placements(points, missing)`

Enumerate internal omissions only. Both ends must be observed vertices.

### `recover(points)`

Do not interpolate values missing in both coordinates.

### `align(series, time, start)`

Test against every time line of the same delay at each possible origin.

### `score(pred, truth)`

Lower bound uses zero unseen residuals and the largest possible target energy.

### `evaluate(directory)`



## [fujii_mg.py](scripts/fujii_mg.py)

Closed-loop Mackey–Glass task, Fujii & Nakajima v2, Appendix A3.

### `euler(delay, steps)`



### `target(delay, train=TRAIN, test=TEST)`



### `class Reservoir()`

Retain the reduced state after each step. Evaluate substep projectors in advance.

### `Reservoir.__init__(self, h, tau, nodes)`



### `Reservoir.step(self, rho, s)`



### `fit(res, y, sigma, seed)`



### `closed_loop(res, rho, last, w, steps)`



### `boundary(y)`



### `divergence(a, b)`



### `run(case)`



### `main()`



## [fujii_mg_diagnostic.py](scripts/fujii_mg_diagnostic.py)

Post-run feedback control, excluded from Table II scoring.

### `diagnostic(args)`



### `main()`



## [fujii_mg_pairs.py](scripts/fujii_mg_pairs.py)

Paired six- and seven-qubit disorder draws for the Fig. 4c trend.

### `pair(seed)`



### `simulate(i)`



### `main()`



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



## [fujii_narma.py](scripts/fujii_narma.py)

Independent simulation of Fujii & Nakajima, arXiv:1602.08159v2, Appendix A2 Table I.

The 25 entries are test-set NMSE for the 6-qubit NARMA tasks (NARMA2 and NARMA5/10/
15/20) with a linear-regression baseline (LR) on the raw current input and four quantum
reservoir readouts at V = 1, 2, 5, 10 virtual nodes per input interval.

This module follows the Hamiltonian / sampling / washout conventions of
scripts/fujii_reservoir_capacity.py generalized from five to six qubits:

* pairwise coupling drawn once for every unordered pair from uniform[-J/2, J/2]
  (J/Delta = 1), longitudinal field h/Delta = 0.5, tau*Delta = 1;
* state = density matrix of the six-qubit chain; each input step replaces the first
  qubit with the *pure* state sqrt(1-u)|0> + sqrt(u)|1> (u = s/0.2) tensored with the
  partial trace of the remaining five qubits (never a classical mixture);
* the interval is split into ten shared substeps; at the end of the substeps selected
  for each V the expectation of (1+Z_i)/2 is read for all six qubits;
* washout 1000, train 3000, test 1000; linear readout with intercept, pseudoinverse
  with rcond = 1e-15; NMSE = test residual SS / test target SS.

### `readout_V(ro)`

Return the V value for a readout key, or 0 for the LR baseline.

### `substep_indices(v)`

Substep end indices (0-based rows of the 10-substep readout grid) for V.

The step is sampled at substeps step, 2*step, ..., SUBSTEPS, i.e. symmetric
segment ends.  V=1 samples at the single end of the whole interval.

### `signal_at(k)`

s_k for the deterministic driving signal, k >= 1 (1-indexed).

### `generate_signal(length)`

Return [s_1, ..., s_length].

### `input_amplitudes(u)`

Amplitudes (a, b) of the pure input state a|0> + b|1>, u = |b|^2.

A tiny floating-point tolerance clamps u that is within 1e-12 of the [0, 1]
range; genuinely out-of-range values still raise ValueError.

### `input_pure_density(u)`

2x2 density matrix (list of rows) of the injected pure input qubit.

### `has_expected_coherence(dm, u)`

Check that the injected qubit carries coherence (|0>/|1> off-diagonal term).

### `narma_targets(s, order, equation)`

Return y[0..L+1] (y[t] = y_t of the scalar task) for a signal list s.

Negative-time values are zero: s_0 = 0 and y_t = 0 for t <= 0.  The returned
list has length len(s) + 2, indices 0 .. L+1, with y[0] = y_0 = 0.

equation == 17 uses the NARMA2 recurrence
    y_{k+1} = .4 y_k + .4 y_k y_{k-1} + .6 s_k^3 + .1
equation == 18 uses the generalised recurrence of order ``order``
    y_{k+1} = .3 y_k + .05 y_k * sum_{j=0}^{order-1} y_{k-j}
              + 1.5 s_{k-order+1} s_k + .1

### `aligned_targets(y, washout=WASHOUT)`

Targets for the 4000 readout rows kept after the washout.

Row i corresponds to the input at 1-indexed step k = washout+1+i and its
target is y_{k+1}, so the result is [y[washout+2] .. y[L+1]].

### `nmse(residuals, targets)`

Test-set NMSE = sum(residual^2) / sum(target^2), uncentred.

### `two_digit_limit(value)`

Half of the last digit place when ``value`` is quoted with 2 significant figures.

E.g. 1.7e-5 -> 0.5e-6 = 5e-7; 4.9e-8 -> 5e-10, 3e-3 -> 5e-5.

### `monotone_decreasing(order_sequence)`

True when the values strictly decrease from LR toward increasing V.

### `hamiltonian(rng, n_qubits=N_QUBITS, j_delta=J_DELTA, h_delta=H_DELTA)`

Disordered-ensemble Hamiltonian on n_qubits (6), conventions of
fujii_reservoir_capacity.hamiltonian generalised to six qubits.

Diagonal:  h/Delta * sum_i Z_i  (Z-eigenvalue +1 for |0>, -1 for |1>).
Off-diagonal: one uniform[-0.5, 0.5] coupling per unordered pair (i < j),
acting as a bit-flip on the two spins (XX-style hopping), J/Delta prefactor 1.

### `_rest_pzero()`

(32, 5) projector masks, column i <-> original qubit i+2 of the six.

### `_full_pzero(n_qubits=N_QUBITS)`

(64, 6) projector masks for all six qubits, MSB-first bit order.

### `substep_propagators(matrix, tau=TAU_DELTA, substeps=SUBSTEPS)`

List of ten (2,2,32,32) blocks of U(tau * m / substeps).

### `step_features(blocks, sigma, u)`

One input step.

Injects the pure first-qubit state sqrt(1-u)|0> + sqrt(u)|1> tensored with the
five-qubit residual marginal ``sigma``, evolves over the shared substep grid, and
returns (readouts, sigma_new, trace_err).  readouts has shape (SUBSTEPS, 6): row m is the
(1+Z_i)/2 expectation of all six qubits at the end of substep m+1.  sigma_new is
the residual (first qubit traced out) after the full interval.

### `_evolve_direct(matrix, substep_step)`

Reusable dense propagator exp(-i H dt) for the 64-dim verification.

### `direct_verify(matrix, blocks, short_u, tau=TAU_DELTA, substeps=SUBSTEPS)`

Independent full-64-dim verification of the Kraus step_features.

Propagates the full six-qubit density matrix substep by substep and compares
every substep-end readout and the propagated residual marginal with the Kraus
implementation on the same short input sequence.

### `coherence_check()`

Verify the injected qubit is a pure coherent state, not a classical mixture.

### `fit_nmse(features, targets_local, train=TRAIN, test=TEST, rcond=RCOND)`

Linear fit with intercept and NMSE on the test slice (uncentred).

### `simulate()`

Full run: couplings, shared-substep reservoir state, NMSE table, checks.

### `build_comparison(result)`

Rows for comparison.csv and the per-item comparison section.

### `ordering_section(result)`



### `write_outputs(result, output_path)`



## [fujii_narma_lr.py](scripts/fujii_narma_lr.py)

Standard-library LR index/alignment diagnostic for Fujii & Nakajima Table I.

### `signal(k)`



### `targets(samples, order, equation)`

y[q+1] corresponds to physical time origin + q.

### `ols_nmse(x, y, lo=1000, hi=4000)`



### `tolerance(paper)`



### `run()`



### `write(result, output)`



### `main()`



## [fujii_noise.py](scripts/fujii_noise.py)

Fig. 10 readout noise: simulate or reanalyse clouds, without assigning paper parameters.

Run from control/: python3 scripts/fujii_noise.py --reference reference.csv
--ideal results/fujii-middle-20261214/trials.json --simulate --workers 4
--output results/noise/metrics.json
Offline: replace --simulate with --trials results/noise/trials.json.
NumPy/SciPy are needed only for simulation; comparison uses the standard library.

### `read_reference(path)`

Accept 1..24 anonymous points per color; never infer tau or V.

### `maximum_matching(paper, local)`

Maximum cardinality matching with a separate tolerance on each axis.

### `maximum_matching.augment(i, seen)`



### `_finite(value)`



### `clouds(trials, model=None, sigma=0.0, omit_zero=False)`

Validate all 20 instances and summarize the predeclared 4 x 6 grid.

### `compare(reference, ideal, noisy)`



### `simulate_trial(index)`



### `simulate(workers)`



### `main(argv=None)`



## [fujii_order.py](scripts/fujii_order.py)

Offline order diagnostics for Fujii Fig.14; Python 3.11 standard library.

### `certificate(adj, n=None)`

Maximum matching and Konig cover via augmenting/alternating paths.

### `certificate.augment(u, seen)`



### `compare(paper, sim, mode)`



### `load(path)`



### `analyze(path=SOURCE)`



### `main()`



## [fujii_parity.py](scripts/fujii_parity.py)

Recompute Fig. 8 capacities from archived paired per-instance trials.

### `read_reference(path)`



### `read_trials(path)`



### `summarize(trials, reference)`



### `roots(a, b, c)`



### `pass_intervals(y, z, paper, paper_sd, allowance)`

Solve |mean(y-wz)-paper| <= allowance + 3*combined_SE(w).

### `pass_intervals.ok(w)`



### `intervals(cuts, ok)`



### `intervals.add(a, b)`



### `weight_analysis(groups, reference)`



### `weight_analysis.lines(w)`



### `main()`



## [fujii_phase.py](scripts/fujii_phase.py)

Compare lag-15 phase portraits in Fujii & Nakajima v2 Fig. 4c, without phase alignment.

### `extract(pdf, destination)`

Read the pinned source figure's first Flate stream; no PDF viewer required.

### `extract.vertices(index)`



### `reference(path)`

Keep all exported vertices, including overlaps at PDF path boundaries.

### `phase(series)`

Use each lag-15 pair once, with no wraparound or amplitude rescaling.

### `distance(output, target)`

Separate unsupported generated points from parts of the target that were missed.

### `distance.directed(a, b)`



### `compare(archive, ref)`

Cross-check Table II inputs before evaluating each archived closed loop.

### `plot(rows, charts, dest)`

Draw all panels at one scale, retaining both missing and additional branches.

### `main()`



## [fujii_random_narma.py](scripts/fujii_random_narma.py)

Fujii & Nakajima Fig. 12. White inputs in the five-spin quantum reservoir.

### `readouts(h, u, tau, washout=1000)`

Keep just the last four spins. Contract the three input terms separately.

### `readouts.observable(x, y)`



### `readouts.expect(e)`



### `nmse(x, y)`



### `signal(seed=INPUT)`



### `esn_states(s, w, win, radii=RADII)`



### `simulate_baselines()`



### `simulate()`



### `extract(svg)`

Read curves, standard deviations and baselines from Poppler's page-15 SVG.

### `extract.lines(e)`



### `compare(ref, trials)`



### `compare_baselines(ref, baselines)`



### `main()`



### `main.save(f, v)`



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



## [fujii_shared_settings.py](scripts/fujii_shared_settings.py)

Offline same-setting comparison of Fujii-Nakajima Figs. 5 and 8.

### `read(path)`



### `aggregate(values)`



### `run()`



### `main()`



## [fujii_size.py](scripts/fujii_size.py)

Fig. 8, arXiv:1602.08159v2 p.11: STM/PC versus reservoir size.

Offline comparison needs only Python's standard library. Simulation additionally
needs NumPy/SciPy. N=5 is always copied from the Fig.5 middle archive, never run.
No parameter search, seed selection or change to the d=0..500 capacity.

### `expected_keys()`



### `load_reference(path)`



### `middle_trials(path=MIDDLE)`



### `validate_trials(trials, sizes=SIZES)`



### `hamiltonian(n, rng)`



### `features(matrix, bits, discard, tau, nodes=50, chunk=128)`

Retained-state channel; bounded readout blocks avoid history[bit_mask].

At N=7 the largest array is 4000*64*64 complex128 (262 MB).
Operators use 23 MB; construction is one time/spin at a time. Together
with readouts, targets and least squares this stays well below 1 GB,
with single-thread BLAS and one instance per process.

### `direct_check(matrix, tau, nodes=50)`



### `simulate_instance(job)`



### `save_json(path, data)`



### `simulate(output_dir, workers)`



### `compare(data, reference)`



### `main(argv=None)`



## [fujii_spread.py](scripts/fujii_spread.py)

Compare Fig. 8 instance-to-instance capacity spread using archived trials.

### `load_reference(path)`



### `summarize(trial_path, reference_path)`



### `main()`



## [fujii_timer.py](scripts/fujii_timer.py)

Independent simulation of Fujii & Nakajima, arXiv:1602.08159v2, Appendix A1
Fig. 11(a)(b), the six-qubit "timer" delayed-spike task.

Model / reuse
-------------
The quantum reservoir is the same six-qubit disordered-ensemble dynamics used by
scripts/fujii_narma.py (itself the six-qubit generalisation of
scripts/fujii_reservoir_capacity.py): J/Delta = 1, h/Delta = 0.5, tau*Delta = 1,
one uniform[-J/2, J/2] coupling per unordered pair, ten shared substeps per input
interval, and the (1+Z_i)/2 expectations read at the substep ends selected for
each V = 1, 2, 5, 10.  Hamiltonian, substep propagators, single-step Kraus
evolution, pure-input injection and the substep sampling table are imported from
fujii_narma.

Timer task layout
-----------------
Each trajectory has 800 input steps k = 1..800.  The input is a step function
u_k = 0 for k < 500 and u_k = 1 for k >= 500, injected as the pure qubit state
sqrt(1-u)|0> + sqrt(u)|1> (u in {0, 1} -> |0> and |1> respectively).  The first
400 steps are washed out; the kept rows are k = 401..800 (400 rows).  The
original appendix writes "400 to 800"; we take rows 401..800 and document the
convention.

For a delay d in 0..300 the target of the timer task is a single spike: it is 1
at k = 500 + d and 0 elsewhere.  All delays and all V share the same trajectories:
only the readout feature selection and the target column change.

Per-instance protocol
---------------------
10 random coupling instances are drawn from the fixed base seed 160208159
(SeedSequence([SEED, index]).spawn(2) -> coupling stream, then Haar stream).
Every instance uses 5 independent Haar pure initial states for training and
another 5 Haar pure states for evaluation.  The full six-qubit Haar pure state
is drawn once per trial and its partial trace over the input qubit becomes the
initial residual sigma (the model replaces the input qubit every step, so only
the residual marginal matters).

A shared linear readout with an intercept is trained on the 5 training
trajectories (2000 kept rows) for all 301 delays at once (matrix pseudoinverse,
rcond = 1e-15), so each V needs only one lstsq call.  For every evaluation
trajectory and every delay the squared Pearson correlation between prediction
and the single-spike target is computed over that trajectory's 400 kept rows;
the 5 evaluation trials are averaged, then the 10 systems are averaged and the
population standard deviation of the 10 system means is reported.  The capacity
for each V is the sum over d = 0..300 of the system-mean squared correlation.
Fig. 11(a) displays d = 0..100; Fig. 11(b) shows the total capacity.

Outputs
-------
--output writes metrics.json and a comparison.csv next to it (UTF-8, LF, no NaN,
paper_reproduced = false).  --reference (default results/fujii-timer-20261215/
reference.csv) gives the independently extracted paper values with header
V,delay,paper, where delay is an integer or "total" for the total capacity.
Per-point tolerance 0.02, total-capacity tolerance 1.0.

The pure-standard-library helpers (input/target layout, correlation, layered
averaging, capacity, comparison limits) run without NumPy; the quantum
propagation parts require NumPy and are exercised by the integration run.

### `timer_u(k)`

Input amplitude u_k for step k (1-indexed): 0 for k<500, 1 for k>=500.

### `generate_uu(length=STEP_TOTAL)`

u_1 .. u_length as floats.

### `spike_row(d, onset=ONSET, washout=WASHOUT, n_kept=N_KEPT)`

0-based row inside the kept window (k = washout+1 .. STEP_TOTAL) of the
single-spike target for delay d.  The spike is at k = onset + d.

### `validate_layout(step_total=STEP_TOTAL, onset=ONSET, washout=WASHOUT, delays=DELAYS, n_kept=N_KEPT)`

Boundary-timing sanity checks for the whole timer layout.

### `single_spike_target(n, row)`

Length-n list with a single 1 at ``row`` and zeros elsewhere.

### `target_row(d)`

Row of the spike inside a 400-row trajectory for delay d.

### `mean(values)`



### `population_std(values)`

Population (ddof=0) standard deviation.

### `corr_squared(pred, target)`

Squared Pearson correlation coefficient between two equal-length lists.

### `total_capacity(curve)`

Sum of the delay-resolved values (capacity over d = 0..300).

### `system_curve(trial_r2_lists, delays=DELAYS)`

Mean over evaluation trials of each delay's squared correlation.

``trial_r2_lists`` is a list (one per evaluation trial) of lists aligned to
``delays``.  Returns a delay-aligned list.

### `aggregate_systems(system_curves, delays=DELAYS)`

Mean curve and population std curve over the instances.

``system_curves`` is a list (one per instance) of delay-aligned lists.

### `parse_delay(token)`



### `load_reference(path)`

Read a reference.csv into a list of (V, delay, paper).  delay is an int
or the string "total".  Returns None when the file is absent.

### `compare_point(local, paper, tolerance)`

Absolute tolerance check; returns (delta, within).

### `capacity_ordering(capacities)`

V list sorted by descending total capacity.

### `_require_numpy()`



### `haar_full_state(rng)`

Independent Haar pure state on six qubits.

Returns (rho_full, sigma_residual): rho_full is the 64x64 density matrix of
the Haar state; sigma_residual is its 32x32 partial trace over the input
qubit (qubit 1), which is the state that feeds the step-wise evolution.

### `_spawn_rngs(index)`



### `_unitary_step(matrix, dt)`



### `evolve_readouts(matrix, blocks, sigma0)`

Run the full 800-step timer trajectory from initial residual sigma0.

Returns (grid, max_trace_err): grid has shape (400, 10, 6) and holds the
kept rows k = 401..800; row i holds the 10-substep by six-qubit readouts.

### `direct_verify(matrix, blocks, rho_full, sigma0, u_list=VERIFY_US, tau=fn.TAU_DELTA, substeps=SUBSTEPS)`

Independent full-64-dim verification of the Kraus step_features from a
Haar initial state on a short binary input sequence.

### `_columnwise_corr_squared(P, Y)`

Squared Pearson correlation per column of (n, m) arrays P and Y.

### `_feature_slice(grid, idxs, n_feat)`



### `simulate_instance(index, n_train=N_TRAIN_TRIALS, n_eval=N_EVAL_TRIALS)`

One coupling instance.

Returns (per_v_trial_r2, meta) where per_v_trial_r2[v] is a list of
``n_eval`` trial results (each a delay-aligned list of squared correlations)
and meta carries the couplings, max trace error, matrix/blocks and the first
Haar full state for a direct check.

### `simulate(n_instances=N_INSTANCES)`

Full timer-task simulation: ten instances, layered averaging.

### `build_comparison_rows(result, reference_rows)`



### `ordering_section(result, reference_rows)`



### `write_outputs(result, output_path, reference_path)`



### `main(argv=None)`



## [fujii_virtual_gain.py](scripts/fujii_virtual_gain.py)

Summarize Fig. 8 capacity gains from the archived paper markers and trials.

### `interval_direction(low, high)`



### `build()`



### `paired_summary(groups, task)`



### `main()`



## [ghz_conditional.py](scripts/ghz_conditional.py)

Fixed-action GHZ4 control under the finite-time Born measurement law.

### `calc(alpha, theta=0.2, n=9, N=4096)`

Integrate over the sufficient statistic (mean readout) by Simpson's rule.

### `run()`



### `main()`



## [ghz_feedback.py](scripts/ghz_feedback.py)

History-only GHZ4 feedback; exact finite-time Born trajectories, stdlib.

### `eigenvalues(alpha)`



### `validate(v)`



### `rotate(psi, beta)`



### `posterior(psi, c, record)`



### `measure(psi, alpha, rng)`

The auxiliary mixture index is never returned or used to collapse psi.

### `fidelity(psi)`



### `history_mask(records)`

Bayesian filter from known ++++ preparation and observed records only.

### `trajectory(rng, forced_mask=None)`



### `summary(traces)`



### `run(n=20000)`



### `main()`



## [ghz_history.py](scripts/ghz_history.py)

Paired readout-history ablation for the local GHZ4 recovery protocol.

### `coherence_after_prefix(prefix_length)`

Average each omitted diagonal measurement over all its readouts.

### `recovery_scores(amplitudes, coherence)`

GHZ+ overlap after each mask, retaining the phase of each Y flip.

### `suffix_scores(readouts)`

Conditional mean fidelity from the chronological suffix alone.

### `suffix_mask(readouts)`



### `paired_difference(traces, full)`



### `run(n=N)`



### `main()`



## [ghz_open_loop.py](scripts/ghz_open_loop.py)

Exact Born nonselective GHZ4 diagnostic; Python standard library only.

### `validate(v)`



### `initial()`



### `rotate(rho, beta)`



### `measure(rho, alpha)`



### `score(rho)`



### `simulate(schedule)`



### `schedules()`



### `run()`



### `main()`



## [ghz_policy.py](scripts/ghz_policy.py)

Intervene on the GRU carry and scalar readout of a frozen GHZ4 recurrent PPO.

### `class Intervention()`

Only intercept the controller inputs. Do not modify the physics or RNG splitting.

### `Intervention.__init__(self, net, mode)`



### `Intervention.apply(self, params, hidden, observations)`



### `export(trainer, settings, folder)`

Extract numeric network parameters only, excluding training state and optimizer.

### `replay(model, key, controls)`

Replay fixed actions with the original reset and per-step physics keys.

### `replay.step(carry, inputs)`



### `paired(values, base, *, swapped=False)`

Calculate episode-level paired differences on the same random number stream.

### `run(output, archive=DATA / 'params.msgpack', source=None)`

Replay the original seed and four fresh batches without any checkpoint selection.

## [ghz_retry.py](scripts/ghz_retry.py)

History-only adaptive GHZ retry; Python 3.11 standard library.

### `class Controller()`

Known-model filter driven only by recorded observations and own actions.

### `Controller.__init__(self)`



### `Controller.action(self, step)`



### `Controller.observe(self, alpha, record)`



### `trajectory(rng)`



### `run(n=20000)`



### `write_outputs(data, output)`



### `main()`



## [ghz_survival.py](scripts/ghz_survival.py)

Murao et al., quant-ph/9712045v1. GHZ-diagonal populations and actual yields.

### `original(source)`



### `original.points(marker)`



### `werner(n, f, omit_minus=False)`



### `xor_indices(m)`



### `step(w, op)`



### `direct(w, ops=(1, 2), limit=100)`



### `indirect(n, f, bennett=False, final=False)`



### `transition(n, limit=100)`



### `density(w)`



### `reduce_pair(rho, n)`



### `cases(n, f)`



### `table(n)`



### `table.bound(no_pair)`



### `verify()`



### `save(path, rows)`



### `run(output, source=None, plot=False)`



### `draw(dest, curves, rows, table_rows)`



### `draw.values(rs, key)`



## [ghz_threshold.py](scripts/ghz_threshold.py)

Threshold diagnostics for Murao et al., quant-ph/9712045v1, Table I and p. 3.

### `trajectory(n, f, budget, omit_minus=False)`



### `bisect(predicate, low, high, iterations=34)`



### `convergence(n, budget)`



### `convergence.final(f)`



### `pair_fidelity(n, f, omit_minus)`



### `pair_boundary(n, omit_minus)`



### `no_pair(n, fraction, decimal)`



### `grid_diagnostic(label, steps)`



### `run()`



## [green_spectra.py](scripts/green_spectra.py)

Quasi-1D Green functions, scattering, EIT and cavity spectra (arXiv:1606.04977v2).

### `svg_lines(tree)`

Apply Poppler's path transforms, retaining only polylines.

### `markers(tree, fig)`



### `extract(source, dest)`

Read the seven original panels with pdftocairo. Constants are PDF tick coordinates.

### `read_curves(path)`



### `scattering(x, phase)`

Forward and backward amplitudes at a common origin. Sites are in spatial order.

### `cascade(x, phase)`

Independent check by summing round trips, starting at the last atom.

### `eit(x)`

Eq. (32) and the coupled optical and spin coherences without division by delta.

### `dispersion(n, spacing, gamma=0.5)`

Coefficients of k_eff*d at Omega_c = Gamma' = 1. Compare (33) with (34)-(35).

### `populations(time, coupled=True, shared=True)`

Evolution in the symmetric/antisymmetric one-excitation basis.

### `cavity(x, kappa, offset, resonant=False)`

Offset is in units of kappa. Evaluate the full cavity response at each frequency.

### `sample_disorder(v, folder)`



### `analyze(v, folder)`



### `analyze.compare(tag, x, paper, observed, tol)`



### `plot_results(dest, rows, samples)`



### `plot_results.show(ax, tag, color, name)`



### `run(output, source=None, plot=False)`



## [hofmann_transfer_operator.py](scripts/hofmann_transfer_operator.py)

Hofmann, Ide, Kobayashi & Furusawa, PRA 62, 062304 (2000): fidelity and information in CV teleportation.

### `displacement(beta, n_max=28)`

D_{m,n}(beta) in Hofmann's convention [x,y]=i/2 (vacuum variance 1/4), Eq. (2).

### `transfer_operator(beta, q, n_max=28)`

Eq. (7): T(beta) = sqrt((1-q^2)/pi) sum_n q^n D(beta)|n><n|D(-beta).

### `coherent_amplitudes(alpha, n_max=28)`



### `avg_fidelity_coherent(q)`

Eq. (10): F_av = integral d^2 beta |<psi_A|T(beta)|psi_A>|^2 via Gauss-Hermite quadrature.

### `run(output, plot=False)`



## [horodecki_teleportation_singlet_fraction.py](scripts/horodecki_teleportation_singlet_fraction.py)

Horodecki, Horodecki & Horodecki, PRA 60, 1888 (1999): general teleportation channel, singlet fraction and quasi-distillation.

### `singlet_fraction(rho, d=2)`

Overlap with maximally entangled state |Psi_+> = (1/sqrt(d)) sum_i |ii>.

### `teleportation_fidelity_from_choi(rho, d=2, n_samples=200, seed=7)`

Apply the channel represented by a normalized Choi state to Haar inputs.

### `horodecki_2qubit_fmax(rho)`

Maximum Bell overlap under local unitaries.

### `filter_branch(rho, operator)`



### `quasidistillation()`

Sec. VI: filter p|Phi+><Phi+| + (1-p)|01><01| on both sides.

### `p_plus(d)`

Maximally entangled state |Psi_+> = (1/sqrt(d)) sum_i |ii> and projector.

### `sigma_F_state(F, d=3)`

Eq. (st1): sigma_F = F P_+ + (1-F) |01><01|, quasi-distillable.

### `rho_F_state(F, d=3)`

Eq. (st2): rho_F = F P_+ + (1-F)/d sum_i |i, i+1><i, i+1|, has a threshold.

### `paper_AB_filter(n, d=3)`

Sec. VII filter A_n = diag(1/n,1,1), B_n = diag(1,1/n,1/n).

### `conclusive_fraction(rho, A, B, psi)`

Output singlet fraction and success probability of the filter A x B.

### `_obj_diag(params, rho, psi, d)`



### `_obj_general(params, rho, psi, d)`



### `optimize_conclusive_fraction(rho, d=3, seed=7, general_starts=10, maxiter_general=6000, maxiter_diag=3000)`

Best output singlet fraction over local filters A x B (multi-start).

Diagonal log-parametrized filters with structured near-singular starts,
plus general complex filters from random starts. Paired near-singular
starts (A = diag(eps,1,~0), B = diag(1,eps,~0) and cyclic permutations)
cover the constructive high-fidelity filters; without them the search
misses the known 2/3 limit on the threshold state rho_F. Returns
(best F, n_starts, best filter dict). The value is a lower bound on the
sup over all filters.

### `_normalized_filter(A, B)`

Scale each filter to operator norm 1 so the success probability is physical.

### `horodecki_ppt_bound_entangled(b)`

Exact 2x4 edge PPT entangled state of Eq. (23) in Lewenstein et al. (arXiv:quant-ph/0005014).

### `run(output, plot=False)`



### `run.random_cptp_choi(d, rng)`

Choi state of a random channel from a unitary on system x environment.

### `run.partial_trace_output(rho, d)`



## [huelga_ramsey_entanglement.py](scripts/huelga_ramsey_entanglement.py)

Huelga, Macchiavello, Pellizzari, Ekert, Plenio & Cirac, PRL 79, 3865 (1997): frequency standards with quantum entanglement.

### `limit_uncertainty(n, gamma=1.0, T=1.0)`

Eq. (14): |delta_omega|_opt = sqrt(2 e / (n tau_dec T)) = sqrt(2 gamma e / (n T)).

### `uncorrelated_uncertainty(t, n, gamma, T, phase=np.pi / 2)`

Eq. (12): standard Ramsey spectroscopy on n uncorrelated ions.

### `ghz_uncertainty(t, n, gamma, T, phase=None)`

Eq. (15): GHZ state with N = T/t shots, P_n = (1 + cos(n Delta t) exp(-n gamma t))/2.

### `symmetric_dicke_basis(n)`

Normalized Dicke states |D_k> symmetrized as |k> + |n-k> for k <= n/2 (paper Eq. 24-25).

### `spin_matrices(n)`



### `generalized_ramsey_sensitivity(a, Sx_sub, Sy2_sub, n, gamma=1.0, T=1.0)`

Eqs. (21)-(22): optimal t_opt and sensitivity for transverse spin measurement S_x.

### `qfi_optimal_sensitivity(n, a, t, gamma=1.0, T=1.0, phase=math.pi / 2)`

Braunstein-Caves optimal measurement: exact QFI of dephased 2^n state after free evolution.

Local dephasing damps each computational coherence |x><y| by exp(-gamma*t*d_H(x,y));
intermediate Dicke coherences involve pairs with d_H != |k-k'|, so full-space evaluation is essential.

### `run(output, plot=False)`



## [induced_cavity.py](scripts/induced_cavity.py)

Douglas et al. (arXiv:1312.2435v3): localized photons, interactions and published FDTD points.

### `paths(root)`



### `extract(source, dest)`

Use tick spacings and translations of individual PDF form objects, excluding clipped vertices.

### `read_vertices(path)`



### `bound(x)`

Detuning, atomic population and length in lattice cells (Fig. 2 and SI).

### `coupling(r, detuning, linewidth=5.0)`

Eq. (4), absolute value at equivalent sites with the Bloch factor in g_cell.

### `spectral_envelope(length, n=65536, box=2048)`

Resolve the quadratic-band propagator in discrete Fourier modes.

### `power(x)`



### `localized(eps, upper=False)`



### `losses()`

Minimize the leading dispersive loss at fixed L, varying curvature with detuning.

### `raman_check()`

Compare S15 on a pair of atoms with the XY and XX interaction terms.

### `raman_check.pair(op)`



### `design_checks()`

Post-hoc length estimates. Compare two wavelength conventions at fixed Q.

### `interaction_comparison(v, directory, compare)`



### `analyze(v, directory)`



### `analyze.compare(tag, x, paper, result, tolerance, log=False)`



### `plot_results(path, v)`



### `plot_results.marks(a, tag, step, color=dark)`



### `run(output, source=None, plot=False)`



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



## [kitaev_majorana_wire.py](scripts/kitaev_majorana_wire.py)

Kitaev, Physics-Uspekhi 44, 131 (2001): unpaired Majorana fermions in quantum wires.

### `majorana_matrix(L, w, mu, delta)`

Real antisymmetric 2L x 2L matrix A in H = (i/4) sum A_lm c_l c_m (Eqs. 3, 5, 6).

### `single_particle_energies(L, w, mu, delta)`



### `x_pm(w, mu, delta)`

Eq. (14): x_pm = (-mu +- sqrt(mu^2 - 4w^2 + 4 Delta^2)) / (2(w + Delta)).

### `pfaffian_4x4(B)`



### `run(output, plot=False)`



## [kitaev_splitting.py](scripts/kitaev_splitting.py)

Finite open Kitaev wire, Eqs. (4)–(15), and closed-ring parity checks.

### `block(n, w=1, mu=0.5, delta=0.8, ring=False)`

Odd rows, even columns of A. Excitations are the singular values of B.

### `splitting(n, mu)`

Exact integer continuant for 10 B, using only the input matrix entries.

### `direct_svd(n)`

High precision cross-check without any determinant or characteristic roots.

### `log_fit(lengths, gaps)`



### `fit(lengths, gaps)`

Estimate the envelope and the folded frequency from the gaps alone.

### `sector_check(n, mu=0.5, delta=0.8)`

Eq. (4) on occupation bits. Adjacent 01↔10 hops, 00↔11 pairs.

### `bulk_check(w, mu, delta)`



### `run(output, plot=False)`



### `draw(output, lengths, gaps, envelope, predicted, plain)`



## [klm_linear_optics.py](scripts/klm_linear_optics.py)

Knill, Laflamme & Milburn, Nature 409, 46 (2001): efficient linear optics quantum computation.

### `klm_unitary()`

Eq. (9): 3-mode symmetric optical unitary for the NS gate.

### `fock_states(n_modes, max_photons)`



### `fock_transform_matrix(states_in, states_out, U)`

Exact bosonic transition amplitudes <s_out| phi(U) |s_in> via the permanent formula.

### `_basis_with_photon(states, im, mode, photons, anc)`

Input state with `photons` bosons in `mode` (0 or 1) tensored with ancilla amplitude.

### `run(output, plot=False)`



## [macchiavello_qpa_convergence.py](scripts/macchiavello_qpa_convergence.py)

Macchiavello, arXiv:quant-ph/9807074 (1998): analytical convergence of the QPA procedure.

### `qpa_map(weights)`

Eqs. (1)-(5) on Bell weights (a,b,c,d) in basis (phi+, psi-, psi+, phi-).

### `qpa_map_exact(weights)`

Exact 4-qubit density-matrix simulation of DEJMPS bilateral R_x(pi/2) + CNOT + even-parity measurement.

### `f_lyapunov(a, b)`

Eq. (6): f(a,b) = (2a - 1)(1 - 2b).

### `g_func(c, d)`

Eq. (8): g(c,d).

### `run(output, plot=False)`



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



## [moon_random.py](scripts/moon_random.py)

Uniform random-search baseline on the Moon AutoDot mock device.

Local baseline for the author AutoDot v1.0.1 Playground mock device, matching
the paper's random-search baseline: uniform draws over the whole gate-voltage
range with the peak filter retained.  Pure standard-library module, so the
fully runnable part can be executed and checked in an isolated snapshot; the
author's full strategy (Brownian sampling, conditional GPR/GPC, pruning and
the staged investigation) needs the upstream checkout and scientific stack,
which the maintainer provides at integration time.

Rulings fixed from upstream commit
34e0fcc6ddc2da39b65a2fe16065ffa5b278c6f7 (mock_device_demo_config.json and
Investigation/Investigation_factory.py:61-99 with
Investigation/condition_functions.py:15-45):

  * one candidate draws 3 gate voltages (x0, x1, x2); every coordinate uses
    random.Random(seed).uniform(-2000.0, 0.0);
  * coordinates 1 and 2 are the two plunger gates used by the investigation;
  * stage-1 peak check (mock_peak_check): x1 and x2 are both strictly inside
    (-1000, 0); otherwise the candidate ends at stage 1 (no peak);
  * on a peak the score is score = 100 / ||(x1, x2) - (-500, -250)|| and a
    zero distance is an error;
  * the decision to enter the high-resolution stage follows the author's
    staged investigation:
      - the first investigation, if it passes, has no history (the default
        False branch), so it ends at stage 2;
      - otherwise the history of peak-passing scores is used: with at most 10
        history scores the cutoff is 0.001; with more than 10 it is
        max(0.001, linear_quantile(history, 0.85));
      - a current score >= cutoff is recorded as stage 3 (high-resolution
        stage), otherwise stage 2;
  * each round resets the history.

The output is a per-round and total side-by-side stage comparison with the
stored full-strategy simulation
(results/moon-autodot-sim-20261209/run-*/metrics.json).  Stage-3 entries count
entries to the mock device's high-resolution investigation stage; they are NOT
the paper's success-image counts.  The paper's device-1 / device-2 reader
counts are listed separately under "paper_reference" and kept distinct, and
paper_reproduced is false.

### `_paper_means()`

Attach exact reader means to a full copy of the paper-reference block.

### `mock_peak_check(x1, x2, low=PEAK_LOW, high=PEAK_HIGH)`

Author stage-1 condition: both plunger coordinates strictly in (low, high).

### `score_at(x1, x2, target=TARGET, scale=SCORE_SCALE)`

Author stage-2 score: scale / distance to the target point.

### `linear_quantile(values, p)`

NumPy-default ('linear') quantile for a 1-D sample (pure standard library).

### `decide_stage(score, history, *, first=False)`

Return (stage, threshold) for a peak-passing score.

Only the first investigation lacks prior trials (the author's default
False branch) and ends at stage 2.  Otherwise the cutoff is 0.001 until
there are more than 10 peak-passing scores in history, when the linear
0.85-quantile of the previous scores is used (bounded below by 0.001).

### `run_round(round_num, seed, iterations=500)`

One fixed-seed round of 500 uniform candidates on the demo device.

### `_aggregate(rounds)`



### `load_strategy_metrics(seeds=DEFAULT_SEEDS, results_dir=STRATEGY_RESULTS_DIR)`

Read the five stored full-strategy metrics.json files (best effort).

### `build_comparison(rounds, totals, strat)`

Rows shared by comparison.csv and metrics.json.

### `run(iterations=500, seeds=DEFAULT_SEEDS, results_dir=STRATEGY_RESULTS_DIR)`

Run the five fixed-seed rounds and assemble the full metric document.

### `write_comparison_csv(path, rows)`



### `write_trials_csv(path, trials)`



### `write_outputs(data, trials, metrics_path)`



### `main(argv=None)`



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



## [mot_adaptation.py](scripts/mot_adaptation.py)

Frozen Fig. 5a policies on matched offsets and loading draws, without training.

### `digest(file)`



### `inputs()`



### `condition(mode, rate, offsets)`

The initial policy and the fixed rule depend on drift sign, not approach speed.

### `policy(folder, mode, rate, hashes)`

Load only a trusted local snapshot produced by this project's training scripts.

### `rollout(env, actor, offsets, draws)`

Archive raw float32 actions and the three measured terminal values.

### `infer(data, out)`

Run the six distinct initial and ten final evaluations once each.

### `initial_tag(mode, rate)`



### `interval(diff)`

Two-sided paired t interval, Bonferroni correction over eight groups by three contrasts.

### `verify(env, array, offsets, draws)`



### `compare(data, archive, out)`

Recompute every terminal reward, even when the original weights are unavailable.

## [mot_expectation.py](scripts/mot_expectation.py)

Bound the terminal ratio of expected rewards for both Fig. 5a drift conventions.

### `samples()`



### `infer(data, out)`

Evaluate only the original two zero-drift policies, with fresh environment draws.

### `drift_interval(rate)`

Include both the legend and integer-MHz readings over all 17 episodes.

### `absolute_normal()`

E|G| for the loading multiplier G distributed as N(1, 0.2 squared).

### `envelope(env)`

Bound any policy over a closed interval of offsets, relaxing joint attainability.

### `envelope.bound(start, stop)`



### `upper(bound, mode, limits, cells)`



### `lower(rewards)`

A lower confidence bound for the uncapped mean via a bounded observable.

### `evaluate(data, archive, out)`



## [mot_fig5a.py](scripts/mot_fig5a.py)

Fig. 5a continued-learning deployment for the MOT DDPG agent (Nat. Commun. 15, 8532 (2024)).

Deployment phase of Fig. 5a: after the initial 30k training episodes, exploration is
deactivated while learning continues, and the hidden detuning offset drifts at a fixed
rate (clipped at +/-5 Gamma). The per-episode random offset of the training phase is
kept and the drift is added on top ("an additional change of the environment"). The
replay memory of the initial phase is carried over so continued learning samples the
same recent-experience window (last 40k episodes) as regular training.

The initial phase reuses scripts/run_mot.py:
  .venv/bin/python -B scripts/run_mot.py --source <upstream> --output results/mot-fig5a-init-20261224       --seed 42 --heatup-episodes 1000 --training-episodes 29000 --threads 1 [--resume]

Deployment runs one process per drift rate (7 rates), resumable:
  .venv/bin/python -B scripts/mot_fig5a.py deploy --source <upstream>       --init results/mot-fig5a-init-20261224/checkpoint.pt       --output results/mot-fig5a-r1.6-20261224 --rate 1.6 [--resume]

The published Fig. 5a curves (drift inputs and reward traces) were extracted from the
journal PDF into results/mot-fig5a-20261211/drift-and-paper-curves.csv.

### `drift_offset_mhz(rate, absolute_episode, initial_episodes=INITIAL_EPISODES)`

Fig. 5a upper panel: linear ramp after the initial phase, clipped at +/-5 Gamma.

### `carry_over_replay(src, dst, old_max, new_max)`

Copy the initial replay and enlarge episode capacity from old_max to new_max.

Frames move to zlib-compressed sqlite rows with the enlarged shape (raw 50x50x26
uint8 frames for 140k episodes would need ~9 GB per rate); measurements/actions/
rewards stay as enlarged npy memmaps. The source replay is left untouched.

### `run(args)`



### `run.save(status='running')`



## [mot_fig5a_compare.py](scripts/mot_fig5a_compare.py)

Compare local Fig. 5a deployment reward traces against the published curves.

Primary metric: the smoothed reward of rate r divided by the no-drift (rate 0)
trace at the same episode. The no-drift trace is the reference because both the
published curves and the local run keep improving after episode 30k, so a fixed
pre-deployment baseline misstates the plateau. The published curves were extracted
from the journal PDF (already smoothed by the authors, moving average size 32);
local raw per-episode rewards are smoothed the same way here. Same-sign pairing:
the author's negative rates and the local negative drift are both the direction
that is hard to compensate with the action slack (see protocol.md).

### `smooth(values, window=WINDOW)`



### `load_paper(path)`



### `load_local(deploy_dir)`



### `main()`



## [mot_limits.py](scripts/mot_limits.py)

Fig. 5a. Replay terminal episodes and bound N/(25 T) at fixed offsets and noise.

### `deployment(mode, rate)`



### `write(path, obj)`



### `extract(out)`

Optional regeneration from the training checkpoint and original action replays.

### `terminal(mode, rate)`



### `reward_ceiling(env, offset, noise)`

Relax simultaneous loading and cooling. Bound |L| including cubic undershoot.

### `replay(env, offset, actions, noise)`

Use the port's own step function with the original sequence of loading draws.

### `run(data, out)`



## [mot_mixture.py](scripts/mot_mixture.py)

Common seed-weight feasibility for MOT Fig. 4b paired trajectories.

Stdlib only; reuses mot_trajectories.py readers, checks and detuning units.

### `sha256(path)`



### `range_bound(vals, p)`

Minimum possible |mean-p| over the coordinate range [min,max].

### `convex_hull(points)`



### `convex_hull.cross(o, a, b)`



### `pair_bound(v1, v2, p1, p2)`

Valid lower bound on min_w max(|mu1-p1|, |mu2-p2|).

### `analyze_constraints(labels, coords, paper, tol=TOL)`



### `pre_jump_check(red, paper, n)`



### `run(trajectories, paper_curves, output, tol=TOL)`



### `run.scope(name, keep)`



### `main(argv=None)`



## [mot_paired.py](scripts/mot_paired.py)

Replay Fig. 4b actions with matched loading noise, changing feedback or step 24 only.

### `class Replay(FixedOffsetMOT)`

按作者查表模型回放指定动作，沿用同种子的装载噪声。

### `Replay.observe(self)`

固定动作不用图像，跳过不影响装载随机数流的观测。

### `simulate(env, actions)`

重置一次，逐步施加控制，返回全部物理量和奖励。

### `effects(data)`

对同一噪声下的回合做差，计算均值、双侧配对 t 区间与胜负数。

### `main(data, output)`

核对查表数组与原始轨迹，回放五种条件，导出逐种子奖励。

## [mot_reference.py](scripts/mot_reference.py)

Fig. 5a frozen fast-drift policies normalized by three explicitly different references.

### `rules(peak, mode, rate, offsets)`

Keep the same loading peak when isolating the effect of compensating only the drift.

### `rules.command(value)`



### `normalized(value, reference, zero_value, zero_reference)`



### `run(source, out)`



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

## [mot_response.py](scripts/mot_response.py)

Offline paired Fig.4b response; Python standard library only.

### `summary(values)`



### `timing_comparison(local, paper, lag)`

All available pairs, no endpoint padding; lag delays local labels.

### `timing_comparison.aggregate(selected)`



### `analyze(stored, paper)`



### `main(argv=None)`



## [mot_slow.py](scripts/mot_slow.py)

Fig. 5a slow drifts, with explicit deployment files and a strict 110,000-episode comparison.

### `trace(directory, mode, rate)`

Reject partial, out-of-order or mislabelled deployments before smoothing.

### `longest_zero(rewards)`



### `ratio(numer, denom)`



### `summary(x, y)`



### `folder(mode, rate, slow_date)`



### `compare(mode, paper, slow_date='20261226', rates=RATES)`

All 110 fixed points are kept, including those with undefined ratios.

### `plot(rows, path)`

Keep large ratios visible and break the line wherever the denominator vanishes.

### `run(out, slow_date)`



## [mot_slow_cooling.py](scripts/mot_slow_cooling.py)

Post hoc last-action intervention at two adjacent -0.33 replacement grid points.

### `windows()`



### `load_rows(directory)`



### `extract(directory, out)`

Advance the original random stream using the actions that actually loaded atoms.

### `run(source, directory, inputs, out)`

Reproduce three logged observables before changing only action 25.

## [mot_timing.py](scripts/mot_timing.py)

Read episode spacing and drift inputs from the published MOT figure, independently of deployment.

### `save_csv(path, header, rows)`



### `endpoints(d)`

Cubic control points and extra points used to render curves are not samples.

### `read_pdf(pdf)`



### `timing(rows)`



### `drift_errors(rows)`



### `original_inputs(pdf, out)`



### `initial_shapes(heights)`

One archived seed; retain the 107 complete centered 32-sample windows.

## [mot_trajectories.py](scripts/mot_trajectories.py)

Fig. 4b trajectory statistics for the paired MOT evaluation.

Recomputes the 25-step commanded-red-detuning trajectories and terminal
rewards from the archived episodes produced by run_mot_fig4b.py, builds
seed-grouped bootstrap error bands (one whole 25-step trajectory is one
block, both conditions always share the same drawn seed set), and compares
the result with the digitized paper curve step by step.

Inputs (all already archived under results/mot-fig4b-20261211/):
  trajectories.npz : 2 x 200 x 25 x 8 float64, [condition, seed, step, col]
      0 step, 1 raw_action, 2 set_MHz, 3 offset_MHz, 4 actual_MHz,
      5 N, 6 T, 7 reward
  paper-curves.csv : 25 digitized readings for no_shift / with_shift and the
      two loading-optimum reference lines
  comparison.csv   : previous per-step table (optional consistency check)

Output:
  --output <dir>/metrics.json and a regenerated comparison.csv in <dir>.

Stdlib only (zipfile + struct parse the NPZ). No numpy, scipy or torch is
required. No machine paths or timestamps are written, and the bootstrap RNG
is fixed so two runs on the same inputs produce identical files.

### `parse_npy(raw)`

Return (dtype, shape, payload) of one .npy buffer.

### `reshape(vals, shape)`



### `read_array(payload, dtype, shape)`

Decode a typed .npy payload into (possibly nested) Python lists.

### `load_npz(path)`



### `load_paper_curves(path)`



### `quantile(values, q)`

Linear-interpolated quantile (the same rule as numpy's default).

### `first_step_at_or_above(values, threshold)`



### `mean(values)`



### `sample_sd(values)`



### `pearson(xs, ys)`



### `commanded_red_detuning(traces, gamma=GAMMA_MHZ)`

Per condition: 200 episodes x 25 steps of -set_MHz/Gamma.

### `actual_red_detuning(traces, gamma=GAMMA_MHZ)`

Local diagnostic: 200 x 25 of -(set_MHz + offset_MHz)/Gamma.

### `verify_pairing(traces, seeds, conditions, columns)`

Structural checks that both conditions share the same seeds.

### `paired_bootstrap(red, resamples=BOOTSTRAP_RESAMPLES, seed=BOOTSTRAP_SEED, alpha=ALPHA)`

Block bootstrap grouped by common seed.

One block is one whole 25-step trajectory; with_shift and no_shift are
always drawn from the same seed set to keep episodes paired. Confidence
bands are constant-width simultaneous bands derived from the alpha
quantile of the per-resample maximum absolute deviation, plus pointwise
equal-tailed intervals.

### `terminal_quantities(traces)`



### `summarize(values)`



### `transition_counts(red)`



### `check_existing_comparison(recomputed_means, existing_path, tolerance=CONSISTENCY_TOLERANCE)`

Cross-check our recomputed means against the previous comparison.csv.

### `main(argv=None)`



## [multipartite_cv.py](scripts/multipartite_cv.py)

van Loock & Braunstein, PRL 84, 3482 (2000): CV multipartite teleportation network.

### `fidelity_n(N, r)`

Eq. (fidelity): N equally squeezed single-mode states.

### `fidelity_one(N, r)`

One squeezed state of squeezing r_1 and N-1 vacua.

### `optimal_gain(N, r)`



### `optimal_gain_one(N, r)`



### `momentum_variance(N, r, g)`

Eq. (corr3): variance of p_k + p_l + g * sum_{j != k,l} p_j.

### `db_to_r(db)`



### `r_to_db(r)`



### `write_table(path, rows)`



### `extract_reference(archive)`

Extract the 12 Mathematica EPS polylines from quant-ph/9906021v2.

### `load_reference()`



### `extrema(N)`

Locate interior local maximum and minimum of F_opt(r) for N parties.

### `run(output, source=None)`



### `plot(path)`



## [murao_multiparticle_purification.py](scripts/murao_multiparticle_purification.py)

Murao, Plenio, Popescu, Vedral & Knight, PRL 80, 4079 (1998): multi-particle entanglement purification.

### `ghz_plus(n)`



### `hadamard_kron(n)`



### `project_target(rho, keep)`



### `step_p1(rho, n)`

Protocol P1: H on both copies, bilateral CNOT, keep even parity of target copy, H on control copy.

### `step_p2(rho, n)`

Protocol P2: bilateral CNOT, keep target copy in 00..0 or 11..1 (all target bits in same state).

### `fidelity_plus(rho, n)`



### `werner_type(n, f)`



### `reduced_fidelity(n, f)`



### `indirect_threshold(n)`



### `efficiency(f, direct, max_steps=100)`



### `run(output, plot=False)`



## [nakajima_multiplexing.py](scripts/nakajima_multiplexing.py)

Independent simulation of Nakajima et al., arXiv:1803.04574v1, Figs. 3 and 5.

Spatial multiplexing in quantum reservoir computing: C independent 5-qubit
transverse-field Ising reservoirs are driven by a common input stream and read
out jointly with linear least-squares weights (paper Eqs. 9-20, Sec. III).

Settings:
* H = sum_{i<j} J_ij X_i X_j + h sum Z_i, J_ij ~ U(-J/2, J/2), J/Delta = 1,
  h/Delta = 0.5 (same convention as the Fujii & Nakajima 2017 reproduction in
  this repository; the paper fixes only the dimensionless combinations),
  tau*Delta = 1 (memory capacity, Fig. 3) or 2 (NARMA, Fig. 5);
* input u_k ~ U[0, 1] injected on the first qubit as the mixed state
  rho_u = (I + (1-2u) Z)/2 (paper Eq. 9);
* temporal multiplexing: V in {1, 5, 25} samples of <Z_i> at t = v*tau/V
  (paper Eq. 13).  A single run samples all v = 1..25 and the smaller V
  values reuse the corresponding subsets;
* spatial multiplexing order c = 1..5 uses c reservoirs with independent
  couplings (nested within each trial: 5 reservoirs are simulated, the first
  c are combined; the paper draws fresh systems per order, which is
  statistically equivalent);
* washout 2000, train 2000, eval 2000; 100 trials per setting;
* memory capacity: targets u_{k-d} for d = 0..150, MF_d = cov^2/(var var) on
  the eval phase, MC = sum_d MF_d (paper Eqs. 17-18);
* NARMA2 (paper Eq. 19) and NARMA n = 5, 10, 15, 20 (paper Eq. 20) with the
  input linearly scaled to [0, 0.2]; NMSE = eval residual SS / target SS
  (uncentered, same convention as scripts/fujii_narma.py);
* ESN reference for Fig. 3B (paper Appendix B): W ~ U[-1, 1] rescaled to
  spectral radius 0.9, input weights ~ U[-0.01, 0.01], 100 ESNs per node
  count, same memory-capacity procedure.

The paper does not publish random seeds; seeds are derived deterministically
from the trial index.

### `hamiltonian(rng)`

5-qubit fully connected transverse-field Ising matrix (h/Delta = 0.5).

### `trial_operators(matrix, tau)`

Precompute per-trial operators.

Returns (blocks, obs0, obs1):
* blocks[e, k]: 16x16 Kraus blocks of U = e^{-iH tau}, row e, column k
  (qubit 1 is the most significant tensor factor);
* obs0[i, v] / obs1[i, v]: 16x16 diagonal blocks of
  O[i, v] = U(t_v)^dagger Z_i U(t_v), t_v = v*tau/25.
The state is propagated on the 16x16 reduced density operator rest:
    rest' = sum_k d_k sum_e B[e,k] rest B[e,k]^dagger,
which equals Tr_1[U (diag(d) (x) rest) U^dagger] exactly, because
Tr[O (d (x) rest)] = sum_k d_k Tr[O_kk rest] uses only the diagonal
blocks of O (the paper reads out single-qubit Z expectations).

### `reservoir_features(matrix, inputs, tau)`

Return (kept_len, N_QUBITS, V_MAX) expectations <Z_i> at v*tau/25.

Kept row i corresponds to input index WASHOUT+i (0-based); samples are
taken after injecting that input and evolving by t_v = v*tau/25 in the
Heisenberg picture on the reduced state, which is exact for the
single-qubit Z readout (see trial_operators).

### `mc_targets(inputs, kept_len)`

Target matrix (kept_len, MC_DELAYS); column d = u_{k-d}, k = kept index.

### `orders_lsq(design, targets, nodes_per_reservoir)`

Least-squares readout per spatial-multiplexing order.

design: (TRAIN+EVAL, 1 + 5*nodes_per_reservoir) with bias column first;
targets either (TRAIN+EVAL, MC_DELAYS) for memory capacity or
(TRAIN+EVAL,) for NARMA.  Returns {order: predictions_on_eval}.

The orders are nested column subsets, so one thin QR of the full training
design serves all orders: X[:, :n] = Q[:, :n] R[:n, :n], hence the
weights are the pseudoinverse solve pinv(R[:n, :n]) @ (Q^T Y)[:n] with
the same rcond as np.linalg.lstsq.  At V = 25 the design is numerically
rank-deficient (the 32-dimensional quantum state sampled 25 times), so
the cutoff matters and np.linalg.solve would amplify null-space noise.

### `memory_functions(pred, true)`

MF_d = cov^2/(var var) per delay column on the eval phase.

### `narma_targets(u, task)`

NARMA targets following the sister-paper convention.

Nakajima 2018 Eqs. (19)-(20) print the same dynamical system as
Fujii & Nakajima 2017 (this repository's scripts/fujii_narma.py,
Eqs. (17)-(18) there), whose Table I this convention reproduced.
The printed indices of Eq. (20) are internally inconsistent (the y
terms are shifted relative to the input term), so we adopt the Fujii
convention exactly, with one-step-ahead targets: kept row i, having
consumed inputs through 0-based index k = WASHOUT+i, targets y[k+1]:

    NARMA2: y[k+1] = .4 y[k] + .4 y[k] y[k-1] + .6 s[k]^3 + .1
    NARMA n: y[k+1] = .3 y[k] + .05 y[k] sum_{j=0}^{n-1} y[k-j]
             + 1.5 s[k-n+1] s[k] + .1

with y[j] = 0 and s[j] = 0 for j < 0, s = 0.2*u.
Returns y[1..L+1] (length len(u)+1; index k holds y[k]).

### `trial_mc(trial)`

Memory-capacity run; returns {order: MF array (V=25)} plus per-V MC.

For each V the readout sees only that V's virtual-node subset of the
features (paper Eq. 13), and MC sums MF_d over ALL delays d = 0..150.

### `trial_narma(trial)`

NARMA run; returns {task: {V: {order: NMSE}}}.

### `esn_memory_capacity(nodes, index)`

One ESN trial (Appendix B): spectral radius 0.9, sigma = 0.01.

### `_limit_blas_threads()`

One BLAS thread per worker: the pool already occupies all cores.

### `main()`



## [neutral_bath.py](scripts/neutral_bath.py)

Finite optical modes for the static branches of Duan, Wang & Kimble Fig. 3.

### `class Field()`

Uniform Fourier modes. Only their normalised sum interacts with the cavity.

### `Field.__init__(self, T, band, dt, period=64)`



### `Field.branch(self, coupling, decay)`

Strang step in the basis (cavity, collective excitation, bright mode).

### `grid(T, band, dt, period=64)`



### `solve(band, dt, period=64)`



### `extrapolate(coarse, fine)`



### `difference(x, y)`



### `targets()`



### `compare(band, data)`



### `waveforms()`

Test a discrete unit-norm convention inferred from the input trace alone.

### `sampled_fidelities()`

Apply the same 1024-point hypothesis to all eight gate fidelities.

### `main()`



## [neutral_binary.py](scripts/neutral_binary.py)

Correlated binary phase diagnostic; Python 3.11 standard library only.

### `group_run(a, dt, m, j, phase)`

Two bright groups, RK4 evaluated at each stage.

### `group_run.rhs(t, v)`



### `coefficients(groups, n)`

Elevate each degree-m conditional mean to degree n.

### `value(b, u)`



### `split(b)`



### `search(polys, paper, tol, guard=GUARD, max_depth=40, budget=100000)`

Convex hull exclusion; no conclusion from a failed point search.

### `evaluate(dt=grid.DEFAULT_DT)`



### `run(output, dt=grid.DEFAULT_DT)`



## [neutral_continuum.py](scripts/neutral_continuum.py)

Continuous-phase lower bound for Fig. 3D of Duan, Wang & Kimble PRA 72, 032333.

Single-active atoms are integrated over a K-node phase grid with RK4.  A
piecewise cubic Hermite interpolant supplies both the integrated loss and an
explicit continuous residual bound; a dissipative energy estimate turns the
grid bound into a bound for every continuous phase.  For N=2 the two
single-active subsets each carry weight 1/4 and the doubly-active loss is
non-negative, so half of the minimum single-active loss is a universal lower
bound.  Only the Python 3 standard library is used.  Run from
directions/control:

    python3 -B scripts/neutral_continuum.py --output replay/neutral-continuum/metrics.json

### `load_quadrature_source()`



### `hermite_b_integral(b0, A1, A2, A3)`

Integral over s in [0,1] of (b0 + A1 s + A2 s^2 + A3 s^3)^2.

### `integrate_single(a, dt, phase, dense=False)`

RK4 plus Hermite residual bound for one active atom at one phase.

### `_stats(values, a, k)`



### `analytic_bounds(refs, tol)`

Independent of the ODE grid. See the report for the norm inequalities.

### `evaluate(k=K, dt=FINE_DT, coarse_dt=COARSE_DT, models=MODELS)`



### `run(output)`



## [neutral_exchangeable.py](scripts/neutral_exchangeable.py)

Exchangeable 5-atom phase hull on K=6 grid for Fig.3D; stdlib only.

### `multisets(k, m)`



### `load_source()`



### `loss_table(d, model, step)`



### `vertex(r, t)`



### `build_vertices(t)`



### `solve(a, b)`



### `lp_certificate(P, lo, hi)`



### `verify(P, normal, lo, hi)`



### `simplify(normal, P, lo, hi)`



### `find_certificate(P, lo, hi)`



### `evaluate()`



### `run(output)`



## [neutral_figure.py](scripts/neutral_figure.py)

Read only the plotting coordinates in d77p3n.eps, never execute PostScript.

### `decode(values)`

MATLAB MP takes its start point and subsequent increments off a stack.

### `extract(archive)`



### `save_csv(path, rows)`



### `reference(archive=None)`



### `calibrate(panel, points)`



## [neutral_gates.py](scripts/neutral_gates.py)

Compare the input-output calculation to Fig. 3 of PRA 72, 032333.

### `shape_estimate(ref)`

Use Fig. 3A alone, without the cavity solver or Fig. 3B values.

### `shape_estimate.inner(u, v)`



### `wave(panel, key, coords, a, dt)`

Return shape comparisons without adjusting time or fitting a scale.

### `compute(ref, a, dt)`

Keep empirical, static, and moving-ensemble observables separate.

### `compare(ref, model, a)`



### `draw(path, results)`



### `main()`



## [neutral_modes.py](scripts/neutral_modes.py)

Fig. 3B: temporal trace, survival conditioning and optimal common mode.

Only standard library and the archived neutral_static/neutral_figure solvers.
No fitting, stochastic sampling, or change of the original figure tolerance.

### `inner(u, v, h)`



### `observables(branches, N)`

rho_nm=sqrt(w_n w_m)<r_m,r_n>/P, in symmetric sectors.

The target atomic amplitudes are eta_n sqrt(w_n). Cauchy-Schwarz
gives max_{||q||=1}|<q,sum w eta r>|²/P = ||sum w eta r||²/P.
Normalising each r first is an artificial loss-removal diagnostic.

### `provenance()`



### `compute()`



### `main()`



## [neutral_motion.py](scripts/neutral_motion.py)

Duan, Wang & Kimble, PRA 72, 032333 (2005), Fig. 3D.

Input: supplied p3 Eqs. (1,2), kappa=gamma_s=1. No training.
The unpublished phases are a seeded diagnostic ensemble, not author data.
Only spontaneous loss is averaged; output plus final excitation is used solely
for energy balance. RK4 integrates both amplitudes and energy quadratures.
Run from directions/control: python3 -B -m scripts.neutral_motion --a 1

### `_evolve(a, dt, phases, T=210.0)`

Return loss and energy residual arrays [static + samples, 32 subsets].

Subset bit i activates atom i. Row zero is static, all other rows move.
All time intervals end exactly at T; dt is the maximum step size.

### `_evolve.rhs(t, state)`



### `simulate(a, dt, samples=32, seed=505054)`

Return JSON-compatible N=2..5 loss summaries at T=210.

balance is the maximum absolute final energy residual across static and
moving branches, including the cavity and atomic excitation at T.
Each moving entry averages all 2**N branches with equal weight.
a=1 is the supplied paper convention; a=0.5 is diagnostic only.

## [neutral_motion_grid.py](scripts/neutral_motion_grid.py)

Fig. 3D phase-grid comparison for Duan, Wang & Kimble PRA 72, 032333 (2005).

In-phase (common-phase) branches are permutation-symmetric, so the m active
atomic amplitudes collapse to a single bright amplitude coupled to the cavity
by sqrt(m)*g(t); the equal-weight N-atom average follows from binomial weights.
Equal-spaced atomic phases break that symmetry and are integrated over all 2**N
branches.  Only the Python 3 standard library is used.  Deterministic phase
grids are swept and every point reported; nothing is fitted to the author data.
The reference table and tolerance are the archived panel-D values of the
existing neutral-gates comparison.  Run from directions/control:

    python3 -B scripts/neutral_motion_grid.py --output results/neutral-motion-grid-20261215/metrics.json

### `load_references()`

Read panel-D paper values and tolerance from the archived curves.csv.

### `cited_motion_mean()`

Equal-weight mean of the archived 32 nested random-phase draws.

### `_norm_width()`



### `bright_run(a, dt, m, phase, static=False)`

Reduced bright-state RK4 for m active atoms; returns (loss, balance).

### `common_loss(a, dt, phase, static=False)`

Binomial-weighted N=2..5 moving/static loss for one common phase.

### `branch_system(a, dt, phases, ns)`

Full ns-branch RK4; returns 8-slot state per subset.

### `equal_spaced(a, dt, offset, n)`

Full-branch equal-weighted moving loss for equal-spaced phases.

### `entry(value, paper, tol)`



### `evaluate(dt=DEFAULT_DT, skip_equal=False, step_halving=True)`



### `render_rows(result)`



### `run(output, dt=DEFAULT_DT, skip_equal=False, step_halving=True)`



## [neutral_phases.py](scripts/neutral_phases.py)

Fig. 3D: joint diagnostics on archived nested phase draws, stdlib only.

### `dot(a, b)`



### `solve(matrix, rhs)`

Small dense linear system with partial pivoting.

### `mixture(points, target, tolerance, budget=100000)`

Pairwise convex descent; return checked witness/separator, else unknown.

### `bootstrap(points, target, tolerance, repetitions=20000, seed=505054)`

Resample whole draws, never independently resample the four coordinates.

### `load()`



### `run(output)`



## [neutral_quadrature.py](scripts/neutral_quadrature.py)

Independent uniform-phase product quadrature; Python 3.11 standard library.

### `multisets(k, m)`

Yield occupied node counts and integer ordered-tuple multiplicity.

### `stages(k, dt)`



### `integrate(a, counts, prepared)`

One bright amplitude per occupied phase, with integrated loss/output.

### `integrate.rhs(v, stage)`



### `mix(means, n)`



### `quadrature(a, k, prepared)`



### `evaluate()`



### `run(output)`



## [neutral_sampling.py](scripts/neutral_sampling.py)

Finite iid phase-sampling diagnostic; Python 3.11 standard library only.

### `configuration_loss(counts, table)`

All 2**N computational branches, including repeated-phase subsets.

### `distribution(k, n, table)`

Exact enumeration modulo permutation, with integer ordered multiplicity.

### `summarize(rows, denominator, reference, tolerance)`



### `kl_interval(hits, trials, alpha=ALPHA)`

Conservative binomial Chernoff inversion, coverage >=1-alpha.

### `kl_interval.kl(q)`



### `mean_probabilities(rows, k, n, reference, tolerance, rng, trials=TRIALS)`



### `nested_single(k, table, references, tolerance)`

One ordered five-phase draw; four prefixes share their phases.

### `evaluate()`



### `run(output)`



## [neutral_static.py](scripts/neutral_static.py)

Numerical reproduction of Duan, Wang & Kimble (2005), PRA 72, 032333
(quant-ph/0505054), fixed-coupling reflection gate, Fig. 3A-C.

Model (formally from page 3, Eqs. 1-2 with kappa = 1 and gamma_s = 1 in the
text's -i*gamma_s convention, i.e. a = 1).  A single temporal mode f(t),
L2-normalised on [0, T], is reflected off a one-sided standing-wave cavity
containing N atoms prepared in |+>^N.  The linearised amplitude equations for
one Fock branch with n atoms in |1> are real:

    dc/dt   = -c/2 - sum_i g_i b_i - f          (cavity amplitude)
    db_i/dt =  g_i c - a b_i                     (atomic amplitudes)

All atoms in a branch are symmetric (identical amplitude b, identical g_i = g),
so the branch closes on two real amplitudes using the normalised collective
amplitude B = sqrt(n) b and the collective coupling gn = sqrt(n) g:

    dc/dt = -c/2 - gn B - f
    dB/dt =  gn c - a B

The reflected field (output) is r = f + c (signed, not re-normalised).  The
spontaneous-loss rate is 2 a sum_i b_i^2 = 2 a B^2, so the integrated loss is

    loss = int_0^T 2 a B(t)^2 dt.

The linear energy balance follows exactly from the equations above:

    int f^2 dt = int (f+c)^2 dt + int 2aB^2 dt + (c^2 + B^2)(T)

and "balance" is the residual of that conservation law with the final cavity /
atomic residual included (target < 1e-6 with a fine grid).

The gate builds on the branch dynamics: |+>^N decomposes into binomial(N,n)
branches of weight binomial(N,n)/2^N; the ideal CPHASE-like transformation
maps the all-zero branch to -1 and every other branch to +1.  The fidelity is
therefore ( sum_n w_n eta_n O_n )^2 with O_n the *normalised* (per-branch)
signed overlap of the reflected field with the input and eta_0 = -1, eta_n = +1.
The empirical comparator is the paper's original form
sum_{n>=1} binomial(N,n)/2^N * 1/(1 + n g^2)  (n = 0 excluded).

Only the Python standard library is used (RK4 integration, trapezoid
quadrature).

### `_raw_pulse(t, T)`

Unnormalised Gaussian pulse f = exp(-((t-T/2)/(T/5))^2).

### `_trap(y, h)`

Composite trapezoid integral of samples y on a uniform grid step h.

### `branch(n, g, T, a, dt)`

Solve one Fock branch and return observables.

Parameters
----------
n : int
    Number of atoms in |1> for this branch (collective coupling sqrt(n) g).
g : float
    Per-atom coupling strength in units of kappa = 1.
T : float
    Pulse/dynamics horizon, t in [0, T].
a : float
    Atomic decay parameter (a = 1 matches the non-Hermitian -i*gamma_s
    text value; a = 0.5 is the diagnostic variant).
dt : float
    RK4 step size (the grid is adjusted so T/dt is integral).

Returns
-------
dict with keys
    t         : time grid [0..T], both endpoints included
    incident  : L2-normalised input f on the grid
    reflected : signed output f + c on the grid (not re-normalised)
    overlap   : <f, r> / ||r||  (normalised signed inner product)
    loss      : int 2 a B^2 dt  (spontaneous loss)
    balance   : energy-conservation residual incl. final residual

### `gate(N, g, T, a, dt)`

Full |+>^N reflection gate: binomial-weight the Fock branches.

Returns a dict with keys
    fidelity  : ( sum_n w_n eta_n O_n )^2, w_n = binom(N,n)/2^N,
                eta_0 = -1, eta_{n>0} = +1
    loss      : sum_n w_n loss_n
    empirical : sum_{n>=1} w_n/(1 + n g^2)  (paper's original form, n=0 out)
    balance   : sum_n w_n balance_n (energy residual, diagnostic)

## [nonlocal_gates.py](scripts/nonlocal_gates.py)

Coherent matching sums for Arlt, Krenn & Gu, arXiv:2511.04648v1.

### `ideal(gate, dims)`



### `covers(edges, required, free=())`

Exactly one hit at each required port, arbitrary multiplicity at free ports.

### `boundary(cover, n)`



### `author_check(th, edges, local, free=())`

Compare actual multisets of colored edge sets, before summing amplitudes.

### `author_check.signature(collection)`



### `amplitudes(matches, n, unsigned=False)`



### `compare(amps, target)`



### `evaluate(edges, gate, dims, th=None)`



### `double_teleport(edges, d)`



### `blocks(d)`

Fig. 3f repeated motif. For odd d omit the unused input and its shifted output.

### `cascade(edges, th=None)`

Two copies of Fig. 3d. Keep exactly two photons at the interface.

### `cascade.paths(first)`



### `run(th=None)`



## [odd_cat_transfer.py](scripts/odd_cat_transfer.py)

Opatrný, Kurizki and Welsch, quant-ph/9907048v1, Figs. 2–7.

### `surfaces(eps, wigner)`

Follow both edges of each MATLAB triangle from its EPS stack.
Recover grid indices using connectivity, without using the heights.

### `paths(eps)`



### `extract(source)`



### `resource(r, n, cutoff=256)`

Equal counts and equal beam splitters. Conditional state by continuity at r=0.

### `conditional(beta, lam, sub, nmax=192)`

Coefficients of D(-beta)|cat> from displaced coherent states.
First and second moments of the diagonal filter give overlap and density.

### `conditional.shifted(a)`



### `fourier(lam, sub, order=96)`

Output characteristic function divided by the Hermite weight.

### `fourier.kernel(x)`



### `fourier.wigner(x, p)`



### `fixed_output(lam, sub, beta=0.1 + 0.2j, n=28)`

Conditional wavefunction for Fig. 4 and both readings of Eq. (23).

### `parity_grid(b, x, p)`

W(x,p)=<D(2z) parity>/pi, with z=(x+ip)/sqrt(2).

### `parity_grid.evaluate(z)`



### `mesh(k, grid)`



### `transfer(sub, data, record)`



### `waveforms(i, data, record)`



### `entanglement(paths2, record)`



### `entanglement.entropy(r, n)`



### `save(path, header, rows)`



### `run(output, source=None, plot=False)`



### `run.record(name, x, p, y, calc, scale, shown=None)`



### `draw(curves, dest)`



## [olivares_ips_teleportation.py](scripts/olivares_ips_teleportation.py)

Olivares, Paris & Bonifacio, PRA 67, 032314 (2003): inconclusive photon subtraction teleportation.

### `tau_eff(tau, eta)`

Eq. (13): effective transmissivity.

### `click_prob(x, te)`

Eq. (14): p_11(x, tau_eff).

### `fidelity_ips(x, te)`

Eq. (22): average coherent-state teleportation fidelity with IPS resource.

### `fidelity_twb(x)`

Eq. (23): standard twin-beam average fidelity.

### `fidelity_ips_series(x, te, n_max=48)`

Direct evaluation of the Fock-basis double sum in Eq. (21) (with eta=1, tau=tau_eff).

### `diff_number_squeezing(x, te)`

Eq. (15): normalized variance of n_a - n_b.

### `thresholds(te)`



### `parse_fidelity_eps(path)`

Extract the four IPS fidelity curves and the TWB dash segments of Fig. 4.

The EPS (Mathematica via PScript5) draws the plot inside a clip rectangle; the
four IPS curves are the longest polylines, and the dashed TWB line is rendered
as many short polylines. Axis calibration uses the tick-mark coordinates.
Returns dict(curves={tau_eff: [(x, F), ...]}, twb_points=[(x, F), ...]).

### `parse_fidelity_eps.to_x(px)`



### `parse_fidelity_eps.to_f(py)`



### `parse_fidelity_eps.points(p)`



### `parse_xvstaueff_eps(path)`

Extract the solid x_th(tau_eff) curve of Fig. 5 from the arXiv source EPS.

The solid curve is split into four polylines at internal breakpoints; they chain
end-to-start. Calibration uses the major tick marks: px 939 <-> tau_eff 0.5,
px 2488 <-> 1.0, py 1504 <-> x_th 0, py 547 <-> 1 (the curve endpoints sit exactly
at (0.5, 0) and (1, 1), and the paper's own x=1/3 dash-dot line lands at py 1185).
Returns [(tau_eff, x_th_paper), ...] sorted by tau_eff.

### `parse_xvstaueff_eps.points(p)`



### `compare_fig5_eps(curve_pts)`

Compare the digitized Fig. 5 x_th curve against local Brent roots of Eq. (22).

### `compare_fig4(fig4, curves_ref=None)`

Pointwise comparison of the digitized Fig. 4 against Eqs. (22) and (23).

Documented narrow allowance for curve (a)'s first point, which sits on the bottom
frame line (F=0.5) and appears pinned there by the plotting tool (inferred, author
unconfirmed): one leading point within 4 units of the frame, deviation <= 8 units,
all other points within tolerance. The mechanism is marked as inferred.

### `run(output, source=None, plot=False)`



## [opatrny_photon_subtraction.py](scripts/opatrny_photon_subtraction.py)

Opatrny, Kurizki & Welsch, PRA 61, 032302 (2000): CV teleportation by photon subtraction.

### `resource_coeffs(q, n1=0, n2=0, r1=0.0, r2=0.0, k_max=36)`

Eq. (34): normalized diagonal Fock amplitudes c_k of the conditionally entangled state.

### `entropy_bits(c)`



### `cat_amplitudes(alpha, n_max=32)`

Normalized odd cat (|alpha> - |-alpha>) Fock amplitudes a_n.

### `displacement_matrix(beta, n_max=32)`

Fock matrix elements D_{m,n}(beta) = <m|exp(beta a^dag - beta* a)|n> in [x,p]=i units.

### `teleportation_out(alpha, q, n_sub=0, r_bs=0.0, n_max=32, n_grid=101, beta_max=8.5)`

Exact Hofmann transfer operator T(beta) = 1/sqrt(pi) sum_n c_n D(beta)|n><n|D(-beta).

### `marginal_x(rho, x_grid)`

Position probability density |<x|psi>|^2 in [x,p]=i units (vacuum pi^{-1/2} e^{-x^2}).

### `fringe_visibility(xs, px)`

Central interference fringe visibility (P_peak - P(0)) / (P_peak + P(0)).

### `run(output, plot=False)`



## [opo_spectrum.py](scripts/opo_spectrum.py)

Below-threshold OPO spectrum and comparisons with digitized vector plots.

### `quadratures(x, efficiency, bandwidth_ratio)`

Takeno Eq. (2), with total power efficiency and bandwidth_ratio = 2 Omega.

### `checked(path, digest)`



### `write_table(path, rows)`



### `comparison(series, model, x, paper, value, tolerance, **extra)`



### `save(output, rows, **metadata)`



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

## [ordering_bounds.py](scripts/ordering_bounds.py)

Adesso & Illuminati, quant-ph/0506124v2. Vacuum I, logarithms in nats.

### `pt(a, b, q, p)`



### `lower(x)`



### `pure_nu(m)`



### `switch(s, d)`



### `glems(s, d, g, printed=False)`

Eq. (39). Eq. (37) assigns the interior solution to LOW g.

### `eq37(a, b, q, p, g)`



### `eq37.m(x)`



### `printed29(a, b, q, p)`

Both printed coefficients, including 2 c_+ c_+. Also test GMEMS.

### `printed29.m(t)`



### `wolf_m(cm)`



### `optimum(a, b, q, p)`

Vectorized minimum of f^2/D on the Wolf ellipse. Return sqrt(m-1).

### `sample(u)`



### `million()`



### `gmems_cm(s, d, g)`



### `branches()`



### `crossing(s, d)`



### `surfaces()`



### `old_grid()`



### `fixed_pt()`



### `raster(path)`



### `extract(source)`



### `entropy(x)`



### `compare(fig)`



### `draw(out, cloud, rows)`



### `run(output, source=None, plot=False)`



### `run.curve(name)`



### `run.printed(cm)`



## [osborne_nielsen_ising_entanglement.py](scripts/osborne_nielsen_ising_entanglement.py)

Osborne & Nielsen, PRA 66, 032110 (2002): entanglement in a simple quantum phase transition.

### `binary_entropy(x)`



### `wootters_concurrence(rho)`



### `ising_correlations(lam, r, beta=np.inf, gamma=1.0)`

Eqs. (20)-(24) for the transverse-field Ising/XY chain at inverse temperature beta.

### `ising_correlations.omega(phi)`



### `ising_correlations.tanh_w(phi)`



### `ising_correlations.G(k)`



### `two_site_rho(lam, r, beta=np.inf)`

Eq. (26): two-site reduced density matrix.

### `single_site_entropy_ground(lam)`

Ground-state single-site entropy |0> (broken symmetry for lambda>1), Eq. (33)-(35).

### `thermal_single_site_entropy(lam, beta)`



### `run(output, plot=False)`



## [osborne_surfaces.py](scripts/osborne_surfaces.py)

Osborne and Nielsen, quant-ph/0202162v1. Compare the seven MATLAB EPS figures.

### `paths(body)`

Matlab MP consumes the starting point and relative steps in stack order.

### `mesh(triangles, fig)`

Use edge displacement in x only. Height does not affect the x projection.

### `extract(src)`



### `axes(fig, i, j)`



### `nodes(order)`



### `xx_kernel(lam, n)`

Zero-temperature gamma=0. Integrate the sign on both sides of the Fermi point.

### `kernel(lam, gamma=1.0, temp=0.0, order=384)`



### `pairs(g, r, literal=False)`



### `concurrence(m, xx, yy, zz)`



### `corr(lam, r, gamma=1.0, temp=0.0, order=384)`



### `line_rows(v)`



### `surfaces(v)`



### `compare(rows, key, tolerance=6)`



### `rescale(rows)`



### `critical_window()`

Integrate the Ising modes at high precision on either side of the cusp.

### `distance_scan()`



### `temperature()`



### `temperature.fun(t)`



### `spectrum_check()`



### `summarize(lines, grid, window, distances, roots, thermal, checks)`



### `summarize.eof(c)`



### `plot(folder, lines, grid)`



### `run(output, source=None, draw=False)`



## [parker_cv_entanglement.py](scripts/parker_cv_entanglement.py)

Parker, Bose & Plenio, PRA 61, 032305 (2000): CV entanglement quantification and purification.

### `gaussian_entanglement_exact(alpha, beta)`

Eqs. (40)-(42): 2r = arcsinh(1/(alpha*beta)), binary von Neumann entropy.

### `gaussian_kernel_entanglement(alpha, beta, n=140, delta=0.04)`

Eqs. (29)-(35): rectangle-rule discretization of the integral kernel eigenvalues and trace.

### `swap_P_gaussian(alpha, beta)`

Eq. (44): g(a,b) = a^4 + a^2 b^2 + 1; P_swap = 2[g(a,b)g(b,a)-1], P_0 = 2 a^4.

### `cat_entanglement(A0, d, n=260, L=6.5)`

Von Neumann entropy of the reduced kernel for Eq. (23) with real A0, A1 = sqrt(1-A0^2).

### `swapped_cat_entanglement_a0b0(A0, d, n=260, L=7.0)`

Eq. (47) at mu = a = b = 0 (outer-branch overlap factor exp(-2 d^2) as printed in Eq. (47)).

### `run(output, plot=False)`



## [parker_phase.py](scripts/parker_phase.py)

Parker v1: zero-gain contours and the density of the Gaussian readout.

### `class Readout()`



### `Readout.__init__(self, mu)`



### `Readout.amplitudes(self, b)`



### `Readout.polynomial(self, b)`



### `Readout.evaluate(self, a, b)`



### `Readout.crossings(self, b, limit)`



### `Readout.mass(self)`

Integrate each pair of Gaussian terms over the whole readout plane.

### `probabilities(readout, n)`

Midpoint integration split at both exact window edges in physical a.

### `compare(readout, rows, scale, details)`



### `write_json(path, data)`



### `main()`



## [parker_surfaces.py](scripts/parker_surfaces.py)

Parker, Bose & Plenio v1. Reconstruct original meshes, then compare independent projections.

### `extract(folder, target)`

Read MATLAB relative links, in PostScript stack order. No theoretical heights used.

### `entropy(eigenvalues)`



### `spectrum(coeff, d=1)`

Each mode lies in a span of at most two Gaussian packets with overlap s.

### `initial(p, d)`



### `cat_kernel(p, d)`



### `coefficient(a, b, mu, d=1.0, literal=False)`



### `integral(a, b, mu, d=1.0, limit=8, rate=20)`

Eqs. (17)–(23). Integrate modes 2 and 3 after the inverse shift, before normalization.

### `eq47(a, b, d=1.0)`



### `spatial(coeff)`



### `gaussian(alpha, beta)`

Keep the first 201-point calculation and every refinement.

### `gaussian_swap(alpha, beta, mu)`



### `projection_row(i, j, mu)`



### `save(path, rows)`



### `compare(rows, field='E')`



### `swaps(rows, mu)`



### `run(output, eps_dir=None)`



### `plot(path)`

Show the signed gain in the same coordinates for each account of Figure 5.

### `plot.mat(key)`



## [peters_affine.py](scripts/peters_affine.py)

Post-hoc offline re-pooling of the Peters revised Fig. 4c SAC affine cooling
curve (hot condition, +12.5 MHz / 800 microK, all 100 time points).

Pure standard-library only (Python 3.9+). Reads the saved numpy evaluation
archives with zipfile + struct + ast.literal_eval (curve_n is a <i8 scalar,
curve_mean is <f8 length 100), pools the frozen-author and the retrained
five training seeds by survivor count, enumerates all 5^5 with-replacement
paired-seed draws (3125) and compares that full bootstrap distribution with a
finite 2000-draw sample (stdlib MT19937, seed 4026). Leave-one-out over the
five seeds locates which trained policy drives the start-time gap.

This is a LOCAL diagnostic and an offline recomputation. It does not re-run
the official 97/100 acceptance from results/peters-sac-20261212/metrics.json
and it does not repeat the survivor-group diagnosis of CAVITY_COMPARISON.md.

Run from directions/control:
    python3 -B scripts/peters_affine.py --output results/peters-affine-20261215/metrics.json
The parent directory is created automatically and comparison.csv is written
beside the JSON output (LF endings).

### `read_npy(raw)`

Parse one .npy member -> (header dict, descr, shape, payload bytes).

### `load_curve(path)`

Return (curve_n int, curve_mean list of N_TIMES floats) from an npz.

### `sha256_bytes(path)`



### `pooled(records)`

Weighted mean of per-seed curves by survivor count.

### `draw_delta(indices, author, trained)`

Pool author and trained curves over the same seed indices (paired).

### `quantile(sorted_vals, q)`

numpy-style linear interpolation quantile.

### `col_stats(deltas, center, spacings)`

Per-column population SD (ddof=0) and per-draw max standardized deviation.

### `bands(sd, critical, spacings, delta)`



### `build_records(root, seed_dir, paths_by_seed)`



### `main()`



## [peters_affine_actions.py](scripts/peters_affine_actions.py)

Check the high-temperature affine decisions before and after SAC export.

### `compare(name, source, training)`



### `class compare.Controller()`



### `compare.Controller.__init__(self)`



### `compare.Controller.predict(self, observation, deterministic)`



### `main()`



## [peters_blocks.py](scripts/peters_blocks.py)

Compare the complete row-blocked hot affine group to Peters revised Fig. 4.

### `archive(raw, source, dest)`

Keep test records, validation rewards and hashes, without any model objects.

### `validate(folder)`



### `prefix_check(folder)`

Compare the nine validations before interruption, without selecting on them.

### `rebuild(folder=FOLDER)`



### `plot(result, output)`

Render both affine comparisons with their own paired simultaneous bands.

## [peters_crossing_cases.py](scripts/peters_crossing_cases.py)

Replay only the three differing crossing counts from the pinned Peters release.

### `replay(source, output)`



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



## [peters_energy.py](scripts/peters_energy.py)

Recompute Peters Fig. 4 paired statistics from episode arrays using count matrices.

### `counts(rng, samples, draws)`

One column per shared test seed. Each row is a resampled cohort.

### `estimate(x, rng, draws=DRAWS)`

Rows of x are metric-policy pairs. Missing values depend on each pair.

### `aggregate(point, boot)`



### `compare(mean, replicas, terms, episodes)`



### `input_data(z, scenario, side, root)`



### `calculate(side, path, root=OLD)`



### `run(out, path=DATA)`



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



## [peters_kernels.py](scripts/peters_kernels.py)

Replay Peters Fig. 4c with the second 64x64 linear map evaluated in row blocks.

### `blocked(layer)`



### `blocked.apply(x)`



### `actor(policy)`



### `assignments()`



### `worker(task)`



### `check_cases(root, policies, ref, out)`



### `merge(baseline, folder)`



### `evaluate(root, out, jobs)`



## [peters_online.py](scripts/peters_online.py)

Reconstruct Fig. 7 online rewards from the legacy Peters MLP trainer's monitors.

### `require(ok, reason)`



### `read_monitor(path)`



### `extract(source, dest)`

Copy only the learning measurements. Do not load serialized model code.

### `reconstruct(events, total)`

SB3 stores every simultaneous completion before logging each fourth episode.

### `crossing(groups, window=1)`



### `compare(folder, output)`



### `plot(output, result)`

Plot the same bins as the CSV, including the two points around warm-up.

## [peters_operations.py](scripts/peters_operations.py)

Structural operation counts for the six Peters revised Fig. 4d controllers.

Pure standard library. Counts one forward control update and compares it with
the supplied author operations.json; the energy/retention Pareto view is only
a local diagnostic using archived AuthorFig4.json. Not a latency measurement.

### `class Counter()`



### `Counter.__init__(self)`



### `Counter.add(self, label, ops)`



### `Counter.total(self)`



### `mm(rows, inner, cols)`

Dense m x k times k x n: m*n*k multiplications and m*n*(k-1) additions.

### `add_depth(c)`



### `add_preprocessing(c)`



### `count_differentiator()`



### `count_affine()`



### `count_mlp(hidden)`



### `count_kalman()`



### `source_update()`

Cross-check the estimation assumptions against the pinned controller loops.

### `source_update.calls(duration, size)`



### `count_particle(basis=None)`



### `compute_counts()`



### `sha256_file(path)`



### `max_numeric_diff(a, b, prefix='')`



### `read_fig4(data)`



### `dominates(a, b, objectives)`



### `nondominated(records, objectives)`



### `pareto_diagnostics(records)`



### `build_metrics(root)`



### `write_csv(path, metrics)`



### `main()`



## [peters_particle_search.py](scripts/peters_particle_search.py)

Run the author's particle search, journaling its eight-episode tasks between stage writes.

### `class CheckpointPool()`



### `CheckpointPool.__init__(self, pool, connection, stage)`



### `CheckpointPool.map(self, run_chunk, tasks)`



### `main()`



## [peters_probe.py](scripts/peters_probe.py)

Localize the Fig. 4c discrepancy without changing the weights, noise or seeds.

### `implementation(mode, layer)`



### `alternatives(layer)`



### `probe(src, dest)`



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



## [peters_selection.py](scripts/peters_selection.py)

Rebuild ad938ca Fig. 4 from published evaluation records, without the trainer.

### `read(path)`



### `require(ok, name)`



### `digest(path)`



### `selection(log, name, family)`



### `record(folder, name, expected)`



### `pdf_curves(path)`

Only the pinned Matplotlib PDF. First three strokes follow the SAC legend.

### `source_curves(pdf, output)`

Use the recorded vector coordinates offline or extract them from the figure.

### `rng()`



### `compare(a, b, width)`



### `bars(keep, energy)`



### `pool(counts, means)`



### `curve(counts, means, m2, source)`



### `rebuild(pdf_path=None, output=None)`



### `write(result, output)`



## [peters_survival.py](scripts/peters_survival.py)

Rebuild Fig. 4c and bound fixed-policy test-seed sampling error.

### `member(archive, name, dtype, shape, fmt)`



### `load(path)`



### `require_close(actual, expected)`



### `cluster_se(scores)`



### `score_bound(sides, t)`

Upper bound the norm of centered cluster scores from margins.

### `common_interval(records, common_masks, t)`



### `point_energy(records, total, mean, common_masks)`



### `analyze(root, paired=None)`



### `main()`



## [peters_training.py](scripts/peters_training.py)

Peters et al. Fig. 7. Compare the authors' simulation log with arXiv v1.

### `extract(pdf)`

Read local plot coordinates. The ticks and bars share one transform.

### `save(path, columns, rows)`



### `load_points(path)`



### `bin_log(path)`



### `compare(points, groups, steps, output)`



### `compare.crossing(final)`



## [peters_transmission_calibration.py](scripts/peters_transmission_calibration.py)

Recalculate Peters et al., arXiv:2606.30765v1 Fig. 6, at the plotted transverse slice.

### `matching_source(inputs)`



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



## [peters_update.py](scripts/peters_update.py)

Compare new, frozen-controller simulations with Peters et al. af85637.

Read only the author's numeric files. Run the unmodified simulation drivers first
as described in PETERS_UPDATE_COMPARISON.md. No model fitting or selection.

### `same(a, b)`



### `compare_bundle(reference, run)`



### `seed_mean(series)`

Each training seed has the same weight, regardless of survivor count.

### `reward_summary(data)`



### `kernel(speed, force, grid=GRID)`

Average opposing acceleration in m/s², omitting low-support bins.

### `summarize_curve(v, f, curve)`



### `grouped(bundle, policies)`



### `save_csv(path, header, rows)`



### `evaluate(root, out)`



### `evaluate.add(family, scenario, metric, ref, value)`



## [peters_v1.py](scripts/peters_v1.py)

Compare separate Peters v1 simulations, author archives and printed values.

### `cooling(trace)`

Weighted three-parameter fit on all supported time samples.

### `cooling.decay(time, amplitude, tau, offset)`



### `points(data, index=19)`



### `displayed(series)`

The extra clipping in reproduce_fig4.py does not apply to Table I.

### `peak_width(x, y, maximize)`



### `score(series)`



### `crosscheck(pdf, ref, baseline)`



### `write_csv(folder, file, header, rows)`



### `compare_sweeps(folder, pdf, ref, new, a, b)`



### `compare_sweeps.point(panel, axis, x, model, metric, vertex, archive, local, shown, n, alt)`



### `table_comparison(folder, ref, a, b, traces)`



### `table_comparison.order(t)`



### `friction(folder, pdf, new)`



### `training(folder)`



### `compare(inputs, output)`



## [peters_v1_uncertainty.py](scripts/peters_v1_uncertainty.py)

Diagnostic only: delete one equal block of trajectories at a time, refit tau.

### `refits(blocks)`



### `jackknife(estimates)`



### `main(source, output)`



## [plot_birnbaum_delay.py](scripts/plot_birnbaum_delay.py)

Plot the comparison from the archived or recomputed CSV.

## [plot_birnbaum_ideal.py](scripts/plot_birnbaum_ideal.py)

Overlay the yz or zz curves and show deviations in units of half a line width.

### `plot(source, output, *, zz=False)`



## [plot_boozer_modes.py](scripts/plot_boozer_modes.py)

Plot both original theory lines, the stationary model and jump cross-checks.

### `plot(directory)`



## [plot_chain_fort.py](scripts/plot_chain_fort.py)

Plot only the archived measurements and calculations. Never bridge missing points.

### `draw(source, output)`



## [plot_fujii_esn.py](scripts/plot_fujii_esn.py)

Plot paper and simulated Fig. 14 capacities in the same coordinates.

### `plot(table, output)`



## [plot_fujii_mg.py](scripts/plot_fujii_mg.py)

Plot the autonomous segment and 15-step embeddings from the saved CSV.

### `render(folder)`



## [plot_fujii_noise.py](scripts/plot_fujii_noise.py)

Fig. 10 clouds including all unpaired and negative observations.

### `plot(source, destination)`



## [plot_fujii_size.py](scripts/plot_fujii_size.py)

Fig. 8 capacity differences, in units of the fixed per-point tolerance.

### `draw(rows, output)`



## [plot_measurement_feedback.py](scripts/plot_measurement_feedback.py)

Plot saved final-policy and local-reference energies; no new sampling.

### `plot_comparison(output, physical, saved, fixed, ground)`

Plot all preset scales; bands describe trajectories, not uncertainty of means.

### `main()`



## [plot_optimizer_benchmark.py](scripts/plot_optimizer_benchmark.py)

从归档指标绘制推荐点的无噪声得分曲线；不重跑搜索、不拟合数据。

### `main()`

读取 metrics.json，输出同名 PNG/PDF；曲线为重复均值而非最优 oracle。

## [plot_peters_energy.py](scripts/plot_peters_energy.py)

Paired differences for the three definitions in the author's Fig. 4 analysis.

## [plot_peters_v1.py](scripts/plot_peters_v1.py)

Show Peters v1 paper points next to the independent simulations.

### `sweeps(folder)`



### `force(folder)`



## [plot_qnd_layer.py](scripts/plot_qnd_layer.py)

Show the fixed-angle discrepancy and the separate EPS hypothesis.

### `data(model, field)`



## [plot_robust_lower.py](scripts/plot_robust_lower.py)

Plot only digitized Fig. 16 lower-panel strokes, with all local simulations.

### `plot(data, output)`



## [plot_timer_recycling.py](scripts/plot_timer_recycling.py)

Plot either archived comparison, with original axis units.

### `plot(source, output)`



## [prepare_peters_v1.py](scripts/prepare_peters_v1.py)

Reduce the author CSVs and the independent simulator blocks to portable arrays.

### `reference(source, output)`



### `read_batch(folder, key)`



### `aggregate(x)`

Episode-level mean and population SEM at each time, before attrition.

### `force_pairs(points)`



### `force_summary(samples, bounds)`



### `local(folder, output)`



## [qnd_dashed.py](scripts/qnd_dashed.py)

Kimble Fig. 4. Physical spectra and a separate check of log plot scales.

### `amplitude(x, curve, s)`



### `compare(path, axes)`



### `summary(rows, name)`



### `paired(rows, base, squeezed)`



### `envelope(lo, hi, s, S)`



### `envelope.term(u)`



### `exclude(points, s_range, tolerance=TOL, dx=0.0, dy=0.0)`

Bound vertical slope from ratios to the valley. No optimization.

### `run(output)`



## [qnd_ellipses.py](scripts/qnd_ellipses.py)

Kimble et al. gr-qc/0008026v2 Figs. 5-9: lossless noise ellipses.

Pure Python 3.11 standard library.  Uses the archived 117-vertex fixed-angle
x-grid, p=1, s=e^{-2R}=0.1, K=2p/[x^2(1+x^2)] and the lossless shear
b1=a1, b2=a2-K a1.  Outputs summaries only; no pixel data are used.

### `k_of_x(x)`



### `arccot(k)`



### `minor_axis_angle(k)`

phi=arccot(K/2)/2 = atan2(2,K)/2, stable for all K>0.

### `target_spectrum(name, k)`



### `readout(name, k)`

Return (zeta, cos zeta, sin zeta).

### `input_factor(name, k)`

L with V_in=L L^T in the paper's lambda convention.

### `stable_g(name, k)`

G=M L written without subtracting nearly equal terms.

### `covariance_from_g(g)`



### `principal(v, det=None)`

Eigenvalues and major-axis line angle in [0, pi).

### `boundary_stats(name, k, g, w0, w1)`

Unit-circle boundary samples through L then M, returning V and projection.

### `evaluate(name, x)`



### `relerr(a, b)`



### `line_diff(a, b)`



### `frob(v)`



### `dec_atan(z, eps)`



### `dec_cov(name, kd)`



### `dec_spectrum(name, kd)`



### `main(output)`



## [qnd_fixed.py](scripts/qnd_fixed.py)

qnd_fixed: independent analysis of the Fig. 4 fixed-angle dashed curve.

Paper: Kimble, Levin, Matsko, Thorne & Vyatchanin, "Conversion of conventional
gravitational-wave interferometers into quantum nondemolition interferometers
by modifying their input and/or output optics", Phys. Rev. D 65, 022002 (2002);
arXiv:gr-qc/0008026v2.

Object of study
---------------
The dashed curve in Fig. 4 of the paper, captioned as a squeezed-input
interferometer with *fixed* input squeeze angle, p = I0/ISQL = 1,
s = e^{-2R} = 0.1, drawn using the paper's Eq. (52) area.  The curve plotted
by the authors was digitized into ``reference.csv`` (curve name "fixed",
101 vertices).  The present script asks, independently of the earlier
Eq. (52) implementation:

  1. Is there ANY frequency-independent input covariance (or, equivalently,
     any fixed squeezing angle and squeeze factor) that reproduces the whole
     dashed curve within the 3 % amplitude tolerance used for the other
     Fig. 4 curves ?
  2. What interval boundaries / counterexample follow from the physics ?
  3. Does any residual deviate because of the Eq. (52) angle or a numerical
     factor, and by how much ?

Model
-----
For a Gaussian input carrying a fixed (frequency-independent) covariance
matrix V = [[a, g], [g, b]] (in vacuum units, vacuum = [[1, 0], [0, 1]]),
the output strain-noise power is

    W(K) = (a K^2 - 2 g K + b) / (2 K),

where K = 2p/[x^2(1+x^2)] is the optomechanical coupling, x = Omega/gamma,
and p = I0/ISQL.  The Fig. 4 plotted amplitude is sqrt(W(K))/x.  Therefore
    amplitude^2 * 2 K x^2 = a K^2 - 2 g K + b          (quadratic in K).

A physical (i.e. realisable Gaussian) input satisfies
    a > 0, b > 0,  a b - g^2 >= 1      (Heisenberg-Robertson bound).

A pure squeezed vacuum has a b - g^2 = 1 and is parametrised by (R, lambda):
    a = cosh 2R - sinh 2R cos 2lambda
    b = cosh 2R + sinh 2R cos 2lambda
    g = sinh 2R sin 2lambda
The paper's Eq. (52) / fixed-angle case is s = e^{-2R} = 0.1 with lambda
such that the multiplier at K=1 equals s (the implemented curve).  Model
evaluations are closed-form, fits are numerical; there is no training, sampling or selection.

Outputs
-------
--output <dir>/metrics.json   : summary machine-readable metrics.
<dir>/comparison.csv          : per-point original value, this value, delta,
                                condition, plus K and best-fit context.

Pure Python 3 standard library only.  Run with ``python3 -B``.

### `Kc(x, p=P_FIG4)`

K = 2p / (x^2 (1+x^2)), Eq. (19).

### `arccot(K)`

Principal arccot, in (0, pi/2).

### `squeeze_R_from_s(s)`

R = -ln(s)/2.

### `eq52_multiplier(K, s=S_DEFAULT)`

Multiplier M of the implemented fixed-angle formula (Eq. 52 area).

M = (cosh R cos Phi - sinh R sin Phi)^2
  + (cosh R sin Phi - sinh R cos Phi)^2
  = cosh 2R - sinh 2R sin(2 Phi),  Phi = arccot K.

### `W_eq52(K, s=S_DEFAULT)`

Noise power of the implemented fixed-angle model, W = M (1/K+K)/2.

### `cov_of_eq52(s=S_DEFAULT)`

Exact covariance (a, g, b) that reproduces the Eq. (52) model.

Because W = (a K^2 - 2 g K + b)/(2K) with W = M(1/K+K)/2 and
M = cosh 2R - sinh 2R sin 2Phi, comparison gives
a = b = cosh 2R, g = + sinh 2R (lambda = +pi/4 in the vacuum-unit
convention; the opposite sign is the same physics).  This is a pure
squeezed state: a b - g^2 = 1.

### `W_cov(K, a, b, g)`

W(K) for a general fixed input covariance (vacuum units).

### `cov_from_squeeze(R, lam)`

Covariance (a, b, g) of a pure squeezed vacuum, vacuum-unit basis.

### `det_cov(a, b, g)`

Determinant a b - g^2 (>= 1 physical, = 1 pure squeezed).

### `amplitude_from_cov(x, a, b, g, p=P_FIG4)`

Fig. 4 amplitude sqrt(W)/x for a fixed covariance model.

### `amplitude_eq52(x, s=S_DEFAULT, p=P_FIG4)`

Fig. 4 amplitude of the implemented Eq. (52) fixed-angle model.

### `load_fixed(path)`

Load the Fig. 4 'fixed' curve points as (x, y), sorted by x.

### `max_rel_err(points, a, b, g, p=P_FIG4)`

Max over the points of |model - y|/y for a covariance model.

Invalid (negative-power) points return a huge error.

### `all_rel_errs(points, a, b, g, p=P_FIG4)`

List of (rel_err, x, y, model) sorted by rel_err descending.

### `refine_1d(f, lo, hi, steps=2000)`

Grid search then golden-section on the best bracket (1-D).

### `grid_2d(f, x0, x1, n1, y0, y1, n2)`

Coarse 2-D grid returning all candidate minima (param, value).

### `refine_nm(f, x0, steps, iters=600, tol=1e-12)`

Deterministic Nelder-Mead simplex refinement from a starting point.

### `pair_bound(points, tol=TOL, p=P_FIG4)`

Necessary determinant bound for all pairs, exact for decimal inputs.

Rows of M are (K_i,-1). Each diagonal of M V M^T is bounded by
(1+tol)^2 R_i. Its determinant is at most their product.

### `fit_pure_squeeze(points, tol=TOL, p=P_FIG4)`

Candidate (R, lambda) pure squeezed vacuum; returns params and max error.

### `fit_pure_squeeze.obj(R, lam)`



### `fit_physical_cov(points, tol=TOL, p=P_FIG4)`

Candidate physical (a, g, b) with a b - g^2 >= 1; returns params/error.

### `fit_physical_cov.obj(a, g, b)`



### `fit_angle_fixed_s(points, s=S_DEFAULT, tol=TOL, p=P_FIG4)`

Candidate fixed lambda for the paper's s = 0.1 (the 'angle hypothesis').

### `fit_angle_fixed_s.obj(lam)`



### `fit_scale_factor(points, tol=TOL, p=P_FIG4)`

Candidate constant factor f multiplying the Eq. (52) amplitude curve.

### `fit_scale_factor.obj(f)`



### `best_quadratic_fit(points, p=P_FIG4)`

Least-squares quadratic Q(K) = a K^2 - 2gK + b fitted to the targets
R_i = 2 K_i y_i^2 x_i^2.  Unconstrained (may be unphysical).  Used to
decide whether the plotted dashed curve is itself a fixed-covariance
model (residuals ~ reading precision) or a different function.

### `implied_quadratic(points, anchor_idx, p=P_FIG4)`

Exact quadratic Q(K)=aK^2-2gK+b through the targets R_i of three
chosen anchor points (the 'counterexample' covariance the dashed curve
would imply when interpreted as a fixed input covariance).

Returns the parameters, determinant (must be >= 1 to be physical), and
the residuals of that quadratic at all points.

### `reading_baseline(comparison_path)`

Per-curve max relative amplitude errors of the *other* Fig. 4 curves
already written by the earlier qnd-optics run.  These quantify how well
the extraction machinery reproduces curves drawn from the same PDF, i.e.
the figure-reading + model noise floor.

### `_solve3(A, r)`

Solve the 3x3 system by Cramer's rule (determinants explicit).

### `_solve3.det3(M)`



### `main(argv=None)`



## [qnd_gwinc.py](scripts/qnd_gwinc.py)

Recover Fig. 4 paths and simulate them with pygwinc 0.6.2.

### `vertices(path)`



### `simulate(x, mode)`



### `simulate.projected_power(field)`



## [qnd_journal.py](scripts/qnd_journal.py)

Read PRD Fig. 4 independently of the spectra, then compare amplitudes.

### `bitmap(path)`



### `runs(values)`



### `axes(ink)`

Use labeled ticks, since three edges of the box extend past the ticks.

### `axes.locate(pixels, center, radius=4)`



### `strokes(ink)`

Isolated eight-connected dashes, allowing for diagonal rasterization.

### `extract(ink)`



### `amplitude(x, name, s=0.1)`



### `ruler(records)`



### `convert(scale, pixel, width, sign)`



### `bounds(name, lo, hi)`



### `interpolate(points, x)`



### `read(path)`



### `compare(records)`



### `archive()`



### `run(output, pbm=None, reference=REFERENCE)`



## [qnd_layer.py](scripts/qnd_layer.py)

Kimble et al. Fig. 4. Separate physical predictions from an EPS layer fit.

### `fixed(log_x, params)`

log x_plot=a+b log x, log y_plot=c+d log y. Unit power, Eq. (52).

### `fit(u, v, axes='xy', r=None)`



### `fit.residual(z)`



### `other(x, mode, params)`



### `bandwidth(r)`



### `bandwidth.crossing(t)`



### `slope_bounds(x, y, lines, r)`

Eliminate the vertical offset from all pairs of log-error bands.

### `score(errors)`



### `analyze()`



## [qnd_loss.py](scripts/qnd_loss.py)

Effective-loss discrimination for Kimble et al. Table II and Figs. 13-14.

Kimble, Levin, Matsko, Thorne and Vyatchanin, Phys. Rev. D 65, 022002
(2002), arXiv:gr-qc/0008026v2.  Pure Python 3.11 standard library.

### `analytic_minimum(mode, loss, s=S)`

Closed-form (mu, p) for the four Table II schemes.

### `loss_interval(mode, quantity, printed, tol)`

Monotone inversion of a printed mu or p for the admissible loss.

### `table_analysis()`

Three loss hypotheses and interval inversion of all printed Table II values.

### `check_figures()`

Re-evaluate every archived Fig. 13/14 point with the original model.

### `figure_loss_constraints()`

Respect caption parameters; invert only the loss-bearing amplitude scale.

### `build()`



### `write_outputs(metrics, rows, output)`



### `main()`



## [qnd_minimax.py](scripts/qnd_minimax.py)

Exact rational certificate after deterministic two/three support discovery.

### `det(v)`



### `inverse(v)`



### `quad(v, k)`



### `root(value, power=4)`



### `load_points(path=REFERENCE)`



### `solve(points)`



### `solve.distance(i, j)`



### `solve.feasible(e)`



### `main(argv=None)`



## [qnd_optics.py](scripts/qnd_optics.py)

Theory models for Kimble, Levin, Matsko, Thorne and Vyatchanin.

"Conversion of conventional gravitational-wave interferometers into quantum
nondemolition interferometers by modifying their input and/or output optics",
Phys. Rev. D 65, 022002 (2002); arXiv:gr-qc/0008026v2.

Pure Python 3 standard library (``math`` only).  The routines implement the
analytic input/output relations of the paper and are meant to be called
directly and checked against the published curves (Figs. 4, 10, 12-14 and
Table II).  There is no training and no fitting: every function is a direct
evaluation of the closed forms.

Conventions (all dimensionless, same as the paper)
---------------------------------------------------
x     = Omega / gamma                  (signal frequency in arm half-bandwidths)
p     = I_o / I_SQL                    (power reaching the beam splitter)
K     = 2p / (x^2 (1 + x^2))           (optomechanical coupling, Eq. 19)
s     = e^{-2R}                        (squeezed-noise power factor, default 0.1)
loss  = epsilon*                       (effective loss parameter, default 0.01)

``noise(...)`` returns sqrt(Sh(Omega))/h_SQL(Omega), i.e. the *amplitude*
noise ratio (not the power spectral density ratio).

### `Kc(x, p)`

Dimensionless optomechanical coupling K = 2p/(x^2(1+x^2)), Eq. (19).

Parameters
----------
x : float, > 0
    Omega/gamma.
p : float, > 0
    I_o/I_SQL.

Returns
-------
float

### `arccot(K)`

Principal arccotangent for K>0 (in (0, pi/2)).

### `_squeeze_multiplier(K, s)`

Eq. (52) multiplier for a fixed squeeze angle lambda = -pi/4.

M = (cosh R cos Phi - sinh R sin Phi)^2
  + (cosh R sin Phi - sinh R cos Phi)^2,
with Phi = arccot K and R = -ln(s)/2.

### `noise(x, p, mode, s=S_DEFAULT, loss=LOSS_DEFAULT, fig4=False)`

Amplitude noise ratio sqrt(Sh(Omega))/h_SQL(Omega).

Parameters
----------
x : float, > 0
    Omega/gamma.
p : float, > 0
    I_o/I_SQL.
mode : str
    One of ``'conv'`` (conventional), ``'si'`` (squeezed input),
    ``'vo'`` (variational output), ``'sv'`` (squeezed + variational) or
    ``'fixed'`` (fixed input angle lambda = -pi/4, Eq. 52).
s : float, optional
    Squeezed-noise power factor, e^{-2R}.  Default 0.1.
loss : float, optional
    Effective loss epsilon*.  Default 0.01; use ``loss=0`` for the
    lossless Fig. 4 curves.  Not used by ``'conv'``, ``'si'`` and
    ``'fixed'`` whose approximate loss forms keep the (1/K+K)/2
    dependence (Table II of the note).
fig4 : bool, optional
    If True, additionally divide by ``x`` (the Fig. 4 plotting
    normalization).  The Fig. 4 powers themselves are chosen separately:
    p = 10 for ``'vo'``/``'sv'`` and p = 1 for the other modes.

Returns
-------
float
    The square root of Sh(Omega)/h_SQL^2(Omega), i.e. the amplitude.

### `fig4_curve(x, mode, p=None, s=S_DEFAULT)`

Fig. 4 curve value: lossless noise divided by x.

Per the drawing convention of Fig. 4 the lossless (``loss=0``) amplitude
is additionally divided by ``x``, and the power is p = 1 except for
``'vo'`` and ``'sv'`` which use p = 10.

Parameters
----------
x : float, > 0
    Omega/gamma.
mode : str
    One of the five schemes.
p : float, optional
    Power I_o/I_SQL.  Default: 10 for ``'vo'``/``'sv'``, 1 otherwise.
s : float, optional
    Squeezed-noise power factor.

Returns
-------
float

### `filters(z)`

Two filter-cavity parameters for realizing a frequency-dependent angle.

Input
-----
z : float in [0.3, 30]
    z = (Lambda/gamma)^4 = 2 p, the dimensionless power parameter of the
    variational/squeezed designs (Fig. 10 and Eq. 89).

Returns
-------
(xi1, xi2, d1, d2) : tuple of floats
    ``xi1``, ``d1``: detuning (in units of its own half bandwidth) and half bandwidth
    (in units of gamma) of cavity 1; ``xi2``, ``d2`` the same for cavity 2.
    ``xi1 > 0 > xi2`` and ``d1, d2 > 0``.

Notes
-----
Eq. (89): P = 4z, Q = (1+sqrt(1+P^2))/2, A+- = (Q +- sqrt(Q))/P,
xi1 = 1/(2A+) + sqrt(1 + 1/(2A+)^2),
xi2 = 1/(2A-) - sqrt(1 + 1/(2A-)^2),
d1  = sqrt(P/(8 xi1 sqrt(Q))),
d2  = sqrt(P/(-8 xi2 sqrt(Q))).

### `sideband_phase(x, xi, d)`

Phase (rad) of one sideband pair through a single filter cavity.

Upper sideband (theta_+): atan(xi + x/d).
Lower sideband (theta_-): atan(xi - x/d).

### `filter_phase_sum(z, x)`

Sum of the four sideband phases of the two-cavity filter, Eq. (81).

Returns theta_+(1) + theta_-(1) + theta_+(2) + theta_-(2).

### `restored_angle(z, x, theta=THETA)`

Frequency-dependent angle restored by the two-cavity filter.

theta - (alpha_+ + alpha_-)/2  (Eq. 81) with each per-cavity sideband
phase equal to atan(xi +- x/d).  For the cavities of ``filters(z)`` this
equals arccot K(x) to machine precision (checked mod pi in the tests).

### `modpi_error(a, b)`

Circular (mod pi) absolute difference between two angles in radians.

### `_minimize_noise_over_x(p, mode, s, loss, a=0.001, b=1000.0, tol=1e-12)`

Golden-section search for argmin_x noise(x, p, mode, s, loss).

### `_power_for_min_at_one(mode, s, loss)`

Bisection on p such that the noise minimum is placed at x = 1.

g(p) = x*(p) - 1 is monotone increasing, so a log scan brackets the root
and bisection refines it.  Purely numerical (Table II requirement).

### `_power_for_min_at_one.g(p)`



### `minimum(mode, s=S_DEFAULT, loss=LOSS_DEFAULT)`

Table II optimized-amplitude minimum and its power.

For the four Table II schemes ('conv', 'si', 'vo', 'sv'), numerically
optimize the frequency (via golden-section) to get mu = min_x sqrt(Sh)/h_SQL
and solve for the power p that places that minimum at x = Omega/gamma = 1.

Parameters
----------
mode : str
    One of ``'conv'``, ``'si'``, ``'vo'``, ``'sv'``.
s : float
    Squeezed-noise power factor (default 0.1).
loss : float
    Effective loss epsilon* (default 0.01).  Must be > 0.

Returns
-------
(mu, p) : tuple of floats
    mu = min over frequency of the amplitude noise ratio; p = I_o/I_SQL
    placing the minimum at x = 1.

Notes
-----
Analytic closure (used only as an independent check in the tests):
conv -> (1, 1); si -> (sqrt(s), 1); vo -> (loss^{1/4}, 1/sqrt(loss));
sv -> ((s loss)^{1/4}, sqrt(s/loss)).  The fixed-x=1 values are reported
separately (see ``noise`` with x=1).

### `scaled(x)`

Eq. (130) frequency variable Omega* = x sqrt((1+x^2)/2).

### `universal(u)`

Fig. 12 normalized amplitude sqrt(((Omega*/sigma)^2+(sigma/Omega*)^2)/2).

``u = Omega*/sigma``.  At u = 1 the curve is minimal (value 1).

### `fig13_curve(x, sigma=1.0)`

Fig. 13 curve: universal(scaled(x)/sigma), sigma in {.32, 1, 3.2}.

### `fig14_curve(x, sigma=1.0)`

Fig. 14 curve: Fig. 13 curve times 0.18/sqrt(x) (sigma adds 0.56).

## [qnd_pair.py](scripts/qnd_pair.py)

Two lossless cavities and exact rational feasibility, standard library only.

### `rotation(x, pair)`



### `coefficients(pair)`



### `phase_one(A, b, exact=True)`

Exact phase-I tableau (unrestricted 4 variables split into 8).
Return max(-artificial variable); negative proves infeasibility.
Bland index tie breaking; all pivots replayable using Fractions.

### `phase_one.pivot(r, s)`



### `rational_band(lo, hi)`



### `constraints(ts, bands, signs)`



### `constraints.add(row, rhs)`



### `verify_enclosure(row, ranges)`

Bracket the two roots of each quadratic using exact nominal x,y values.

### `verify_enclosure.residual(a, b, ratio)`



### `cases(rows, ids)`



### `prove(rows, ids, exact=True)`



### `summary(rows, angles)`



### `build()`



### `main(argv=None)`



## [qnd_phase.py](scripts/qnd_phase.py)

qnd_phase: compare readings of the Fig. 4 fixed-angle squeezed-input curve.

Paper: Kimble, Levin, Matsko, Thorne & Vyatchanin, "Conversion of conventional
gravitational-wave interferometers into quantum nondemolition interferometers
by modifying their input and/or output optics", Phys. Rev. D 65, 022002 (2002);
arXiv:gr-qc/0008026v2.

Scope
-----
The earlier qnd-optics / qnd-fixed / qnd-minimax runs fixed the *covariance*
of the dashed "fixed-angle" curve of Fig. 4 (Eq. (52) region) and searched for
a frequency-independent Gaussian input that reproduces all 101 archived
vertices.  The present script does NOT repeat that covariance search.  It only
varies the *writing of the angle* (rotation/phase convention) inside the
Eq. (52) model and a small set of paper-based alternatives, and compares each
candidate against the same archived vertices with the same 3 % amplitude
tolerance.

All candidates are deterministic closed forms: no training, no sampling, no
point-by-point fitting and no parameter search.  Every angle and squeeze
factor comes either from the paper's text/equations or is explicitly marked
"local".  Pure Python 3 standard library only.

Conventions (identical to qnd_fixed)
-------------------------------------
x     = Omega / gamma,  p = I0/ISQL = 1,  s = e^{-2R} = 0.1,
K     = 2p / (x^2 (1+x^2)),  A = sqrt(W) / x  (Fig. 4 amplitude),
W     = Sh / h_SQL^2 in power units; for a fixed input covariance
        W = (a K^2 - 2 g K + b) / (2 K).

A pure squeezed vacuum has, in vacuum units,
    a = cosh 2R - sinh 2R cos 2lambda,   b = cosh 2R + sinh 2R cos 2lambda,
    g = sinh 2R sin 2lambda.
The physical law derived in qnd-fixed relates the paper's printed angle to the
local basis by lambda_local = -lambda_paper (cross-correlation g has the
opposite sign).  The paper's fixed angle is printed lambda = -pi/4, hence the
local value is +pi/4; this sign convention is printed in the report.

Outputs
-------
--outdir DIR/metrics.json   : per-scheme pass / max / mean / worst point,
                              the Eq. (52) three-writings consistency check,
                              and the qnd-optics reading baseline.
DIR/comparison.csv          : long table, 101 points x 15 candidates.

Run (in the directions/control directory, relative paths kept):
    python3 -B scripts/qnd_phase.py --outdir results/qnd-phase-20261215
    python3 -B -m unittest discover -s tests -p 'test_qnd_phase.py'

### `Kc(x)`

K = 2p/[x^2(1+x^2)], Eq. (19), with the fixed Fig. 4 power p=1.

### `arccot(K)`

Principal arccot, in (0, pi/2), for K>0.

### `squeeze_R_from_s(s)`

R = -ln(s)/2.

### `cov_from_squeeze(lam, s=S_DEFAULT)`

(a, b, g) in vacuum units for a pure squeezed vacuum at angle lam.

### `_eq52_hyper(s=S_DEFAULT)`



### `W_eq52_direct(K, s=S_DEFAULT)`

W = [s(K+1)^2 + (K-1)^2/s] / (4K), the direct Eq. (52) writing.

### `W_eq52_rotated(K, lam=math.pi / 4.0, s=S_DEFAULT)`

W = (1+K^2)/(2K) [cosh2R - sinh2R cos2(lam - Phi)], Phi = arccot K.

This is the rotation/phase-writing form of Eq. (52): the fixed input
squeeze angle lam written relative to the frequency-dependent phase
Phi = arccot K acquired by the interferometer.

### `W_eq52_multiplier(K, s=S_DEFAULT)`

W = [cosh2R - sinh2R sin2Phi] (1/K + K)/2, the multiplier writing.

### `amplitude_general(x, cov_fn, theta_fn)`

Fig. 4 amplitude for an input covariance cov_fn(x) -> (a,b,g) and a
homodyne readout angle theta_fn(x).  theta must not be 0 (mod pi).

### `_const_vacuum(x)`



### `_schemes()`



### `_schemes.amp_eq52_direct(x)`



### `_schemes.amp_eq52_rotated(x)`



### `_schemes.amp_eq52_multiplier(x)`



### `_schemes.amp_si(x)`

Eq. (48): squeezed input, frequency-optimal angle, phase readout.

### `_schemes.amp_vo(x)`

Eq. (58): vacuum input, variational output zeta = Phi (no loss).

### `_schemes.amp_sv(x)`

Eq. (73): fixed input lam = +pi/2 local, variational output.

### `_schemes.amp_rot_lambda_minus(x)`

Rotated writing with lam = -pi/4 (the other sign reading).

### `_schemes.amp_angle_beta(x)`

Rotated writing with Phi replaced by beta = arctan x.

### `_schemes.amp_angle_beta_comp(x)`

Rotated writing with Phi replaced by pi/2 - beta = arccot x.

### `_schemes.amp_angle_one_over_K(x)`

Rotated writing with Phi replaced by its low-frequency leading
term 1/K (arccot K ~ 1/K for large K).

### `_schemes.amp_conf_readout_pi4_vac(x)`

Vacuum input, fixed homodyne readout theta = pi/4.

### `_schemes.amp_conf_sq_readout_pi4(x)`

Squeezed input at the frequency-optimal angle, readout theta=pi/4.

### `_schemes.amp_conf_sq_readout_pi4.cov(x)`



### `_schemes.amp_conf_input_pi4_varread(x)`

Fixed input lam = +pi/4, variational readout zeta = Phi.

### `_schemes.amp_conf_input_pi4_varread.cov(x)`



### `_schemes.amp_lf_input_lambda0(x)`

Input lam fixed at the low-frequency optimal lam = 0, phase readout.

### `_schemes.amp_lf_input_lambda0.cov(x)`



### `_schemes.amp_lf_eq52_angle0(x)`

Rotated writing with the frequency-dependent phase fixed to 0.

### `load_fixed(path)`

Load all 101 Fig. 4 'fixed' vertices as (x, paper), sorted by x.

### `sha256_of(path)`



### `reading_baseline(comparison_path)`

Per-curve max relative amplitude error of the *other* Fig. 4 curves
already reproduced by qnd-optics.  This is the figure-reading + model
noise floor of the same extraction machinery.

### `evaluate(points, amp)`

Return dict(pass_3pct, max_rel_error, mean_rel_error, worst_point).

### `eq52_consistency(points)`

Max relative spread of the three Eq. (52) writings across the points.

### `max_pair_difference(points, amp_a, amp_b)`

Max relative difference between two candidate curves (checks identity).

### `main(argv=None)`



## [qnd_rotation.py](scripts/qnd_rotation.py)

Offline Fig.4 inversion; Python 3.11 standard library, no fitting.

### `coupling(x)`



### `amplitude(x, lam)`



### `modulo_interval(a, b)`

Closed circular interval returned as ordinary intervals in [0,pi].

### `allowed(x, y, tol=TOL)`

Invert the general SI noise underlying Eq.52, both cosine branches.

### `contains(intervals, a)`



### `distance(a, b)`

Minimum geodesic distance between unions of closed arcs.

### `minimum_range(sets)`

Exact shortest circular arc meeting every allowed set, via endpoints.

### `cot_intervals(arcs)`

cot(lambda-theta), theta=-pi/4. Include both inverse branches.

### `triple_bounds(ts, bands)`

Affine f(t): f2=(1-w)f1+w*f3. All branch choices retained.

### `certificate(rows, sets)`

A triple rejecting even arbitrary affine cot; stronger than physical cavity.

### `load_source(path)`



### `baseline(rows, curve)`



### `build(source=None)`



### `main(argv=None)`



## [qnd_scales.py](scripts/qnd_scales.py)

Kimble Fig. 4: test independent positive logarithmic axis scales.

### `vertices(eps=None)`



### `q(r)`



### `slope(r, s)`



### `tails(points)`



### `tails.gap(i, j)`



### `tails.rise(i, j)`



### `tails.secant(i, j)`



### `run(output, eps=None)`



## [qnd_source.py](scripts/qnd_source.py)

Kimble et al. Fig. 4. Archive comparison and quadratic lower bound.

### `k(x)`



### `bounds(points, radius)`

Enclose absolute divided-difference sums of D for each sign.

K and D=4*y^2/(1+x^2) decrease with x. Keep the axis calibration fixed.
Rational arithmetic after mapping log coordinates to floats.

### `certificate(rows, lines)`



### `band(group, mode)`

Fig. 4 log-linear paths vs SQL, and exact roots of K+1/K=target.

### `band.read(x)`



### `run(output)`



## [qnd_source_plot.py](scripts/qnd_source_plot.py)

Plot re-digitized EPS vertices, independent propagation and amplitude errors.

## [qnd_spectrum.py](scripts/qnd_spectrum.py)

qnd_spectrum: reverse-infer K / SQL normalisation from the Fig. 4 fixed-angle
spectrum.

Paper: Kimble, Levin, Matsko, Thorne & Vyatchanin, "Conversion of conventional
gravitational-wave interferometers into quantum nondemolition interferometers
by modifying their input and/or output optics", Phys. Rev. D 65, 022002 (2002);
arXiv:gr-qc/0008026v2.

Scope
-----
The dashed "fixed" curve of Fig. 4 (Eq. 52 region) is the only Fig. 4 curve
that the project reproduces at > 3 % (27.48 % max, 14/101 points).  Earlier
runs excluded a frequency-independent input covariance (qnd-fixed, qnd-minimax
global bound 13.4957 %) and every writing/reading of the Eq. (52) angle
(qnd-phase).  This script does NOT repeat those searches.  It uses the two-part
power law (low/high frequency) and the minimum of the fixed-angle spectrum to
decide whether the plotted curve was drawn with a different optomechanical
coupling K (frequency power, arm-cavity pole, power p) or a different
normalisation to the SQL, then evaluates new physically-readable closed-form
candidates.  The tracking fractions are exploratory. Test the full interval separately.

Cross-constraints from the same figures: the Fig. 4 SQL curve is exactly 1/x,
and the conventional/si/vo/sv curves are reproduced with the standard K and the
/x normalisation at 0.02-2.90 %, pinning the figure-wide plotting convention.

Conventions (identical to qnd_fixed / qnd_phase)
------------------------------------------------
x = Omega/gamma, p = I0/ISQL = 1, s = e^{-2R} = 0.1,
K = 2p/[x^2(1+x^2)], A = sqrt(W)/x, W = Sh/h_SQL^2 (power units).

Outputs
-------
--output DIR/metrics.json   : diagnostics + per-candidate pass/max/mean/worst.
DIR/comparison.csv          : long table, 101 points x candidates.

Pure Python 3 standard library.  Run with ``python3 -B``.

### `Kc(x, p=P_FIG4)`

K = 2p/[x^2(1+x^2)], Eq. (19).

### `arccot(K)`

Principal arccot, in (0, pi/2), for K > 0.

### `W_eq52(K, s=S_DEFAULT)`

Eq. (52) fixed-angle noise power, direct writing.

### `A_eq52(x, s=S_DEFAULT, p=P_FIG4)`

Fig. 4 amplitude of the paper's Eq. (52) model at x.

### `amp_builder(Kfn, Wfn=W_eq52, norm='x', s=S_DEFAULT)`

Build a Fig. 4 amplitude A=sqrt(W)/norm(x) for a custom K(x).

### `amp_builder.amp(x)`



### `K_power(x, a, b, p=P_FIG4)`

K = 2p/[x^a (1+x^2)^b]: altered frequency power (a) and pole power (b).

### `K_pole(x, c, p=P_FIG4)`

K = 2p/[x^2 (1+(x/c)^2)]: arm-cavity pole at x = c (gamma*c).

### `angle_track(x, t)`

Partial-tracking input angle lambda=(1-t)pi/4 + t*Phi, phase readout.

t=0 is the fixed Eq.-52 angle, t=1 is the frequency-optimal SI angle.
W = (1+K^2)/(2K) [cosh2R - sinh2R cos2(lambda-Phi)], Phi=arccot K.

### `_candidates()`

(key, basis, model, amplitude(x)).  basis: paper/local/diagnostic.

### `_candidates.add(key, basis, model, amp)`



### `load_fixed(path)`

Load the Fig. 4 'fixed' vertices as (x, paper), sorted by x.

### `sha256_of(path)`



### `interp(curve, x)`

Linear interpolation on a sorted curve (x, y).

### `reading_baseline(comparison_path)`

Per-curve max relative amplitude error of the *other* Fig. 4 curves.

### `logslope(pts, lo, hi)`

Log-log least-squares slope over the points in [lo, hi].

### `spectrum_minimum()`



### `tracking_interval(x, y)`



### `tracking_interval.invert(amplitude)`



### `common_tracking(points)`



### `analyze(points)`

Two-part power law, minimum, and fixed/vs-conventional asymptote.

### `load_all(curve)`

Cache a reference curve by name (for cross-constraints).

### `sql_check()`

Max |x*A - 1| over the archived Fig. 4 SQL curve (should be ~0).

### `evaluate(points, amp)`



### `main(argv=None)`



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

### `train(widths, x, y, dev_x, dev_y, seed, epochs, batch, *, model=None)`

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



## [qudit_snap_pareto.py](scripts/qudit_snap_pareto.py)

Summarize the 100-configuration SNAP MLP search on development MSE.

Uses only the Python standard library; test physics never selects the frontier.

### `frontier(records)`



### `main()`



## [qudit_snap_quantize.py](scripts/qudit_snap_quantize.py)

QKeras 1--8 bit quantization of the SNAP qudit MLP (arXiv:2506.03323v1 Sec. 2.3.1).

Evaluates both post-training quantization (PTQ) of the fine-tuned 48-12-24
Pareto MLP (1,796 parameters, close to the paper's 1,608-parameter KD model)
and pre-training quantization (QAT) with QKeras quantized_bits(k, 0) on
weights and biases, and quantized_relu on hidden activations. QKeras inference outputs are propagated
through the exact 15-dimensional closed system (five 3x3 blocks) and compared
with the paper's reported 1e-2 mean-infidelity boundary for bits 1--3 vs 4--8.

### `snap_operators(duration=0.29, segments=512, chi_mhz=5.0, xi_mhz=200.0)`

Same local open quadratic B-spline knots and 5x3 blocks as qudit_snap.py.

### `evaluate_coefficients(coefficients, angles, operators, batch_size=250)`

Exact midpoint exponentials; transmon leakage is kept, never renormalized.

### `build_qat_model(widths, bits, weights=None, biases=None, *, legacy_signed=False, extra_sign=False)`

QKeras Sequential model with integer_bits=0 on all weights, biases and ReLUs.

### `evaluate_model(model, split_angles, center, scale, operators)`



### `main()`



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

### `pareto_frontier(records)`

Return the (parameters, development MSE) Pareto frontier in parameter order.

### `select_pareto_records(records, count)`

Pick up to `count` evenly spaced configurations along the development Pareto frontier.

### `fine_tune(model, params, center, scale, config, seed, rounds, batches, pool_size, *, on_round=None)`



### `fine_tune.physical_single(p, angle)`



### `fine_tune.fine_step(p, state, angles)`



### `main()`



## [ralph_unconditional_dense_coding.py](scripts/ralph_unconditional_dense_coding.py)

Ralph & Huntington, Unconditional Continuous Variable Dense Coding (arXiv:quant-ph/0208117).

### `c_coherent_homodyne(nbar)`

Eq. (3) with the Shannon 1/2 factor of Eq. (1): C_c = 1/2 log2(1 + 4*nbar).

Note: preprint v1 prints log2(1 + sqrt(1 + 4*nbar)), which is a typographical extra 1+
inconsistent with Eq. (1) and with the text's crossover nbar = 0.478 (exact root 0.478018).

### `c_coherent_heterodyne(nbar)`

Eq. (4).

### `c_squeezed_homodyne(nbar)`

Eq. (5).

### `c_fock(nbar)`

Eq. (6): Holevo capacity of a single bosonic mode.

### `c_dense_opt(nbar, b=0.0)`

Eq. (7) and footnote 1 (impure squeezed states).

### `snr_dense(v_ne, nbar, b=0.0, eta=1.0)`

Signal-to-noise ratio in Eq. (8): eta*(4*nbar - Vne - 1/Vne - b + 2) / (4*(eta*Vne + 1 - eta)).

### `c_dense(v_ne, nbar, b=0.0, eta=1.0)`

Eq. (8); negative SNR in the strongly anti-squeezed regime is clamped to zero capacity.

### `v_opt_dense(nbar, b=0.0, eta=1.0)`

Exact maximizer of Eq. (8) over V_ne: root of A*V^2 - 2*eta*V - (1-eta) = 0, A = eta*(4*nbar+2-b) + (1-eta).

### `v_max_for_capacity(nbar, target, b=0.0, eta=1.0)`

Largest V_ne <= 1 such that C_dc(V_ne) >= target, or None if C_dc never reaches target.

### `run(output, plot=False)`



### `run.eta_threshold(target_fn)`



## [ralph_variance.py](scripts/ralph_variance.py)

Ralph & Huntington (2002), Eqs. (1)–(8), Figs. 2–3. All variances are in vacuum units.

### `capacity(v, n, b=0, eta=1.0)`

Each of two quadratures carries half of the total modulation variance.

### `numeric(n, key, b=0, eta=1.0)`

Maximize on the physical domain before searching the descending branch.

### `bound(n, key, b=0, eta=1.0)`

Positive signal and strictly higher capacity correspond to an open interval.

### `geometry(path)`

Convert Poppler stroke coordinates and filled hexagons to PDF points.

### `geometry.numbers(text)`



### `extract(folder, dest)`



### `figure(source, dest)`



### `channels()`



### `fixed(dest)`



### `thresholds(dest)`



### `limit(key, eta)`



### `asymptotic()`



### `run(output, svg_dir=None)`



## [raussendorf_cluster_qc.py](scripts/raussendorf_cluster_qc.py)

Raussendorf, Browne & Briegel, PRA 68, 022312 (2003): measurement-based QC on cluster states.

### `kron_list(ops)`



### `entangle_CZ(psi, edges)`



### `phase_gate_S(n_qubits, edges)`

Eq. (5)-(6): S = prod_{(a,b) in E} diag(1,1,1,-1) on |+>^{otimes n}.

### `check_stabilizers(psi, n_qubits, edges)`



### `measure_qubit(psi, qubit, n_qubits, axis_vec)`

Project qubit `qubit` onto +1 or -1 eigenstate of axis_vec . sigma; return (outcome, unnormalized state).

### `rot_x(a)`



### `rot_z(a)`



### `run_rotation_5q(psi_in, xi, eta, zeta, outcomes)`

Procedure 2: arbitrary SU(2) rotation U_x[zeta] U_z[eta] U_x[xi] on a 5-qubit chain (0-1-2-3-4).

### `run_hadamard_5q(psi_in, outcomes)`

Procedure 3: Hadamard gate via X1, Y2, Y3, Y4 measurements.

### `run_phase_pi2_5q(psi_in, outcomes)`

Procedure 3: pi/2 phase gate U_z(pi/2) via X1, X2, Y3, X4 measurements (Eq. 31).

### `_chain_output(psi_in, n_qubits, edges, angles, outcomes)`

Output qubit state after measuring qubits 0..n_qubits-2 at equatorial angles.

### `min_measurements_pi2(test_inputs=None)`

Exhaustive search: can U_z(pi/2) be realized up to Pauli byproducts with k
fixed equatorial Clifford-basis measurements on a (k+1)-qubit chain?

A pattern counts only if for EVERY outcome combo there is a Pauli byproduct
(a, b) -- searched over all four candidates -- that works for ALL test inputs.
Returns dict(k -> list of feasible angle patterns) and the per-k pattern counts.

### `cnot15_branch(psi2_in, outcomes)`

Procedure 1: CNOT on the 15-qubit cluster of Fig. 2(a); sparse statevector.

outcomes: dict qubit(0-indexed) -> bit for the 13 measured qubits. Returns the
unnormalized 4-dim output state on qubits (7, 15) (control, target).

### `_cnot15_expect(psi2_in, outcomes)`



### `check_cnot15(n_inputs=4, n_random_outcomes=20, seed=20261225)`

Verify Procedure 1 on the zero outcome, all 13 single-bit outcomes and random
outcome vectors. The byproduct formula Eq. (24) is linear in the outcomes, so the
generating set plus random spot checks covers the full 2^13 branch space.

### `run(output, plot=False)`



## [read_birnbaum_delay.py](scripts/read_birnbaum_delay.py)

Read both stroked and filled segments of g2_of_tau.eps, without running EPS.

### `read_eps(raw)`



## [read_birnbaum_figures.py](scripts/read_birnbaum_figures.py)

Read the solid red yz curves from the 2005 Nature supplement with Poppler.

### `curves(pdf, page)`



### `interpolate(series, x)`



## [read_birnbaum_fort.py](scripts/read_birnbaum_fort.py)

Extract the dashed zz curves from Supplement Fig. 2, keeping the seam.

### `read(svg)`



## [read_bk_ticks.py](scripts/read_bk_ticks.py)

Read the six vertical-axis ticks per panel in the original page-3 bitmap.

### `ticks(buf, x)`



### `read(path)`



## [read_boozer_modes.py](scripts/read_boozer_modes.py)

Extract both green model lines in Fig. 12 from page 15 exported by pdftocairo.

### `extract(svg)`



## [read_boozer_recycling.py](scripts/read_boozer_recycling.py)

Read only the two solid lines on page 15 of quant-ph/0309133v2.

Convert the page with pdftocairo -svg -f 15 -l 15 paper.pdf page.svg.
All tick marks and paths use the same local, upward-pointing y axis.

### `extract(svg)`



## [read_fujii_chain.py](scripts/read_fujii_chain.py)

Recover Fig. 6 means and upper half-bars in the v2 PDF (Poppler 26.06.0).

### `read(svg)`



## [read_fujii_esn.py](scripts/read_fujii_esn.py)

Recover Fig. 14 squares and SDs from 1602.08159v2 (Poppler 26.06.0).

### `read(svg)`



### `extract(pdf, output)`



## [read_fujii_noise.py](scripts/read_fujii_noise.py)

Extract visible QR markers and their standard deviations from Fig. 10.

### `read(svg)`



### `main(pdf, output)`



## [read_fujii_size.py](scripts/read_fujii_size.py)

Read square centres and upper SD bars in Fig. 8, arXiv:1602.08159v2.

### `points(d)`



### `read(svg)`



### `main(pdf, output)`



## [read_fujii_timer.py](scripts/read_fujii_timer.py)

Digitize mean curves, not individual trials, from arXiv:1602.08159v2, p. 15.

Use pdftocairo -svg -f 15 -l 15 paper.pdf page.svg. Coordinates below are
in the EPS plot's local space, before the common y-flipping PDF transform.

### `points(data)`



### `curve(vertices)`



### `extract(svg)`



## [read_mot_fig4b.py](scripts/read_mot_fig4b.py)

Read Fig. 4b (simulation) from the published PDF, page 6. Requires pdftocairo.

### `contour(path)`

Expand the colored stroke outlines (absolute moveto, lineto, cubic).

### `midpoint(points, x)`



### `read_curve(points)`



### `units(y)`



### `extract(pdf, output)`



## [read_optics_curves.py](scripts/read_optics_curves.py)

Recover plotted vertices from the two arXiv v2 PDFs with pdftocairo 26.06.

Path numbers include definitions. Tick anchors are in page points after the
SVG affine transform. Fail closed on a changed PDF or incompatible SVG.

### `full_scale(panel)`



### `calibrate(v, ticks, log=False)`



### `numbers(s)`



### `join(paths, indices)`



### `panels(paper)`



### `extract(paper, pdf)`



### `write_csv(path, columns, rows)`



## [read_robust_lower.py](scripts/read_robust_lower.py)

Read the filled solid 3/4/5 pulse contours on p.14, Fig. 16 (bottom).

### `outline(d)`

Split a closed contour at path vertices and orient each piece left to right.

### `split(pts)`

Subdivide cubic segments whose x control polygon changes direction.

### `interval(parts, mhz)`



### `extract(svg)`



### `main()`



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



## [replay_peters_energy.py](scripts/replay_peters_energy.py)

Rebuild the missing per-episode time averages with the published simulator.

### `selected(info)`



### `episode_job(args)`



### `main()`



## [replay_peters_selection.py](scripts/replay_peters_selection.py)

Re-evaluate every winning Peters Fig. 4 controller with the authors' pinned code.

### `replay(name, root, source, work, training)`



### `class replay.VectorActor(FrozenActor)`



### `replay.VectorActor.predict(self, observation, state=None, episode_start=None, deterministic=True)`



### `main()`



## [replay_peters_survival.py](scripts/replay_peters_survival.py)

Recover paired Fig. 4c cluster errors using the ten selected affine policies.

### `replay(job)`



### `summarize(pairs)`



### `main()`



## [robust_area.py](scripts/robust_area.py)

Fixed-waveform SU(2) area and common drive phase diagnostics; stdlib only.

### `propagate(curves, k, deltas, n)`



### `error(q, k)`



### `angle(e)`



### `lower_bounds(e, strokes)`



### `merge(rs)`



### `intersect(a, b)`



### `allowed(a, b, d, strokes)`

All beta in [0,2pi] with a+b cos(beta)+d sin(beta) in F bands.

### `contains(x, rs)`



### `phase_summary(sets)`



### `evaluate(source=SOURCE, steps=8192, probes=0)`



### `write(output)`



## [robust_compatibility.py](scripts/robust_compatibility.py)

Signed SU(2) compatibility of APS Appendix A figures 5 and 6; stdlib only.

### `intervals(row, physical=False)`



### `contains(value, ranges, eps=0.0)`



### `merge(ranges)`



### `signed(interval)`



### `candidates(rect, radii, weights)`

Extrema of a linear form on a rectangle intersected with a closed annulus.

### `line_witness(rect, radii, weights, target)`

Intersect F=target with each edge and each annulus circle, without convexifying.

### `log_error(f)`



### `solve(squares, log_strokes, k)`



### `load_reference(path)`



### `clean(value)`



### `evaluate(source=SOURCE)`



### `write(output, source=SOURCE)`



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



## [robust_dopri.py](scripts/robust_dopri.py)

Standard-library DP5(4) replay of signed, digitized Appendix A controls.

### `interpolate(curve, t)`



### `load_controls(source=SOURCE)`



### `rhs(curves, k, delta)`



### `rhs.f(t, y)`



### `integrate(f, rtol=1e-10, atol=1e-12, hmax=1 / 64)`

Integrate first SU(2) column on t/T in [-.5,.5]; no projections.

### `observables(q, k)`



### `bands(row)`



### `inside(value, intervals)`



### `run(source, output)`



## [robust_ensemble.py](scripts/robust_ensemble.py)

Aggregate independent two-level neural-pulse seeds and compare with Fig. 4.

Reads archived per-seed outputs produced by robust_gate.py (no retraining).
Uses only the Python standard library and NumPy.

### `sha256(path)`



### `interval_above(x, y, mask, threshold=0.99)`

Return the contiguous [low, high] x interval around zero where y > threshold.

### `load_seed(folder)`



### `aggregate(seed_dirs)`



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



## [robust_joint.py](scripts/robust_joint.py)

Joint Fig.16 feasibility: upper c0/cz strokes plus lower max-transfer strokes.

Paper: "Neural-network-based design and implementation of fast and robust quantum
gates" (Phys. Rev. Applied 26, 034070 (2026), DOI 10.1103/4zzl-qbsf), Fig. 16.
Reuses the equal-segment two-level propagator and maximum-transfer formula of
scripts/robust_lower.py.  All nine saved local composite searches are propagated;
the training-selected seeds (3->17, 4->17, 5->29) stay fixed and frequency-wise
seed mixing is disallowed.  For every seed three metrics are judged together on
every readable frequency:

  * c0  inside the upper-panel stroke centre +/- half linewidth,
  * cz  inside the upper-panel stroke centre +/- half linewidth,
  * P   = max transfer of U Z(beta) U inside the lower-panel filled stroke.

Step 1 derives the pulse-independent allowed interval of P = 4 s (1-s),
s = c0^2+cz^2, from the upper half linewidth and counts how many readable lower
strokes intersect it (internal consistency of the published figure).  Step 2
propagates each candidate and reports the joint pass rate plus, per length,
whether any single candidate can pass the whole curve.

Python 3 standard library only.  Runs from directions/control:
    python3 -B scripts/robust_joint.py --output results/robust-joint-20261215/metrics.json
Writes metrics.json at --output and comparison.csv in the same directory.

### `mul(a, b)`

Complex 2x2 matrix product a @ b.

### `propagate_delta(parameters, delta)`

Exact equal-segment propagation at dimensionless detuning delta.

### `propagate(parameters, mhz)`

Propagation at a physical frequency in MHz (identical to robust_lower.propagate).

### `coefficients(parameters, mhz)`

(c0, cz) from U = c0 I - i(cx sx + cy sy + cz sz).

### `maximum_transfer(u)`

Max 0->1 transfer of U Z(beta) U over beta.

### `transfer_from_components(c0, cz)`



### `inferred_interval(c0, cz, tolerance)`

Pulse-independent P interval from the upper stroke box c0,cz +/- tolerance.

### `training_loss(parameters)`

Mean L = cz^2+(c0-1/sqrt2)^2 over the 65-point uniform grid on [-0.8,1.1].

### `read_upper(path)`



### `read_lower(path)`



### `read_figure16(path)`

Archived per-point computed c0/cz for the three selected seeds (verification).

### `load_searches(composite)`



### `_tiny_summary(seed, counts, abs_err, upper_readable)`



### `calculate(output, composite=DEFAULT_COMPOSITE, upper=DEFAULT_UPPER, lower=DEFAULT_LOWER, figure16=DEFAULT_FIG16)`



### `_write_output(output, points, metrics)`



### `main()`



## [robust_lower.py](scripts/robust_lower.py)

Fig.16 lower solid composite curves; Python 3.11 standard library.

### `mul(a, b)`



### `propagate(parameters, mhz)`



### `maximum_transfer(u)`



### `read_reference(path)`



### `inferred(c0, cz, tolerance)`



### `calculate(output, reference=DEFAULT_REFERENCE)`



### `main()`



## [robust_qutrit.py](scripts/robust_qutrit.py)

Three-level transmon refinement and 20 ns DRAG comparison (DOI 10.1103/4zzl-qbsf).

Local approximation to Sec. III B and Appendix E.2 of Phys. Rev. Applied 26, 034070:
the qutrit Hamiltonian uses Delta = 2*pi*alpha_s*T_p (alpha_s = -222.34 MHz)
and dipole ratio lambda = 1.37 over dimensionless t in [-pi, pi]. Starting
from the two-level 10,000-update neural pulse, we continue training on the
qutrit with a local diagonal-entry loss plus an explicit |2>-population
penalty, and compare the max_beta p1 > 0.99 detuning window with the paper's
robust [-16.5, 22] MHz and DRAG [-13.5, 5] MHz intervals.

### `qutrit_propagate(iq, delta, steps=128, lam=1.37, delta_anharmonicity=-2 * math.pi * 222.34 * 0.06)`

Exact midpoint 3x3 exponentials in the drive frame.

iq: complex tensor (batch, steps) with Omega(t) = I(t) + i Q(t); the drive
phase e^{i delta t} is absorbed into H_11 = -delta and H_22 = Delta - 2*delta.

### `neural_iq(model, steps)`



### `drag_iq(kind, steps, scale, tp_us)`

Standard 20 ns pi/2 DRAG baseline: I = 1/4 * envelope, Q = -scale * dI / Delta.

### `rectangular_iq(steps)`



### `max_transfer(unitary, betas)`

Ramsey sequence U exp(i beta sigma_z/2) U; returns max over beta for each shot.

### `window_mhz(detuning_mhz, transfer, threshold=0.99)`



### `main()`



### `main.evaluate(label, iq_fn, tp_us=0.06)`



## [robust_ramsey.py](scripts/robust_ramsey.py)

Fig16 fixed 0.995 Ramsey comparison, standard library only.

### `read_npy(data, shape)`



### `transfer(t)`



### `inferred(c0, cz, tol=TOL)`



### `zero_region(x, y)`



### `zero_region.cross(a, b)`



### `calculate(output)`



### `main()`



## [robust_response.py](scripts/robust_response.py)

Dense two-level re-evaluation of the local composite-pulse search.

Paper: "Neural-network-based design and implementation of fast and robust quantum
gates" (Phys. Rev. Applied 26, 034070 (2026), DOI 10.1103/4zzl-qbsf).
Appendix E3 describes a 3--5 segment composite-pulse search using the same
training loss as the neural pulse; the final pulses, amplitude/phase bounds and
search budget are *not* published, so the existing local search
(scripts/robust_composite.py and results/robust-composite-20261102/) is a local
bounded configuration, not a reproduction of Fig. 16.

This script performs a LOCAL, cross-scheme diagnostic using the Python
standard library for propagation and NumPy to read archived neural coefficients:
  * reads the nine saved searches (search-n<L>-seed<S>.json, real amplitudes
    followed by phases) and re-builds the exact equal-segment two-level
    propagator U = c0*I - i(cx*sx + cy*sy + cz*sz) from those saved parameters;
  * re-checks the training loss  L = cz^2 + (c0-1/sqrt(2))^2  on the original
    65-point uniform grid on [-0.8, 1.1] and the per-length selection rule;
  * evaluates c0, cz, the best-xy process fidelity and the dual-pulse maximum
    0->1 transfer  Pmax = 4*(cx^2+cy^2)*(c0^2+cz^2)  on a dense detuning grid
    delta in [-3, 3] for the best 3/4/5-segment pulses and the rectangular
    analytic reference;
  * splits the Pmax>threshold connected regions from isolated discrete points
    and tabulates them against the paper's Fig. 4 body-text intervals
    (neural pulse [-16.5, 22] MHz, 20 ns DRAG [-13.5, 5] MHz),
    explicitly reporting which local scheme would cover those intervals.

paper_reproduced is deliberately false: the composite searches use local bounds,
solver and budget, and neither the three-level refinement nor the DRAG
calibration is part of this file.

Run from directions/control:
    python3 scripts/robust_response.py --output results/robust-response-20261215/metrics.json
Outputs metrics.json at --output and comparison.csv in the same directory.

### `quaternion_product(b, a)`

Quaternion of U_b @ U_a, coefficient order (c0, cx, cy, cz).

### `segment_quaternion(amplitude, phase, delta, dt)`

Exactly propagated quaternion of one constant rectangular segment.

Rotating-frame Hamiltonian H_rot = (A cos(p) sx + A sin(p) sy - delta sz)/2,
duration dt.  Returns (c0, cx, cy, cz).

### `coefficients(parameters, delta, n=None)`

Exact equal-segment propagation for one detuning value delta.

parameters: 2*n floats (n amplitudes followed by n phases).  The two
laboratory-frame Rz(delta*pi/2) rotations are included as in the paper.
Returns (c0, cx, cy, cz) = quaternion of U = c0 I - i(cx sx + cy sy + cz sz).

### `linspace(start, stop, num)`

Deterministic equivalent of numpy.linspace (pure Python).

### `training_grid(train_points=65, train_min=-0.8, train_max=1.1)`



### `point_loss(c)`



### `objective(parameters, delta_list)`

Mean training loss over a detuning list (the composite search objective).

### `quantities(c0, cx, cy, cz)`



### `evaluate_scheme(parameters, delta_list)`

Return per-point (c0, cx, cy, cz) and the derived quantities.

### `threshold_regions(values, delta_list, threshold, delta_per_mhz)`

Split indices with value>threshold into connected runs (len>=2) and
isolated discrete points (len==1).

### `mhz_to_delta(mhz_list, delta_per_mhz)`



### `widest_region(continuous)`



### `covers_interval(continuous, mhz_start, mhz_end)`

True if any connected region contains the whole [start, end] interval.

### `rectangular_analytic_test(delta_list)`

Exact single-segment rectangle (amplitude 0.25, phase 0).

### `save_json_atomic(path, data)`



### `parse_search_files(composite_dir, lengths, seeds)`

Read search-n<L>-seed<S>.json for the requested lengths/seeds.

### `write_comparison_csv(path, verification_rows, curve_points, summary_rows, paper_rows, analytic_rows)`

Human-readable summary + dense curve table in one CSV.

### `build_parser()`



### `parse_interval(text)`



### `main(argv=None)`



## [robust_response_reference.py](scripts/robust_response_reference.py)

Read the eight solid pulse traces in PRApplied 26, 034070, Fig. 16 (top).

### `segments(path)`



### `ordinate(pts, x)`

Invert a monotone segment in x. Bezier control points are not data.

### `ordinate.cubic(t, axis)`



### `extract(svg)`



### `compare(reference, schemes, selected, propagate, output)`



### `main()`



## [robust_waveforms.py](scripts/robust_waveforms.py)

Replay digitized gateset controls without fitting them to measured outputs.

### `controls(source, n)`



### `controls.read(k, v)`



### `propagate(pulses, delta=DELTA)`

Left multiply the first SU(2) column by each exact midpoint propagator.

### `observables(q)`



### `run(source, dest)`



## [robust_waveforms_inputs.py](scripts/robust_waveforms_inputs.py)

Extract numeric traces from the APS version, p.8. Poppler 26.06.0 and NumPy.

### `points(path)`



### `points.pair()`



### `cross(v, x)`



### `extract(pdf, source, dest)`



## [robust_waveforms_plot.py](scripts/robust_waveforms_plot.py)

Compare the simulated gates with the independent digitized traces.

### `plot(folder)`



## [robust_windows.py](scripts/robust_windows.py)

按连续达标点重算失谐带宽。读取既有三能级曲线，不加载网络或重新训练。

### `bands(x, y, threshold=0.99)`

返回所有连续的达标段和其中包含零失谐的段，端点取实际采样点。

### `qubit_comparisons(results)`

两份两能级对照各用自己的网络，复合脉冲沿用训练集选出的种子。

### `review(folder)`

只复核 2026-12-16 的 128 段存档，对加密网格只用已报最大差给出上界。

### `plot(folder, report, dest)`

上图画原始转移率，下图只显示严格超过 99% 的采样段。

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

## [rydberg_cutoff.py](scripts/rydberg_cutoff.py)

Offline full Lindblad replay; local extensions, not original IU training.

### `number(x)`



### `unique_object(pairs)`



### `load_json(path)`



### `load_json.reject(x)`



### `score(row)`



### `validate_reference(reference)`



### `validate_pulses(pulses, params)`



### `summarize(name, result, history, archived, dt)`



### `simulate(job)`



### `digest(path)`



### `write_outputs(output, payload)`



### `main(argv=None)`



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

## [sample_boozer_modes.py](scripts/sample_boozer_modes.py)

Continuous-time quantum jumps, with a fixed time window in units of 1/gamma.

### `jump(model, k, psi, rng)`



### `jump.evolved(t)`



### `jump.residual(t)`



### `trajectory(model, seed)`



## [sample_peters_v1.py](scripts/sample_peters_v1.py)

Run the published pre-correction cavity simulator, arXiv:2606.30765v1.

### `tasks()`



### `name(key)`



### `cached_loader(model)`



### `cached_loader.load(*args, **kwargs)`



### `setup(root, output)`



### `one(key)`



### `manifest(root)`



### `main()`



## [schuld_encoding.py](scripts/schuld_encoding.py)

Schuld, Sweke & Meyer (2008.08605v2). Exact, batched PennyLane circuits.

### `save(path, header, rows)`



### `target(x, degree, frequency=1, sign=-1)`



### `model(kind, r, layers=3, scale=1)`



### `model.block(w)`



### `model.circuit(w, x)`



### `spectrum(circuit, w, size)`



### `class Adam2020(qml.AdamOptimizer)`

PennyLane v0.11 initialized the moments with g and g² on the first update.

### `Adam2020._update_accumulation(self, index, grad)`



### `train(job)`



### `fit(out, workers)`



### `sample(out)`



## [schuld_encoding_compare.py](scripts/schuld_encoding_compare.py)

Match v2 vector panels to the fixed runs. Only derived summaries are exported.

### `drawing(folder, name)`



### `line(d, index)`



### `markers(d, start, count)`



### `reference(folder)`



### `coefficients(folder)`



### `distributions(c, tol)`



### `distributions.between(a, b)`



### `distributions.energy(a, b)`



### `construction(m)`

Two input registers, m Pauli-Z/2 generators per feature in the eigenbasis.

### `load(out, name)`



### `compare(folder, out)`



### `extension(out)`



## [schuld_encoding_plot.py](scripts/schuld_encoding_plot.py)

Draw every preselected trajectory and the separate terminal-error distributions.

### `plot(out, curves, seeds, panels)`



## [schuld_encoding_seeds.py](scripts/schuld_encoding_seeds.py)

Post hoc Fig. 4 check. Seeds 47–146 are disjoint from the primary comparison.

### `summary(job)`



### `sweep(out, workers)`



## [schuld_iris.py](scripts/schuld_iris.py)

Schuld 等表 II 的配对干涉仿真与随机划分下的误判下界。

### `iris()`

读 UCI 原始第 51 至 150 行，前后两组分别为 versicolor 与 virginica。

### `tensor(x)`

保留全部有序交叉项，第二个寄存器的索引变化最快。

### `encode(x, fit, mode)`

只在指定样本上拟合逐列标准化参数，再将每个输入归一化。

### `probabilities(v, train, test)`

直接对 Hadamard 后辅助位为零的振幅求模方，逐类求和。

### `forced(weights, labels, n_test)`

固定测试构成，求样本入选测试时所有可行训练集中的最佳正确类优势。

### `split_bounds(v, mode)`

按实际构成概率汇总，排除任何含必错样本的零误判划分。

### `splits(balanced)`

每次划分供所有输入表示和拟合范围共用。

### `summarize(bad, base, acceptance, mode)`

按划分计算总体方差。区分平均误差的印刷容差和正文零错误。

### `run(output)`

输出逐次配对结果、各类构成的必错清单及汇总。

## [schuld_iris_plot.py](scripts/schuld_iris_plot.py)

Plot paired Iris error counts and the effect of sampling and scaling.

### `plot(folder)`



## [schuld_population.py](scripts/schuld_population.py)

Bound mean error over every 80/20 split of the two Table 2 feature-map tasks.

### `counts(weights, held)`

Count subsets by size and rounded total vote, once per class.

### `errors(own, other, held=HELD)`

Count definite and possible mistakes conditional on each test class count.

### `population(v)`

Average over test queries and all compatible splits, including imbalanced ones.

### `contributions(rows)`

Rank Iris queries after scoring, without dropping any rows or changing the training set.

### `contributions.share(group)`



### `plot(result, path)`

Show the all-split error bounds and the largest individual changes in risk.

### `run(output, draw=False)`

Keep the paper-budget simulation separate from the all-split expectation.

## [simon_peres_horodecki_cv.py](scripts/simon_peres_horodecki_cv.py)

Simon, PRL 84, 2726 (2000): Peres-Horodecki separability criterion for continuous variables.

### `simon_invariant_lhs(V)`

Eq. (34) LHS: det A det B + (1/4 - |det C|)^2 - tr(A J C J B J C^T J) - (det A + det B)/4.

### `simon_entangled(V)`



### `pt_min_eig(V)`

Smallest symplectic eigenvalue of the partially transposed CM in [x,p]=i units (vacuum=1/2).

### `random_physical_cm(rng)`

Physical CM from a symplectic flow acting on independent thermal modes.

### `random_separable_cm(rng)`

Product thermal CM plus shared classical displacement noise (separable by construction).

### `run(output, plot=False)`



## [simulate_fujii_esn.py](scripts/simulate_fujii_esn.py)

Paired ESNs for Fujii & Nakajima Fig. 14. One restartable job per size and draw.

### `inputs(index)`



### `network(size, index)`



### `evolve(w, win, bits, radii=RADII, discard=1000)`



### `scores(x, labels, split=SPLIT)`



### `draw(job)`



### `simulate(out, workers)`



## [snap_matched.py](scripts/snap_matched.py)

Pair archived KD predictions with a matched physically fine-tuned SNAP MLP.

### `check_angles(x, y)`



### `refit(dest)`



### `refit.split(i)`



### `compare(data, output)`



## [snap_precision.py](scripts/snap_precision.py)

Score the Table 3 SNAP runs and compare the full precision sweep to Figs. 15–17.

### `paper_mean(bits)`

按嵌入图的对数坐标和橙线位置估算原文均值。

### `compare(data, output)`

按角度重算蒸馏与微调差，逐档核对选轮与均值，分列首轮、符号位诊断和追加种子。

### `plot(data, path)`

Plot average errors and the three traces on the inferred 100-angle grid.

## [snap_seed_train.py](scripts/snap_seed_train.py)

Complete one fixed-seed row of the Sanders v1 QKeras comparison.

### `train(folder, seed, output)`

Use the existing training routine, skipping the nine archived cells.

## [snap_seeds.py](scripts/snap_seeds.py)

Compare all eight QKeras widths at the same five Sanders SNAP training seeds.

### `cell(data, seed, bits)`

在旧批和补训练间按实际种子定位唯一一份结果。

### `read(stem, bits, initial)`

核对验证选轮与量化前向结果，从单角记录重算均值和最大值。

### `summarize(values)`

先按种子配对再计数。平均曲线和每个种子的判定分开。

### `score(data, output)`

按角度、训练种子、位宽逐层汇总，图示近似值只与同网格比较。

### `plot(rows, path)`

左图保留全部位宽，右图放大相邻位宽的同种子差值。

## [snap_student.py](scripts/snap_student.py)

Reconstruct the Table 2 teacher and the Table 3 SNAP student on the archived labels.

### `count(widths, output=32)`

计算单输入全连接网络的参数总数，逐层计入偏置。

### `train_controls(out)`

训练五专家教师、表 3 学生与同宽基线，保存测试角和新随机角的逐项误差。

### `train_controls.fit(name, widths, x, y, ti, vi, model=None)`

按验证 MSE 选轮，检查教师或学生的实际参数总数。

### `train_controls.score(name, model, p, c, s)`

将网络输出还原到脉冲系数，传播后按保留泄漏的迹不保真度计分。

### `train_controls.checkpoint(step, params)`

保留第 25、30 轮结果，仅用预定的第 25 轮生成蒸馏数据。

### `compare_sizes(out)`

Reuse both equal-parameter baselines on the same 1000 test angles.

## [snap_student_qat.py](scripts/snap_student_qat.py)

Run the eight QKeras precisions on a single Table 3 student, with fixed KD targets.

### `run(folder, bits, extra_sign=False, repeat=0)`

固定蒸馏权重与标签，比较直接量化与完成 50 轮训练后的验证集最优模型。

### `run.score(stage)`

从同一次前向计算中切出测试、新随机角和图示网格三组分数。

## [snap_table.py](scripts/snap_table.py)

Local equal-parameter SNAP Table 1 comparison; never an original-model reproduction.

### `parameter_count(a, b)`



### `candidates(total)`



### `widths(total)`



### `finite(value)`



### `summarize(rows)`



### `dump(path, obj)`



### `write_csv(path, fields, rows)`



### `compare(predictions, output, archive)`



### `traced_train(train, *args)`

Observe the existing trainer at its epoch comparison without replacing it.

### `traced_train.trace(frame, event, arg)`



### `refit(data, dest)`



### `refit.split(i)`



### `main()`



## [sorensen_molmer_gate.py](scripts/sorensen_molmer_gate.py)

Sorensen & Molmer, PRA 62, 022311 (2000): entanglement and gates with ions in thermal motion.

### `phase_space_path(t, nu=1.0, delta=0.9, eta=0.1, Omega=0.1)`

Eq. (fga): F(t), G(t), A(t) in the Lamb-Dicke RWA interaction picture.

### `two_ion_density(t, nu=1.0, delta=0.9, eta=0.1, Omega=0.1, nbar=2.0)`

Eq. (density): rho_gg,gg, rho_ee,ee and rho_gg,ee averaged over a thermal motional state.

### `epr_fidelity(gg, ee, ge)`

F = <Psi_max|rho|Psi_max> with |Psi_max> = (|gg> - i|ee>)/sqrt(2).

### `gate_time_us(nu_over_2pi_khz, omega_ratio, eta=0.1, K=1)`

Eq. (tid): tau = pi/(eta*Omega) * sqrt(K), converted to microseconds.

### `effective_rabi_ratio(ns, eta)`

Eq. (omegan): tilde_Omega_n / tilde_Omega in the Lamb-Dicke expansion.

### `lamb_dicke_fidelity(omega_t, nbar=5.0, eta=0.2, n_max=250)`

Eq. (fidelld) with horizontal axis in units of |tilde_Omega| t.

### `carrier_fidelity(t, N=2, nu=1.0, delta=0.95, eta=0.1, Omega=0.177, nbar=2.0)`

Eq. (fidelc): 1 - N Omega^2 / (2 delta^2) * (1 - cos(2 delta tau)).

### `heating_fidelity_2ion(gamma_tau, K=1, n_th=0.0)`

Eq. (fidheat2): 3/8 + 1/2 exp(-x) + 1/8 exp(-4x), x = Gamma(1+2 n_th) tau / (4K).

### `heating_fidelity_many(N, gamma_tau, K=1, n_th=0.0)`

Eq. (fidheat): exact binomial double sum for N ions.

### `parse_gnuplot(txt)`



### `load_reference(source=None)`



### `run(output, source=None, plot=False)`



## [tacchino_figures.py](scripts/tacchino_figures.py)

Read the ideal panel and binary patterns directly from arXiv:1811.02266v1 artwork.

### `bars(page)`

Fig. 3d. Pair projected top and bottom by common x and opposite winding.

### `patterns(page)`

Fig. 4. Sort filled cells geometrically, independently of printed probabilities.

### `extract(directory)`



## [tacchino_perceptron.py](scripts/tacchino_perceptron.py)

Tacchino et al., arXiv:1811.02266v1. SF and HSGS circuits, Figs. 2–4.

### `bits(label, n)`



### `classical(x, w)`



### `hyperedges(word)`

Greedily fix phases by increasing Hamming weight, modulo global sign.

### `phase(qc, mask)`



### `encode(qc, word, method)`



### `circuit(x, w, method='HSGS')`



### `ideal(qc)`



### `sample(qc, backend, seed)`



### `interval(p, comparisons)`



### `save(path, rows)`



### `compare(x, w)`



### `figure3(ref, out, backend)`



### `figure4(ref, out, backend)`



### `all_patterns(weight, out)`

Batched HSGS phase gates and Walsh-Hadamard layer for all 2^16 images.

### `run(ref, out)`



## [tacchino_plot.py](scripts/tacchino_plot.py)

Display the two-sided distance rule and the eight fixed inputs from Fig. 4.

### `plot(directory)`



### `plot.rows(name)`



## [takeno_dynamics.py](scripts/takeno_dynamics.py)

Takeno quant-ph/0702139v1. SI rates, degrees, shot-noise variances.

### `db(v)`



### `fit(x)`



### `bisect(fn, lo, hi)`

Increasing through zero.

### `passive(loss)`



### `passive.power(f)`



### `response(rate, omega, steps)`



### `response.advance(y)`



### `gaussian_leakage(t)`

E[sin²(phi)] for zero-mean normal phi with standard deviation t radians.

### `spectrum(x, angle, loss, omega=OMEGA, noise=N, steps=0, gaussian=False)`



### `fixed(angle, loss, omega)`



### `minimum(fn)`



### `path(angle, omega)`



### `offline()`



### `run(output)`



### `compare(vertices, writer)`



### `compare.add(model, series, paper, value, tol, angle='', loss='', x='', line='', error=None)`



## [takeno_frequency.py](scripts/takeno_frequency.py)

Offline Figure 3 frequency diagnostic; Python 3.9 standard library only.

### `load_points()`



### `spectrum(r, k, noise)`



### `roots(a, b, c)`

All real roots, including linear and repeated-root cases.

### `point_intervals(r, noise)`

Invert both band edges in z=(2kf/gamma)^2; retain every component.

### `intersect(left, right)`



### `comparisons(points, k, noise, condition)`



### `summarize(rows)`



### `solve(points, noise)`



### `run()`



### `main()`



## [takeno_gain.py](scripts/takeno_gain.py)

Joint x,L inversion of Takeno Figure 3, standard library only.

### `enclosure(x0, x1, l0, l1, k)`

Outward padded natural interval enclosure of the linear mixed spectra.

All denominators positive (k>0). Amplitudes, denominators and phase
coefficients are bounded separately; dependency only enlarges the box.

### `bands(paper)`



### `possible(box, k, limits)`



### `endpoint(paper, k, upper, maximize=False, xtol=XTOL, budget=BUDGET)`

Global branch/bound; return outer/inner x bounds and feasible witness.

A heap retains every unexcluded box that can improve the feasible bound.
No grid or local optimizer is used to establish an outer bound.

### `endpoint.push(box)`



### `project(paper, k, upper)`



### `project.gain(x)`



### `threshold(projection, power)`



### `run()`



### `main()`



## [takeno_ideal.py](scripts/takeno_ideal.py)

Bound the ideal OPO minimum for every phase law with given RMS error.

### `bound(degrees, target_db)`



### `main()`



## [takeno_joint.py](scripts/takeno_joint.py)

Takeno Fig.3 joint frequency-interval squares and power-offset diagnostic; stdlib only.

### `common_k()`



### `enc_k(x0, x1, t0, t1, k0, k1)`



### `split(b, sp)`



### `sum_empty(paper, kr, x0, x1, budget=BUDGET)`



### `q_witness(x, t, k, paper)`



### `nominal_witness(paper, power, kr)`



### `corner_power_offset(paper, power, kr)`



### `corner_power_offset.vals(x)`



### `corner_power_offset.bis(fun, target, high)`



### `run()`



### `main()`



## [takeno_opo.py](scripts/takeno_opo.py)

Takeno et al. quant-ph/0702139v1: phase mixing and optimum OPO pump.

### `extract(folder)`



### `extract.add(name, line, x, y)`



### `efficiency(loss)`



### `fitted_loss(x)`



### `frequency(loss, angular)`



### `db(value)`



### `spectrum(x, theta, loss, angular=False, noise=CIRCUIT)`

Squeezed, antisqueezed in dB, theta in degrees.

### `optimal_x(theta, loss, angular=False)`

At fixed loss, the minimum is at D_anti/D_squeezed = tan(|theta|) or x=1.

### `ridge(theta, angular)`



### `pump_optimum(theta, angular)`



### `pump_optimum.objective(x)`



### `offline()`



### `compare(vertices)`



### `details()`



### `diagnostics(rows)`



### `intersection(*ranges)`



### `figure3_angles(points)`

Invert both noise bands in sin²(theta) at the original pump coordinates.

### `lossless_diagnostic(limit, rows)`

Post-hoc alternatives only. Keep the printed-angle calculation unchanged.

### `plot(rows, path)`



### `main()`



## [takeno_phase.py](scripts/takeno_phase.py)

Takeno Fig.3 nine squares with free common phase mixing; stdlib only.

### `bands(paper)`



### `unmixed(x, t, k)`

Unmixed linear variances (s,a), denominators strictly positive.

### `mixed_db(x, t, k, q)`



### `enc(x0, x1, t0, t1, k)`

Outward natural interval enclosure of s and a on a positive box.

### `children(box, xspan)`



### `sum_empty(paper, k, x0, x1)`

Branch-and-bound proof using only the Q-invariant sum s+a.

### `feasible(paper, k, x0, x1, xspan)`

Certified outer exclusion or exact witness over x,t with free Q.

### `run()`



### `main()`



## [takeno_squares.py](scripts/takeno_squares.py)

Offline Takeno Figure 3 squares; Python standard library only.

### `add(a, b)`



### `mul(a, b)`



### `scale(a, s)`



### `value(a, x)`



### `roots(a, lo, hi)`

All roots on a compact domain, isolated by derivative critical points.

### `spectrum(x, loss, k)`



### `intersect(a, b)`



### `merge(parts)`



### `allowed(x, loss, k, paper, variable='loss', upper=1.0)`

Invert both branches through rational polynomial band boundaries.

### `gain_diagnostic(x, loss, k, paper, power)`



### `run()`



### `main()`



## [takeno_threshold.py](scripts/takeno_threshold.py)

Takeno Fig.3: gain constraints and three fixed threshold estimators.

### `estimate(xs)`



### `estimate.score(z)`



### `certify(xs, threshold, budget=100000)`

Prove one global minimum in z=1/sqrt(t), 0<z<1/sqrt(150).

Outside individual zero crossings every score term has the same sign.
Inside: interval score excludes zeros, or positive interval curvature
makes the score strictly increasing. The retained intervals must form
one connected region containing the reported stationary point.

### `select(bounds)`



### `select.candidate(v)`



### `loss_fit(points, xs, use_gain)`

OLS normal equations with box constraints on nine intracavity losses.

### `loss_fit.extreme(reverse)`



### `loss_diagnostic(points)`



### `run()`



### `main()`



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



## [thermal_ion_gate.py](scripts/thermal_ion_gate.py)

Sørensen and Mølmer, quant-ph/0002024. Times in units of 1/nu.

### `extract(source)`



### `propagate(times, cutoff, linear=False, tol=2e-11, resolved=False)`

Solve one period in the oscillator interaction picture, then compose.
The triplet basis is gg, symmetric single excitation, ee.

### `propagate.rhs(t, flat)`



### `spectator(count)`

Dimensionless axial Coulomb chain, in units of the trap frequency.

### `spectator.distances(x)`



### `spectator.force(x)`



### `spectator.hessian(x)`



### `thermal_checks()`



### `rms(z)`



### `run(output, source=None, plot=False)`



### `run.compare(name, path, x, f, origin, scale, offset=0, clipped=None)`



### `draw(curves, dest)`



## [train_peters_blocks.py](scripts/train_peters_blocks.py)

One full Peters hot-affine SAC group with a row-blocked Q input layer.

### `row_blocks(layer, x)`



### `train(args)`



### `train.forward(layer, x)`



### `train.training_only()`



## [vedral_plenio_relative_entropy.py](scripts/vedral_plenio_relative_entropy.py)

Vedral & Plenio, Phys. Rev. A 57, 1619 (1998): entanglement measures and purification procedures.

### `xlogx(x)`



### `rel_entropy(rho, sigma)`

Quantum relative entropy S(rho || sigma) = Tr rho (ln rho - ln sigma) in nats.

### `example_1(lam)`

Eqs. (54)-(56).

### `example_2(lam)`

Eqs. (59)-(62).

### `example_3(A, B)`

Eqs. (63)-(66).

### `example_4(A, B)`

Eqs. (67)-(72).

### `example_4_er(sig, rho)`

Evaluate the commuting 00–11 blocks in their common ± basis.

### `werner_er(f)`

Eq. (73): relative entropy of entanglement of a Werner state (nats).

### `wootters_eof(f)`

Wootters entanglement of formation for a Werner state with singlet fidelity F (in bits).

### `numerical_er_minimize(sig, rho_init, maxiter=400)`

Search real PPT X states from generic starts, independent of rho_init.

### `numerical_er_minimize.unpack(p)`



### `numerical_er_minimize.slacks(p)`



### `numerical_er_minimize.objective(p)`



### `run(output, plot=False)`



## [vedral_ppt.py](scripts/vedral_ppt.py)

Vedral and Plenio v2. Full two-qubit separable search and checks against the printed formulas.

### `pt(rho)`



### `cone(sigma, fidelity=False, explicit_psd=False)`

Full complex PPT set. The QRE cone enforces positivity of its second argument.

### `states(angles)`

Eqs. (47)–(49). Each row has 15 weight angles and four vectors of 16 angles.

### `gradient_search(sigma, start)`



### `gradient_search.objective(x)`



### `examples()`



### `printed(name, sigma, reference)`

Literal v2 Eq. (56) and Eqs. (61)–(62), (65)–(66), including the repeated term in (61).

### `compare(rng, name, sigma, rho, reference)`



### `pure(alpha)`



### `werner(f)`



### `extract(svg, csv_path)`

Read the page-44 plot box and both polylines from Poppler's SVG.

### `extract.points(p)`



### `fig2(source, target)`



### `run(output, svg=None)`



## [verstraete_four_qubit_slocc.py](scripts/verstraete_four_qubit_slocc.py)

Verstraete, Dehaene, De Moor & Verschelde, PRA 65, 052112 (2002): four qubits can be entangled in nine different ways.

### `basis_vec(s)`



### `canonical_families(a=0.8, b=0.6, c=0.4, d=0.3)`

Theorem 2: the 9 SLOCC families (up to normalization).

### `slocc_spectrum(psi)`

Eigenvalues of P = [[0, R], [R^T, 0]] with R = T * psi_reshaped * T^dagger (Eqs. 1-2, 5).

### `m_alpha(eigs, alpha)`

Eq. (11)-(12): M_alpha = |sum_i a_i^alpha|^(2/alpha).

### `wootters_concurrence(rho2)`

Wootters concurrence for a 2-qubit density matrix.

### `reduced_2qubit(psi, keep=(0, 1))`



### `three_tangle_pure(psi3)`

CKW 3-tangle: four times the modulus of Cayley's hyperdeterminant.

### `run(output, plot=False)`



## [verstraete_jordan.py](scripts/verstraete_jordan.py)

Four-qubit SLOCC examples from Verstraete et al., quant-ph/0109033v2.

### `signed(*pairs)`



### `jordan()`



### `jordan.exact(z)`



### `jordan.display(spec)`



### `ket(*terms)`



### `representatives()`



### `discriminant(v)`

Cayley hyperdeterminant as the discriminant of det(M0+z M1).

### `slices(v, traced)`



### `reduced_examples()`



### `maps()`



### `maps.g(*args)`



### `precise_average(params, method)`

Evaluate the four subnormalised columns on the supplied G inputs at 60 digits.

### `generic()`



### `filters()`



### `filters.moments(vec)`



### `write(path, rows)`



### `run(output)`



## [vidal_werner_negativity.py](scripts/vidal_werner_negativity.py)

Vidal & Werner, PRA 65, 032314 (2002): computable measure of entanglement (negativity).

### `partial_transpose(rho, dA, dB)`

Partial transpose on subsystem A: <i_A,j_B|rho^{T_A}|k_A,l_B> = <k_A,j_B|rho|i_A,l_B>.

### `negativity(rho, dA, dB)`



### `log_negativity(rho, dA, dB)`



### `binary_entropy(x)`



### `isotropic_state(d, f, g)`

Eq. (51): rho = a d |Phi+><Phi+| + b F + c I parameterized by f = d <Phi+|rho|Phi+>, g = tr(rho F).

### `isotropic_negativity_formula(d, f, g)`

Eq. (52).

### `run(output, plot=False)`



## [volya_occupancies.py](scripts/volya_occupancies.py)

Volya & Zelevinsky, quant-ph/0303078v1: Eqs. (5), (15)-(24), Figs. 5-7.

### `source(directory)`



### `source.plots(name)`



### `source.markers(s)`



### `interaction(seed)`



### `matrix(h, gamma)`



### `spectrum(h, gamma)`



### `fraction(n, literal=True)`



### `spin()`



### `match(e, other)`



### `derivative_check(h, g, e, n)`



### `track(h)`

Follow all states by maximum overlap, frozen labels from zero decay.

### `sample(v, d, grid)`



### `write(path, rows)`



### `save(path, data)`



### `run(output, directory=None)`



### `plot(path, data, rows, occ, samples, scale)`



## [volya_zelevinsky_superradiance.py](scripts/volya_zelevinsky_superradiance.py)

Volya & Zelevinsky, J. Opt. B 5, S385 (2003): transition to superradiance in an open many-body system.

### `two_spin_energies(alpha, gamma)`

Eq. (16): complex energies E_pm - i Gamma_pm / 2.

### `manybody_hamiltonian(Omega, N_part, d_eps, gamma, V_mat)`

70x70 effective Hamiltonian for N=4 fermions in Omega=8 orbitals (Eqs. 5, 17).

### `build_random_two_body(Omega, V_mat)`

Return helper applying Slater-Condon rules with random antisymmetrized V_{ab;cd} of unit RMS.

### `run(output, plot=False)`



### `run.build_H(gam)`



## [w_asymmetric.py](scripts/w_asymmetric.py)

Fig.12 1+3 bounds and explicit 16-amplitude feasible states (stdlib).

### `cap(t, a)`

Concave nondecreasing envelope, including either singleton mass root.

### `lower(R, matrix)`



### `candidate(R, cut, target, matrix)`

Singleton small root; triple parallel to the actual target row.

### `run(outdir)`



## [w_certificate.py](scripts/w_certificate.py)

Exact Bernstein certificate for Lougovski Fig. 12, separable R=0.5.

### `clean(p)`



### `add(a, b)`



### `scale(a, c)`



### `mul(a, b)`



### `power(a, n)`



### `var(n, i)`



### `pplus(*ps)`



### `dot(a, b)`



### `e2(v)`



### `e3(v)`



### `homogeneous()`



### `restrict(poly, fixed)`



### `bernstein(poly, n, lo, hi)`



### `analytic(polyid, fixed, lo, hi)`



### `certify(poly, label, n, maxdepth=24)`



### `check_constants()`

Rational bounds for the sector budget and localized states.

### `run(output)`



## [w_cohorts.py](scripts/w_cohorts.py)

Fig. 12 feasible two-product mixtures without a separate vacuum term.

### `shape(amplitudes, scale)`



### `evaluate(x, arms, m, r, localized)`



### `evaluate.cost(scale)`



### `seed_shape(amplitudes)`



### `seeds(witness, r)`



### `verify(best, arms, m, R, localized)`



### `search(m, R, witness)`



### `run(output)`



## [w_common_angle.py](scripts/w_common_angle.py)

Common splitter-angle offset diagnostic for Lougovski Figs. 11 and 12.

### `run(output)`



## [w_direction.py](scripts/w_direction.py)

Fig12 fully separable mixed-state directional bounds; Python standard library.

### `direction(face, x, y)`



### `support_data(m, u)`



### `joint_support(m, R, u)`



### `global_bound(m, R, budget=BUDGET, gap=GAP)`

Cover all directions, with conservative bounds on each parameter box.

Normalization of (±1,x,y) is 1-Lipschitz. B restricted to the
centered subspace has norm .1; centered columns have norm d.
For fixed T, h_b(T) is increasing in b up to its plateau.

### `global_bound.add(face, x, y, h)`



### `construct(m, R, w, row)`

Product odds s*w; vacuum dilution fixes q, r/q fixes R.

### `feasible(m, R)`



### `classify(lower, upper, paper)`



### `run(output)`



## [w_dual.py](scripts/w_dual.py)

Fig12: vacuum plus two product states; standard library, archived lower bounds.

### `target_r(R)`



### `sector(log_odds, phases, m)`



### `evaluate(x, m, R)`

Solve lambda1*q1+lambda2*q2=q and the analogous r equation.

### `amplitude_check(candidate, m)`

Independent full tensor product, sector classification, output summation.

### `improve(x, m, R, sweeps=SWEEPS, phases=False)`



### `search(m, R)`



### `pure_edge(m, R)`

Exact q,r surface: sum odds=q/p and product(1+odds)=1/p.

### `pure_edge.candidate(c, d, row)`



### `run(output)`



## [w_envelope.py](scripts/w_envelope.py)

Fig12: fully separable mixture lower bound retaining triple excitations.

### `triple(t)`

Convex minorant of e3**(1/3), as a function of sqrt(e2).

### `sector(R, q=0.1)`



### `cost(t, p, q)`



### `effective_t(R, steps=80)`



### `lower(R, steps=80)`



### `run(output)`



## [w_high_r.py](scripts/w_high_r.py)

Hadamard global bound and explicit mixed witnesses for Lougovski Fig. 11.

### `load(name, path)`



### `hadamard_mixed_bound(R)`



### `observe(components, matrix)`



### `sharp(R, matrix)`

Construct a product mixture saturating the supporting inequality.

### `run(output)`



## [w_hull.py](scripts/w_hull.py)

Directional quadratic hull supports for Fig12; Python standard library.

### `eigen_upper(a, vector=False)`

Jacobi similarities, then Gershgorin: no eigenvector optimality needed.

### `support(m, u, k)`

For all real unit a: u.(Ma)^2 <= b+k*sqrt(e2(a^2)).

### `cover(m, t, scalar_cap, budget=BUDGET)`



### `cover.add(face, x, y, h)`



### `run(output)`



## [w_joint_bounds.py](scripts/w_joint_bounds.py)

Unify compatible minimum intervals for Lougovski Figs. 11 and 12.

### `read_csv(path)`



### `index(rows, figure_key='figure', cut_key='cut')`



### `run(output)`



## [w_loss_bounds.py](scripts/w_loss_bounds.py)

Standard-library feasible ket bounds for Lougovski Figs. 11 and 12.

### `dot(a, b)`



### `mm(a, b)`



### `network(fig, stage, arm, mode)`



### `observe(a, m, mode)`



### `scale(w)`



### `products(R, count)`



### `ket(z, blocks)`



### `describe(z, blocks, m, mode, R)`



### `block_search(R, size, m, mode, steps)`



### `solve(row, candidates, steps)`



### `run(output, samples=160, steps=100)`



## [w_mixture.py](scripts/w_mixture.py)

Fully separable mixtures, Lougovski 0903.0851v1 Figs 11/12.

Offline extension of w_separable/w_output/w_loss_bounds; no optimisation.
Proof (not inferred from tests):
For a product component, q_j^2 e2(w_j)<=p_j r_j, including zero
vacuum amplitudes by continuity. For the normalized real Hadamard H,
||F_j-1/4||^2<=2 e2. With alpha_j=lambda_j q_j/q, triangle and
Cauchy-Schwarz give ||F-1/4||<=sqrt(2pr)/q, hence
Delta>=3/4-2pr/q^2=3(1-R)/4 for arbitrary fully separable mixtures.
q_j=0 components contribute zero to the single-excitation block.

For any real orthogonal 4x4 M, let D columns be M_ij^2-1/4,
d=max_j ||D_j||, and V_ab,i=M_ia M_ib (a<b). Write
F-1/4=D w+2 V Re(a_a conjugate(a_b)). The real Gram G=V^T V
has spectral norm <=g=max row sum |G_ab|, so
||F-1/4||<=d+2 sqrt(g e2). The SAME conditional triangle argument
gives Delta>=3/4-(d+2 sqrt(g pr)/q)^2 for mixtures.
This separate proof applies to Fig12; no Hadamard assumption there.
Bounds require output eq30 row normalization and orthogonality.
Binary64 guard is conservative, not directed-rounding certification.
Existing local W_SEPARABLE_COMPARISON contains only the weaker mixed
sqrt(R) bound. Archived author-code search found none; no new web search.
Original values use the archived digitization of pp. 9-10.

### `constants(m)`



### `norm_bound(m, R)`



### `product(local)`



### `observe(components, m)`



### `simulate(count=1000, seed=SEED)`



### `grid_checks()`

Match q and R by fixing r_j/q_j for each component, then adding vacuum.

### `run(output, count=1000, source=None)`



## [w_mixtures.py](scripts/w_mixtures.py)

Expanded R=0.5 search: two product components, each with positive vacuum mass.

### `expanded_search(m, witness)`



### `run(output)`



## [w_orthogonal.py](scripts/w_orthogonal.py)

Lougovski Fig12: analytic lower bound for fully separable mixtures.
Only output-stage loss with eq30 row normalization. Standard library only.
The derivation and fixed budget are in W_ORTHOGONAL_COMPARISON.md.

### `support(t, b)`

Nondecreasing concave envelope, including the plateau.

### `lower(R, s=S)`



### `geometry(m)`



### `direct(components, m)`

Independent sector sums and output amplitudes; no lower-bound formula.

### `diagnostics(m)`



### `run(outdir)`



## [w_output.py](scripts/w_output.py)

Global lower bounds for Lougovski Figs. 11/12 output-stage eq30 points.

The output-stage per-projection (eq30) matrix is orthogonal and arm
independent: the single-arm amplitude loss rescales every row of the lossless
interferometer by a positive scalar that cancels when the row is normalised.
For 2+2 and 1+3 block-product pure states with q = 0.1 the single-excitation
weight u on the left block satisfies u(1-u) <= 3R/8, i.e. u in [0, v] or
[1-v, 1] with v = (1-sqrt(1-1.5R))/2.  For each row of the orthogonal matrix
the per-row squared norm on the left block is w_i, and Cauchy-Schwarz gives
F_i <= (sqrt(u w_i) + sqrt((1-u)(1-w_i)))^2.  Orthogonality gives sum F = 1,
so sum F^2 is bounded by the square sum obtained by saturating the row with
the largest cap x (x >= 1/2, otherwise fill several bins with x).  The lower
bound for the class is the minimum over partitions and the two roots.

For mixtures, bound each row by a concave envelope in sqrt(u*(1-u))
and condition the mixture weights on single excitation. The bound is
attained on both 2+2 curves by an explicit block product.

Only Python 3 standard library.  Writes a concise metrics.json and a
rectangular LF comparison.csv into the directory of --output.

### `root(R)`

Small root v of u(1-u)=3R/8; feasible u in [0,v] u [1-v,1] (R<=2/3).

### `row_weights(m, left)`



### `caps_at(weights, u)`



### `xonly_sq(x)`

max sum F^2 over F>=0, sum F = 1, each F_i <= x (fill largest bins).

### `max_sq_vertices(caps)`

Exact max sum F_i^2 over F>=0, sum F = 1, F_i <= caps[i].

The feasible polytope is the intersection of the box [0, caps] and the
simplex sum F = 1.  Sum F^2 is convex, so the maximum is attained at a
vertex: a subset of coordinates saturate their cap and at most one
coordinate is left free with the remainder.

### `partition_lb(m, left, u)`



### `parts_for(cut)`



### `class_lb(m, cut, R)`

Lower bound over all partitions and both roots, plus monotonicity flag.

A valid global class bound only needs feasible u inside [0,v] u [1-v,1]
and every row cap monotone there; the monotonicity prerequisites are
v <= min w_i and max w_i <= 1-v for the row weights w_i of each partition.

### `mixture_bound(m, cut, R)`

Bound for mixtures across partitions. Separable states also obey 2+2.

### `saturating_state(fig, R, m)`

Reconstruct a normalized product ket and evaluate it without the bound.

### `output_matrix(fig, arm)`

Output-stage eq30 matrix; positive arm scalars cancel under row norm.

### `orthogonality_error(m)`

max |dot(row_i,row_j) - delta_ij|; orthogonal real rows => unitary.

### `_key(r)`



### `run(output)`



## [w_paths.py](scripts/w_paths.py)

Single matrix-element attenuation: feasible witnesses, never minima.

### `network(fig, output, input_, mode)`



### `physical(fig, output, input_)`



### `solve(row, output, input_, mode, candidates)`



### `source_rows()`



### `run(output)`



## [w_phases.py](scripts/w_phases.py)

Lougovski et al., Figs. 10–12. Distinguish a fixed phase choice from a minimum.

### `write_csv(path, rows)`



### `archived()`



### `digitize_added(pdf)`

Read the interleaved grid and require a round trip of the original readings.

### `network(fig, port, mode)`



### `directions(n)`



### `envelope(m, n, projectors)`



### `blocks(m, size, R, steps, projectors)`



### `blocks.project(a)`



### `estimate(m, points, n, mode)`



### `separable(R)`



### `ideal_family(m, points)`

Insert the positive, equal-amplitude families of Sec. III without reoptimizing.

### `product_state(eps, pair=False)`



### `witness(fig, stage, mode, R, port=1)`

Physical input states for five exclusions and an attained lower bound for the sixth.

### `exclusions(targets)`



### `calculate(added)`



### `plot(rows, dest)`



### `main()`



## [w_product_points.py](scripts/w_product_points.py)

Add explicit fully separable witnesses at the two missing R values.

### `input_singles(components)`



### `observe(mix, q, eta)`



### `certify_interval(mix, q, figure, low, high)`



### `run(output)`



## [w_reflectivity.py](scripts/w_reflectivity.py)

Invert the Fig. 11/12 2+2 output-stage curve over splitter reflectivity.

### `network(eta)`



### `state(R, eta)`



### `evaluate(R, eta)`



### `minimum(R, eta)`



### `intervals(R, paper)`



### `intervals.inverse(d)`



### `run(output)`



### `intersect(left, right)`



## [w_scatter_biseparable.py](scripts/w_scatter_biseparable.py)

Finite local scatter for 0903.0851v1 §III, Eqs. (17),(18),(21).

Run: python3 -B /path/to/scripts/w_scatter_biseparable.py
Stdlib only; JSON stdout; no files written. This is not the authors' sampling
distribution (distribution, seed and sample count were not published).

### `direction(rng, n)`

Complex Haar direction inside one block's single-excitation sector.

### `tensor(a, b, modes)`

Full 16-dimensional product, blocks ordered as vacuum then singles.

Each block has at most one excitation; the tensor has up to two.
Bit i denotes excitation in mode i. No cross-block coherence is dropped.

### `observe(state)`



### `delta(projections, q)`



### `pure(rng, q, cut)`



### `mix(left, right, weight)`

Mix density operators via unconditional probabilities, then condition.

### `mixed(rng, q, cut)`



### `applicable_interval(q)`



### `interpolate(rows, r)`



### `paper_rows()`



### `span(values)`



### `summarize(samples, q, cut, readings)`



### `run(count=1000, seed=SEED)`



## [w_scatter_product.py](scripts/w_scatter_product.py)

Random pure/mixed scatter for Lougovski et al., arXiv:0903.0851v1 (Figs 3-8).

Independent, stdlib-only, fixed-seed reproduction of the random scatter clouds
the paper reports for fully separable (Fig 3), 2+2 (Fig 4) and 1+3 (Figs 5-8)
four-mode models at fixed single-excitation probability q.  The published
extremal families and their fixed-q lower convex hull are reused read-only from
w_state_verification (the sibling script in this directory).

Conventions (paper Eqs 11, 13, 15, 16 and the reported extremal families):

  * Fully separable state:  prod_i (|0> + eps_i |1>)/sqrt(1+|eps_i|^2), with
        p = 1/prod(1+|eps_i|^2),  q = p*sum|eps_i|^2,   r = 1-p-q.    (Eqs 15/16)
    At a fixed target q, complex eps_i are drawn and a single scale lambda solves
    q(lambda) = target on the small (near-vacuum) branch.  The single-photon
    amplitudes are a_i = eps_i*sqrt(p/q).

  * 2+2 / 1+3 states use two excitation blocks.  With gA,gB in [0,1]:
        q = gA + gB - 2 gA gB,  r = gA gB,  p = (1-gA)(1-gB).
    2+2 draws a random two-mode partition and two random 2-dim intra-group
    superpositions; 1+3 draws a random singleton mode and a random 3-dim
    superposition over the remaining triple.

  * Mixtures are binary (two-component) mixtures of pure states with different
    component q_i.  Weights solve  w1 q1 + w2 q2 = q_fig.  The mixed W-projection
    probabilities are the q_i weighted convex combination (Eq 13),
        F_i = (w1 q1 F1_i + w2 q2 F2_i) / q_fig,
    and  Delta = 1 - sum_i F_i^2.  A naive weighted average of the component
    variances is NOT used (it drops the convexity gap of Eq 13).

  * Beyond random mixing, boundary (extremal-family) pure states at different
    q_i are mixed so that the total q equals q_fig, searching for mixtures below
    the fixed-q pure boundary ('below_pure_boundary').  All constructions and
    deviations are reported separately.

Sampling is a local finite draw:  the authors did not publish their sampling
distribution, seed, or sample count, so these numbers are a documented local
check, not a claim to reproduce the exact clouds.  Script prints one JSON
document to stdout and writes no files.

Usage:
    python3 w_scatter_product.py                -> full JSON
    python3 w_scatter_product.py --quiet        -> JSON without representative scatter
    python3 w_scatter_product.py --seed N       -> override seed

### `gauss_pair(rng)`

Two independent standard normal draws (Box-Muller, random refs only).

### `rand_complex(rng)`



### `rand_unit_complex(rng, n)`



### `F_of(a)`

W-projection probabilities F_i = |<W_i|a>|^2 for a single-photon vector a.

### `delta_of(a)`



### `r_max_for(q, cut)`

Largest r (multi-excitation probability) reachable by a pure state of the
model at fixed q on the near-vacuum (small excitation-) branch.

### `_logq(l, s, S)`



### `_find_peak(s, S)`



### `_q(l, s, S)`



### `_bisect_small(q_t, s, S, lpeak)`



### `_bisect_large(q_t, s, S, lpeak, l_hi)`



### `_solve_separable_lambda(q_t, s)`

Return (small_branch_lambda, large_branch_lambda_or_None, qpeak).

### `_state_from_lambda(lam, q_t, z, s)`



### `sample_pure_at_q(rng, q_t, cut)`

Random pure state of the model at fixed q_t.

Returns (state_on_figure_branch, large_branch_diagnostic_or_None).
figure branch keeps r within [0, r_max(q_t,cut)] (local family range, not the digitized interval).

### `mix_pair(A, B, q_fig)`

Binary mixture of two component states with different q so total=q_fig.

Returns a dictionary with the q_i-weighted projection probabilities; or None
if the two q values do not straddle q_fig.

### `boundary_separable_amplitudes(q, r)`



### `boundary_separable_amplitudes.f(b)`



### `boundary_separable_amplitudes.root(lo, hi)`



### `boundary_block_amplitudes(q, r, cut)`



### `boundary_catalog(cut, q_fig)`



### `_interp(x, pts)`



### `boundary_mixing_search(q_fig, cut)`



### `_summary_stats(rows)`



### `sample_figure(rng, fig)`



### `main()`



## [w_separable.py](scripts/w_separable.py)

Offline pure-state refinements, Lougovski arXiv:0903.0851v1 eq30.

Fixed output loss, q=.1, tolerance=.02, no training or new digitisation.
Reuse W_OUTPUT_COMPARISON.md, W_LOSS_BOUNDS_COMPARISON.md and w_output.py.
Author code was not found in the archived search; see the W output comparison for sources.

Fully separable pure ket: z_i are excitation/vacuum ratios, s=sum|z_i|^2,
w_i=|z_i|^2/s. Then pr/q^2=e2(w)+s*e3(w)+s^2*e4(w)>=e2(w).
For Fig11's real normalized Hadamard matrix, expanding fourth powers gives
sum|Ha|^4 <= 1/4+e2(w)+6 sqrt(prod w), also for complex a by the triangle
inequality. AM-GM on complementary pair products gives 6 sqrt(prod w)<=e2.
Thus Delta>=3/4-3R/4 for pure products. Vacuum-zero cases follow by limits.
For mixtures use e2<=3/8, so Delta_j>=3/4-sqrt(3/2)*sqrt(e2_j).
Conditional weights alpha_j=lambda_j*q_j/q obey
E_alpha sqrt(e2_j)<=sum lambda_j sqrt(p_j*r_j)/q<=sqrt(pr)/q.
Concavity of Delta in the output probabilities then gives the distinct
mixed bound Delta>=3/4*(1-sqrt(R)). Fig12 is not Hadamard.

For a pure 1+3 block product the singleton single-excitation mass u obeys
u(1-u)<=3R/8. With v=(1-sqrt(1-1.5R))/2, u<=v or u>=1-v.
In output coordinates F_i=|y_i|^2, singleton amplitude has magnitude between
max(0,2 max b_i-sum b_i) and sum b_i, b_i=|M_ij|sqrt(F_i).
Use both necessary triangle constraints on every singleton j. A box covering
the output probability simplex is discarded only if both branches fail.
Collision purity is convex, hence its maximum over a box/simplex is at a
vertex. Branch the box with largest purity bound; stopping at any budget
retains an upper bound over ALL unsearched boxes, not a local optimum.
Binary64 with conservative guard, not a formal directed-rounding proof.
1+3 mixtures retain the archived separate bound; no new upper search.

### `simplex_box(lo, hi)`



### `purity_cap(lo, hi)`

Three coordinates at endpoints; fourth determined by sum F=1.

### `triangle_possible(lo, hi, coeff, v)`



### `triangle_bound(m, R, nodes=20000)`



### `triangle_bound.push(lo, hi, j)`



### `separable_pure_bound(fig, R)`



### `separable_mixed_bound(fig, R)`



### `run(output, nodes=20000)`



## [w_shared_witness.py](scripts/w_shared_witness.py)

Test archived fully separable witnesses over the common angle interval.

### `input_singles(components, expected_r=None)`

Return unnormalized single-excitation amplitudes and mixture weight.

### `delta_for(components, q, eta)`



### `certified_upper(components, q, fig, low, high, bins=SUBDIVISIONS)`

Grid maximum plus a global derivative bound covers every closed subinterval.

### `load_inputs()`



### `run(output)`



## [w_singleton.py](scripts/w_singleton.py)

Exact Fig. 11 output/eq30 1+3 minimum, including mixtures.

For a normalized single-excitation vector, let u be its singleton mass.
In the real Hadamard basis, the three within-triple column products are
orthogonal, each of norm 1/2. Their interference vector has norm <=
(1-u)/sqrt(3). The three cross-block products are likewise orthogonal,
giving norm <= t=sqrt(u(1-u)). The two groups are NOT mutually
orthogonal: combine them with the triangle inequality. Taking the larger
root for 1-u gives H(t)=t+(1+sqrt(1-4t*t))/(2sqrt(3)), capped at sqrt(3)/2
for t>=sqrt(3)/4. This envelope is concave and nondecreasing.

A block product obeys q_j*t_j<=sqrt(p_j*r_j), even with higher excitations.
Conditional mixture weights are lambda_j*q_j/q; q_j=0 contributes nothing.
Triangle, Jensen and Cauchy give ||F-uniform||<=H(sqrt(3R/8)).
Thus Delta>=3/4-H^2. A singleton small root and equal triple amplitudes
aligned with any target row attain equality at the four requested R.

Reuses w_output's network and archived paper readings/search record:
W_OUTPUT_COMPARISON.md, W_SEPARABLE_COMPARISON.md, W_MIXTURE_COMPARISON.md,
results/kimble-crosscheck-20261214/README.md (no author code found).
No training or selection; all cuts, arms and target rows are checked.
This is not a Fig. 12 bound or a directed-rounding proof.
Run: python3 -B scripts/w_singleton.py --output /tmp/replay/metrics.json

### `envelope(t)`



### `minimum(R)`



### `populations(R)`



### `block_ket(singleton, x, triple)`

Product (|0>+x|1>) times (|000>+sum triple_i|i>).

### `attaining_ket(R, singleton, target, matrix)`



### `observe(components, matrix)`

Incoherent mixture, directly from all 16 computational amplitudes.

### `check_network(matrix)`



### `random_checks(per_point=128)`

Targeted complex mixtures, different cuts, plus an explicit q_j=0 vacuum.

Each active component has r_j/q_j=r_target/Q. Mixing then diluting
with vacuum fixes q=Q and hence the target R, without sample rejection.
A second ensemble uses arbitrary complex 1+3 block states, including
triple double/triple excitations, at unrestricted R.

### `run(output)`



## [w_state_loss.py](scripts/w_state_loss.py)

Lougovski et al., arXiv:0903.0851v1. Compare fixed loss sites across Figs. 11–12.

### `matrix(fig, stage, arm, mode='click')`

Four rows in detector order. Indices are zero-based before each stage.

### `witness(paper)`

An explicit product of two two-mode blocks, independent of the search.

### `rows(path)`



### `baseline()`

Re-run all original comparisons in isolation and check the archived grid.

### `scan(data)`



### `summarize(data)`



### `plot(data, path)`



### `product13(q, r)`

Eq. (21) on |0>, |1> per mode, retaining the two-excitation sector.

### `observe13(rho)`

Read the sectors and W projections directly from a 16 by 16 density matrix.

### `branch_check(q, search, readings)`

Distinguish the rising continuation of Eq. (22) from a mixed-state bound.

### `scatter(out, base)`



### `main()`



## [w_state_verification.py](scripts/w_state_verification.py)

Portable stdlib reproduction of Lougovski 0903.0851v1; JSON stdout.

### `variance(a)`



### `root(f, a, b)`



### `value(q, r, cut)`



### `curve(q, cut, n=160)`



### `hull(points)`



### `network(R=0.5, T=1)`



### `detected(a, M)`



### `tests()`



### `main()`



## [w_tangent.py](scripts/w_tangent.py)

Fig12 scalar affine supports, conservative quadratic box bounds; stdlib.

### `polynomial(m, axis)`

H=|| (Mx)^2-S/4 ||^2, x_axis=1; sparse exact algebra.

### `derivatives(poly)`



### `derivatives.diff(p, j)`



### `value(poly, x)`



### `class Cover()`



### `Cover.__init__(self, m, k)`



### `Cover.bound(self, axis, c, r)`

Upper bound of (||D||-k||P||)/S on a whole closed box.

### `Cover.certify(self, budget=SPLITS, gap=GAP)`



### `Cover.certify.add(axis, c, r)`



### `classify(lo, hi, paper)`



### `run(output)`



## [wise_echo.py](scripts/wise_echo.py)

Wise et al. stretched-spectrum calibration diagnostic (arXiv:2005.01144v1).

Reuses Eq. (1)-(3), the prior run's grids and an 8,500-spectrum test
budget. No neural-network training or parameter fitting is performed.

### `kernel()`



### `crossing_t2(chi)`



### `delta_spectrum(chi)`



### `run()`



### `main()`



## [wise_spectrum_lstm.py](scripts/wise_spectrum_lstm.py)

Independent simulation of Wise, Morton & Dhomkar, arXiv:2005.01144v1,
Table I and Fig. 3: LSTM extraction of qubit noise spectra from Hahn-echo
coherence decays, compared with the delta-function approximation.

Pipeline (paper Sec. "Proposed methodology"):
* noise spectra of three forms: (1) delta-approx-inverted stretched
  exponentials C(t) = exp(-(t/T2)^p); (2) 1/f^alpha; (3) Lorentzian
  (Delta^2 tau_c/pi)/(1 + (omega tau_c)^2);
* coherence decays C(t) = exp(-chi(t)) with chi(t) = integral of
  S(omega) F(omega t)/omega^2 d omega / 2 pi and the Hahn-echo filter
  F from paper Eq. (1) with n = 1 and pi-pulse duration tau_pi = 100 ns
  (Fig. 1 settings);
* T2 is pinned into the paper's training range 120-600 us by rescaling
  the spectrum amplitude (inferred setting; the paper quotes the range
  but not the parameter distributions);
* a single LSTM (1 layer, 64 units) + dense(50) + exponential output is
  trained on all three classes with mean absolute percentage error on the
  spectrum grid (paper Fig. 2c);
* the delta-function approximation S(omega0) = -pi ln C(t) / t at
  omega0 = pi/t (paper Eq. (3)) is evaluated on the same grid;
* per-spectrum error = grid mean of |S_pred/S_true - 1| in %, matching
  the Table I statistics.

The paper does not publish its W&B-tuned hyperparameters or random
seeds; fixed seeds are used and every inferred setting is flagged.

### `hahn_filter(w, t)`

Hahn-echo filter function, paper Eq. (1) with n = 1.

### `chi_from_spectrum(w, spectrum, t_grid=T_GRID)`

chi(t) = ∫ dω/(2π) S(ω) F(ωt)/ω² with log-trapezoid integration.

### `delta_approx(chi, t_grid=T_GRID, w_out=W_OUT)`

S_delta(ω0) = π χ(t)/t at ω0 = π/t, log-log interpolated.

### `make_stretched(rng)`

Spectrum from a stretched-exponential decay via the delta approx.

The target spectrum is S(ω) = π χ(t)/t at ω = π/t with χ(t) = (t/T2)^p
(paper data-generation item 1), i.e. S(ω) = (ω/π)^{1-p} (π/(ω T2))^p π/ω
on any grid.  The input decay is the forward propagation of this spectrum
through Eq. (2), so the delta-function approximation has a nonzero error
for this class just like the other two (Table I shows 17.6%, not 0).

### `make_stretched.s_of(w)`



### `make_one_over_f(rng)`

S = A / ω^α with A calibrated so the forward decay has chi(T2) = 1.

### `make_lorentzian(rng)`

S = (Δ²τc/π)/(1+(ωτc)²) with Δ calibrated so chi(T2) = 1.

### `generate(count, seed)`

Generate one dataset split; returns arrays per class.

### `dataset(seed, train=TRAIN_PER_CLASS, val=VAL_PER_CLASS, test=TEST_PER_CLASS)`



### `stack(split)`

Network input is chi(t) = -ln C(t), the sufficient statistic of the
decay curve; targets are the spectra on W_OUT.

### `train_lstm(x_train, y_train, x_val, y_val, epochs=30, seed=SEED, device='cpu')`

LSTM(64) + dense(50) + exp output; MAPE loss on the spectrum grid.

### `class train_lstm.Net(torch.nn.Module)`



### `train_lstm.Net.__init__(self)`



### `train_lstm.Net.forward(self, x)`



### `predict(net, x)`



### `percent_errors(pred, true)`

Per-spectrum mean |S_pred/S_true - 1| in %.

### `main()`



## [wolf_fiber.py](scripts/wolf_fiber.py)

Wolf et al., quant-ph/0306177v2. Vacuum covariance I, optical squeezing r.

### `extract(source)`



### `project(camera, xyz)`



### `depth(camera, u, v, xy)`



### `calibrate()`



### `surface(vertices)`



### `rim(a, b, q, p, clean_rank=True)`

Optimize Eqs. (26)-(30) on the whole rim, including rank zero and one.

### `rim.candidate(u)`



### `rim.score(xx)`



### `fiber(ell, tau, mode, factor=1.0)`



### `closed(a, b, q, p)`

Equal and opposite correlations. Largest feasible v=exp(-2r) up to one.

### `lines(vertices)`



### `standard(cm)`

Interleaved quadratures. Return Eq. (15) parameters and local congruence.

### `standard.whiten(v)`



### `general(rng, i)`



### `mixed(rng, i)`



### `fiber_checks(line)`



### `fiber_checks.gap(x)`



### `run(output, source=None, draw=False)`



### `run.largest(rows, *fields)`



### `plot(base, line, grid, products)`



## [wolf_gaussian_eof.py](scripts/wolf_gaussian_eof.py)

Wolf, Giedke, Kruger, Werner & Cirac, PRA 69, 052320 (2004): Gaussian entanglement of formation.

### `H(r)`

Eq. (8): entropy of a thermal mode with mean photon number sinh^2(r), in ebits.

### `symplectic_eigenvalues(cm)`

Symplectic eigenvalues in interleaved (Q1,P1,Q2,P2,...) order, vacuum=1.

### `pt_min_sympl(cm)`

Smallest PT symplectic eigenvalue for a two-mode CM in (Q1,Q2,P1,P2) ordering (vacuum=1).

### `eg_symmetric(n, kq, kp)`

Symmetric-state E_G; the PT eigenvalue of a pure TMSV is exp(-2r).

### `eg_general(na, nb, kq, kp)`

Eqs. (26)-(30) via the 1D rim parameterization of det(Cq-X)=det(X-Cp^{-1})=0.

### `eg_general.correlation(X)`



### `eg_general.m_of(theta)`



### `joint_pure_entropy(r1, r2)`

Reduce the four-mode pure product across (A1,A2)|(B1,B2), then take its entropy.

### `fiber_eg(r, ell, tau, mode='symmetric')`

Eqs. (34)-(35): E_G after fiber transmission of length ell/l_A with temperature tau.

### `run(output, plot=False)`



## [wootters_entanglement_of_formation.py](scripts/wootters_entanglement_of_formation.py)

Wootters, PRL 80, 2245 (1998): entanglement of formation of an arbitrary state of two qubits.

### `E_of_C(C)`

Eq. (8): binary entropy of (1 + sqrt(1 - C^2))/2.

### `concurrence(rho)`

Eq. (10): max(0, lambda_1 - lambda_2 - lambda_3 - lambda_4).

### `optimal_decomposition(rho)`

Construct Wootters' optimal pure-state decomposition (Eqs. 11-23).

### `random_two_qubit_state(rng)`



### `run(output, plot=False)`



## [wootters_optimal.py](scripts/wootters_optimal.py)

Wootters (1998), Eqs. (11)–(24): attain the two-qubit convex roof explicitly.

### `spectrum(rho)`

Subnormalized columns and Eq. (10) via singular values of sqrt(rho) Y sqrt(rho)*.

### `tilde_basis(v)`

Solve tau u* = lambda u as a real symmetric eigenproblem, including degeneracies.

### `zero_ensemble(x, lam)`

Eqs. (23)–(24): close the first two sides against the aligned last two.

### `pre(z)`



### `optimal_decomposition(v)`

Equalize signed preconcurrences, freezing one column after each rotation.

### `measure(z)`

Independent pure-state checks via the Schmidt spectrum and 2|det A|.

### `bfgs(v, initial)`

Replay the earlier QR search after removing only numerical null directions.

### `bfgs.objective(params)`



### `controls()`



### `evaluate(name, rho, expected=None)`



### `run(output)`



### `run.record(name, rho, expected=None)`



## [zhang_axes.py](scripts/zhang_axes.py)

Fig19: shared unequal quadrature gains, vacuum input; stdlib only.

### `two_axis(s, a, optics, gx, gp)`



### `span(c, lo, hi)`



### `prepare(recs, bob, xi)`



### `exclude(points, limit=LIMIT)`



### `calculate()`



### `main()`



## [zhang_calibration.py](scripts/zhang_calibration.py)

Fig.19: common Fig.10 y-calibration factor; exact (q,c) LP + analytic t bound.

### `points()`



### `ncoeff(p, bc)`

N(t,c)=alpha0+alpha2*t^2+c*(beta0+beta1*t+beta2*t^2).

### `eval_n(co, c, t)`



### `one_constraints(ps, bc)`

a*q+b*c+d >= 0 for c band, 0<=q<=QMAX and all 12 fidelity bands.

### `solve_halfplanes(ineq)`

Eliminate q then c from linear half-planes; no grid or sampling.

### `witness(ps, c, q, t, bob)`



### `fixed_case(ps, bc, bob)`



### `quad_extreme(c0, c1, c2, fn=max)`



### `victor_open(ps)`

Analytic exclusion for all 0<t<=1 and c in [CLO,CHI].

### `calculate()`



### `main()`



## [zhang_continuous.py](scripts/zhang_continuous.py)

Continuous interval exclusion with rational arithmetic; standard library.

### `class I()`



### `I.__init__(self, a, b=None)`



### `I.__add__(self, o)`



### `I.__neg__(self)`



### `I.__sub__(self, o)`



### `I.__rsub__(self, o)`



### `I.__mul__(self, o)`



### `I.__truediv__(self, o)`



### `I.sqrt(self)`



### `I.square(self)`



### `I.values(self)`



### `box(x)`



### `db(x)`



### `inputs()`



### `b_bounds(row, e, x)`



### `solve(rows, budget=200000)`



### `run(budget=200000)`



### `main()`



## [zhang_coupled.py](scripts/zhang_coupled.py)

Zhang Fig 19 joint (q=0.988 xi^2, t=sqrt(alpha_v)) feasibility.

Each point's fidelity band is translated to quadratic lower/upper bounds on q
as functions of t.  The intersection over all fourteen square/triangle points
and the physical domain is empty; repelling pairs are proved globally
infeasible with exact Fraction interval arithmetic.  Baselines (the original
four reference comparisons and the measured circles) reuse zhang_joint
unchanged.  Python 3 standard library only.

### `load_records()`

Same fixed Fig.19 rows as zhang_joint; zero power is vacuum.

### `point(series, power, paper, pr)`

Quadratic q-bounds for one point; N(t)=c0+c1*t+c2*t^2.

### `point.quad(den)`



### `n_at(p, t)`



### `q_interval(p, t)`

Feasible q interval at fixed t, or None when N(t)>=0 (empty).

### `alive_domain(points)`

Largest t interval on which every point has a non-empty q interval.

### `full_gap(points, qpmax, t)`



### `full_set_supremum(points, qpmax)`



### `pair_gap(p1, p2, t)`



### `pair_maxgap(p1, p2, pts=40000)`



### `refine(p1, p2, t0, pts=40000, radius=0.002)`



### `quad_range(c2, c1, c0, ta, tb)`

Exact range of c2*t^2+c1*t+c0 over [ta,tb] using Fractions.

### `pair_prove(p1, p2, budget=100000)`

Prove that no (q,t) in [0,.988]x[0,1] satisfies both points.

A subinterval is discarded when (i) either N is non-negative throughout
(that point has no feasible q there) or (ii) a conservative lower bound of
max(q_lo) exceeds an upper bound of min(q_hi), so the two feasible q sets
cannot touch.  All arithmetic is exact rational interval arithmetic.

### `analytic_bound(p1, p2)`

max_t (min hi - max lo) <= max_t (hi_1 - lo_2) for this pair.

### `report_pair(p1, p2, best, bt, proof)`



### `calculate()`



### `main()`



## [zhang_curves.py](scripts/zhang_curves.py)

Compare Zhang et al. PRA 67, 033802, Figs. 2–5 against arXiv v1 EPS vertices.

### `read_vertices(path=REFERENCE)`



### `extract_eps(directory)`

Read numeric coordinates only. Never execute PostScript.

### `rescale(position, axis)`



### `phase_noise(angle, rms_degrees)`

Eqs. (13)–(14), ideal optics and only the EPR lock fluctuating.

### `predict(fig, label, x, ideal=IDEAL)`



### `backpropagation()`

Two interpretations of IV D. Neither supplies inputs for Figs. 2–5.

### `compare(rows)`



### `summarize(groups)`



### `draw(groups, path)`



### `main()`



## [zhang_gain.py](scripts/zhang_gain.py)

Zhang Fig.19 common normalized gain and coherent intensity (stdlib).

### `opt(b)`



### `qat(c, g)`



### `F(s, a, o, g, I=0.0)`



### `qpoly(s, a, o)`



### `roots(a, b, c)`



### `merge(xs, tol=1e-11)`



### `q_intervals(c, lo=-math.inf, hi=math.inf)`



### `inter(xs, ys)`



### `all_inter(xs)`



### `load()`



### `comps(pair, xi, o, err)`



### `allowed(clo, chi, y, err)`



### `has(iv, g)`



### `jiv(iv)`



### `best_g(pts)`



### `k_bounds(qlo, qhi, y)`



### `kiv(clo, chi, y, g)`



### `exclude_joint(pts, limit=50000)`



### `max_overlap(ivs)`



### `joint(pts)`



### `joint.at(g)`



### `calculate()`



### `main()`



## [zhang_intervals.py](scripts/zhang_intervals.py)

Fig.19: propagate Fig.10 reading intervals; test joint (q,t). Stdlib only.

### `load_fig10()`



### `make_points(data, pairs)`



### `coef(pr, bc)`



### `prepare(points, bc)`



### `ev(c, t)`



### `qspan(points, t, qphys)`



### `model_fidelity(pr, q, bob, t, optics=None)`



### `witness(points, q, bob, t)`



### `bob_case(points, qphys)`



### `victor_case(points, qphys, n=20000)`



### `victor_case.at(t)`



### `calculate()`



### `main()`



## [zhang_joint.py](scripts/zhang_joint.py)

图19双支传播和共同参数连续区间；仅标准库。

### `load()`



### `input_pair(pair, xi)`



### `physical_lower(pair)`

Necessary and sufficient q lower bound for positive physical two-axis covariance.

### `propagate(pair, xi, bob=False, alpha=None)`



### `intersect(left, right)`



### `polynomial_band(a, b, c, lo, hi, domain)`

All closed intervals where lo <= a*t²+b*t+c <= hi, without grid search.

### `polynomial_band.inside(x)`



### `constraints(records, kind, bob=False, xi=0.972)`



### `calculate()`



### `main()`



## [zhang_loss.py](scripts/zhang_loss.py)

Offline loss constraints for quant-ph/0207076v1; standard library only.

### `scale(value, axis)`



### `tolerance(fig)`



### `load(path=REFERENCE)`



### `interp(points, x, extrapolate=False)`



### `loss_from_gain(power, gain, e)`



### `spectrum(power, loss, e, bandwidth=B)`



### `pair_loss(s_db, a_db)`



### `loss_interval(s_db, a_db, tol)`



### `pair_diagnostics(power, s_db, a_db)`



### `propagated(pair, xi, bob)`



### `common_bandwidth_scan(gains, diagnostics, data)`

Feasibility only; central gain, exact branch tolerance intervals.

Enumerate E=.019..026 by .00001. An empty scan is not an exclusion
over continuous E or the full gain tolerance rectangle.

### `run(data)`



### `run.add(fig, name, model, power, paper, value, condition, tol=None, status='ok')`



### `run.prediction(power, e, mode)`



### `main()`



## [zhang_pump.py](scripts/zhang_pump.py)

Pump, classical gain and fidelity in Zhang et al., quant-ph/0207076v1.

### `extract(folder)`



### `coordinates(rows)`



### `interpolate(points, x)`



### `normalized(power_mw, loss, nonlinearity)`



### `pump_db(power_mw, loss, variable)`



### `signal_db(gain_db, input_db, before_detection=False)`



### `predict_fidelity(pair, xi, bob)`



### `by_power(points)`



### `compare(data)`



### `plot(rows, path)`



### `main()`



## [zhang_pump_model.py](scripts/zhang_pump_model.py)

Independent loss at every Zhang Fig. 10 pump, plus Fig. 7 forward controls.

### `bounds(p, s, a, e)`

Return raw b² and (bq)² ranges before imposing nonnegativity.

### `constraints(pairs, e)`



### `score(fig, points)`



### `forward(data, pairs, e, twice)`



### `forward.loss(p)`



### `forward.gain(p)`



### `calculate()`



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



## [zhang_transfer.py](scripts/zhang_transfer.py)

Replay Zhang Fig. 19 with explicit source and detector reference planes.

### `transfer(variance, scale)`



### `at_port(pair, optics, scale)`



### `power_map(points)`



### `compare(data)`



### `forward_triangles(data)`

Replay the Fig. 8 loss inference without consuming Fig. 10 curve values.

### `row(branch, power, paper, model, reading, port, scale)`



### `port_audit()`



### `final_print(rows)`

Post-run comparison to the printed Fig. 19, without changing any inputs.

### `metrics(rows)`



### `main()`
