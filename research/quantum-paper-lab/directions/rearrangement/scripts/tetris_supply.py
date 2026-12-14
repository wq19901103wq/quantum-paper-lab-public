#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tetris_supply.py — 图3 原子不足（initial atom supply）精确统计对照。

只读归档结果 results/tetris-fig3-20261211/{metrics,fit-loading}.json，
不重复采样、不调用规划器。主指标：独立 Bernoulli(0.5) 装载下，给定实际阵列
边长 side 与目标原子数 N，初态原子不足概率 P[Bin(side^2, 0.5) < N] 的精确值、
每点 10,000 次对应的期望不足数、归档实际不足数，以及相对论文 0.18% 的
精确二项尾概率（样本波动能解释观测差异的程度）。另附“重抽一次”诊断
（每点多至两次独立装载，两次均不足才判失败，概率 p^2）。

环境：Python 3 标准库（math/json/csv/hashlib/argparse），无第三方依赖。
输出：确定性 JSON（paper_reproduced=false）与同目录 comparison.csv（LF 换行）。
"""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

PAPER_RATE = 0.0018  # 论文第 6 页宣称的 0.18% 原子不足率
POINTS_PER_ROW = 10000  # 论文图注：每点平均 10,000 次
GROUP_ORDER = ["compact", "staggered", "sequential"]


def _betacf(a, b, x):
    """Numerical Recipes 的续分式（Lentz）。返回 I_x(a,b) 的比值部分。"""
    MAXIT = 400
    EPS = 3.0e-14
    FPMIN = 1.0e-300
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < FPMIN:
        d = FPMIN
    d = 1.0 / d
    h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < EPS:
            break
    return h


def _betai_log(a, b, x):
    """精确到双精度的 I_x(a,b)，返回 (log 自然值, 值)。

    尾部极小（如 1e-3000）时会下溢为 0.0，但 log 仍准确，供 log10 报告使用。
    """
    if x <= 0.0:
        return -math.inf, 0.0
    if x >= 1.0:
        return 0.0, 1.0
    log_bt = (
        math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    )
    if x < (a + 1.0) / (a + b + 2.0):
        cf = _betacf(a, b, x)
        log_v = log_bt + math.log(cf) - math.log(a)
        v = 0.0 if log_v < -745.0 else math.exp(log_v)
        return log_v, v
    cf = _betacf(b, a, 1.0 - x)
    log_small = log_bt + math.log(cf) - math.log(b)
    small = 0.0 if log_small < -745.0 else math.exp(log_small)
    v = 1.0 - small
    return (0.0 if v <= 0.0 else math.log(v)), v


def binom_le(k, n, p):
    """P[Bin(n,p) <= k]。"""
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    if p <= 0.0:
        return 1.0
    if p >= 1.0:
        return 0.0
    return _betai_log(n - k, k + 1, 1.0 - p)[1]


def binom_ge(k, n, p):
    """P[Bin(n,p) >= k]。"""
    if k <= 0:
        return 1.0
    if k > n:
        return 0.0
    if p <= 0.0:
        return 0.0
    if p >= 1.0:
        return 1.0
    return _betai_log(k, n - k + 1, p)[1]


def binom_ge_log10(k, n, p):
    """P[Bin(n,p) >= k]，返回 (log10, 值)。尾极小时值下溢、log10 仍准确。"""
    if k <= 0:
        return 0.0, 1.0
    if k > n:
        return -math.inf, 0.0
    if p <= 0.0:
        return -math.inf, 0.0
    if p >= 1.0:
        return 0.0, 1.0
    log_v, v = _betai_log(k, n - k + 1, p)
    return log_v / math.log(10.0), v


def chernoff_ge_log10(n, p, k):
    """严格上界（Chernoff/Sanov 大偏差）：log10(P[Bin(n,p) >= k]) <= 该值。

    仅当 k > n p 时给出非平凡上界；返回的是“真对数概率的一个上界”，
    即 log10(真概率) <= 返回值。
    """
    if k <= n * p:
        return 0.0
    a = k / n
    if a > 1.0 or p == 0:
        return -math.inf
    if a == 1.0:
        return n * math.log10(p)
    d = a * math.log(a / p) + (1.0 - a) * math.log((1.0 - a) / (1.0 - p))
    return -n * d / math.log(10.0)


def hoeffding_le_log10(total_draws, mean, c):
    """严格上界（Hoeffding）：P[Z <= c] <= exp(-2 (mean-c)^2 / total_draws)，c<=mean。

    其中 Z 是 total_draws 个独立 Bernoulli 的和。
    """
    if c >= mean:
        return 0.0
    t = mean - c
    return -2.0 * t * t / total_draws / math.log(10.0)


def forecast_geometry(group, L):
    """按图 3 的口径重建阵列边长与目标原子数（用于与归档互证）。"""
    if group in ("compact", "sequential"):
        n = L * L
        side = math.ceil(math.sqrt(2.0) * L + 1.0)
    elif group == "staggered":
        n = (L * L + 1) // 2  # L×L 棋盘目标：奇数 L 时取上整
        side = L + 1
    else:
        raise ValueError("unknown group: %r" % (group,))
    return n, side


def log_cdf_le(specs, c):
    """Log P[sum Bin(n_i, p_i) <= c]. Nonnegative counts permit truncation at c."""
    if c < 0:
        return -math.inf
    prev = [0.0]
    for n, p in specs:
        if p == 0:
            continue
        if p == 1:
            if n > c:
                return -math.inf
            prev = [-math.inf] * n + prev[: c + 1 - n]
            continue
        log_odds = math.log(p) - math.log1p(-p)
        pmf = [n * math.log1p(-p)]
        for k in range(1, min(n, c) + 1):
            pmf.append(pmf[-1] + math.log((n - k + 1) / k) + log_odds)
        nxt = []
        for total in range(min(c + 1, len(prev) + len(pmf) - 1)):
            terms = [
                prev[total - k] + pmf[k]
                for k in range(max(0, total - len(prev) + 1), min(total + 1, len(pmf)))
            ]
            nxt.append(logsumexp(terms))
        prev = nxt
    return min(0.0, logsumexp(prev))


def logsumexp(terms):
    peak = max(terms)
    if peak == -math.inf:
        return peak
    return peak + math.log(math.fsum(math.exp(x - peak) for x in terms))


def poisson_binomial_cdf_le(specs, c):
    return math.exp(log_cdf_le(specs, c))


def load_archived(base):
    """读归档的 28 点结果与 fit-loading；校验 metrics 哈希与记录一致。"""
    base = Path(base)
    metrics_path = base / "results/tetris-fig3-20261211/metrics.json"
    fit_path = base / "results/tetris-fig3-20261211/fit-loading.json"
    metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    fit = json.loads(fit_path.read_text(encoding="utf-8"))
    mhash = hashlib.sha256(metrics_path.read_bytes()).hexdigest()
    fhash = hashlib.sha256(fit_path.read_bytes()).hexdigest()
    if mhash != fit["baseline_sha256"]:
        raise ValueError("metrics.json sha256 does not match fit-loading.json baseline_sha256")
    if len(metrics["rows"]) != 28:
        raise ValueError("expected 28 archived rows")
    return metrics, fit, mhash, fhash


def compute_points(metrics, fit):
    """逐规模计算精确不足概率、期望、二项尾值与重抽一次诊断。"""
    shortage_lookup = {}
    for g in GROUP_ORDER:
        for item in fit["groups"][g]["shortage"]:
            shortage_lookup[(g, item["N"])] = item
    points = []
    for r in metrics["rows"]:
        g, L, N, side = r["group"], r["L"], r["N"], r["reservoir_side"]
        nf, sf = forecast_geometry(g, L)
        if (nf, sf) != (N, side):
            raise ValueError(
                "geometry mismatch for %s L=%d: archived N/side=%d/%d forecast=%d/%d"
                % (g, L, N, side, nf, sf)
            )
        sites = side * side
        trials = r["trials"]
        if trials != POINTS_PER_ROW:
            raise ValueError("unexpected trials per point: %d" % trials)
        observed = r["insufficient"]
        p = binom_le(N - 1, sites, 0.5)  # P[Bin(sites, 0.5) < N]
        expected = trials * p
        ref = shortage_lookup[(g, N)]
        if abs(p - ref["probability"]) > 1e-9 or ref["observed"] != observed:
            raise ValueError("archived shortage mismatch for %s N=%d" % (g, N))
        points.append(
            dict(
                group=g,
                L=L,
                N=N,
                side=side,
                sites=sites,
                trials=trials,
                observed=observed,
                observed_rate=observed / trials,
                insuff_prob=p,
                expected=expected,
                upper_tail=binom_ge(observed, trials, p),
                lower_tail=binom_le(observed, trials, p),
                redraw_fail_prob=p * p,
                expected_redraw_fail=trials * p * p,
            )
        )
    return points


def compute_aggregates(points):
    """逐组及全体：观测/期望/标准差/z、相对论文 0.18% 的精确尾概率与重抽一次期望。"""
    aggs = []
    for g in GROUP_ORDER + ["all"]:
        sel = points if g == "all" else [pt for pt in points if pt["group"] == g]
        draws = sum(pt["trials"] for pt in sel)
        observed = sum(pt["observed"] for pt in sel)
        expected = sum(pt["expected"] for pt in sel)
        var = sum(pt["trials"] * pt["insuff_prob"] * (1.0 - pt["insuff_prob"]) for pt in sel)
        sd = math.sqrt(var)
        z = (observed - expected) / sd if sd > 0 else None
        paper_count = int(round(PAPER_RATE * draws))
        ge_log10, ge_val = binom_ge_log10(observed, draws, PAPER_RATE)
        le_val = binom_le(observed, draws, PAPER_RATE)
        log_model = log_cdf_le([(pt["trials"], pt["insuff_prob"]) for pt in sel], paper_count)
        hoeffding_log10 = hoeffding_le_log10(draws, expected, paper_count)
        chernoff_log10 = chernoff_ge_log10(draws, PAPER_RATE, observed)
        redraw_expected = sum(pt["expected_redraw_fail"] for pt in sel)
        aggs.append(
            dict(
                group=g,
                draws=draws,
                observed=observed,
                observed_rate=observed / draws,
                expected=expected,
                expected_rate=expected / draws,
                sd_bernoulli=sd,
                z=z,
                paper_implied_rate=PAPER_RATE,
                paper_implied_count=paper_count,
                paper_ge_exact=ge_val,
                paper_ge_log10=ge_log10,
                paper_le_exact=le_val,
                paper_chernoff_ge_log10=chernoff_log10,
                model_le_paper_exact=math.exp(log_model),
                model_le_paper_log10=log_model / math.log(10.0),
                model_le_paper_hoeffding_log10=hoeffding_log10,
                ratio_observed_over_paper=observed / paper_count,
                redraw_once_expected=redraw_expected,
                redraw_once_rate=redraw_expected / draws,
                n_points=len(sel),
            )
        )
    return aggs


def redraw_diagnostic(points):
    """重抽一次口径：每点多至两次独立装载，两次均不足才计为失败。

    组内不同点的不足概率不同。按尝试计数时需按各点期望尝试数 1+p 加权。
    """
    merged = []
    for g in GROUP_ORDER + ["all"]:
        sel = points if g == "all" else [pt for pt in points if pt["group"] == g]
        draws = sum(pt["trials"] for pt in sel)
        events = sum(pt["expected"] for pt in sel)
        failures = sum(pt["expected_redraw_fail"] for pt in sel)
        merged.append(
            dict(
                group=g,
                tries=draws,
                redraw_event_rate=events / draws,
                final_fail_rate=failures / draws,
                per_attempt_rate=(events + failures) / (draws + events),
            )
        )
    return merged


def build(base):
    metrics, fit, mhash, fhash = load_archived(base)
    points = compute_points(metrics, fit)
    aggs = compute_aggregates(points)
    diag = redraw_diagnostic(points)
    result = dict(
        paper="arXiv:2210.10364v2 Fig.3 (Wang et al., Phys. Rev. Applied 19, 054032 (2023))",
        paper_reproduced=False,
        primary_metric=(
            "per-size exact atom-insufficiency probability P[Bin(side^2, 0.5) < N] "
            "under independent Bernoulli(0.5) loading with the archived Fig.3 array "
            "sides and 10,000 draws per point; group/merged observed vs expected; "
            "exact binomial tail P[Bin(draws, 0.0018) >= observed] giving the chance "
            "that sampling fluctuation around the paper nominal 0.18% explains the "
            "archived shortfall counts; exact P[Poisson-binomial <= 0.18% draw] "
            "under the archived geometry"
        ),
        baseline=(
            "archived insufficient counts from results/tetris-fig3-20261211/metrics.json "
            "(compact 298/80,000, staggered 3,084/130,000, sequential 439/70,000, "
            "merged 3,821/280,000) and the paper's 0.18% atom-shortage claim"
        ),
        precision=(
            "double-precision via regularised incomplete beta (Lentz continued "
            "fraction) and exact truncated Poisson-binomial convolution; extreme tails "
            "reported as (log10 estimate, value maybe 0.0 on underflow) with strict "
            "Chernoff/Hoeffding upper bounds"
        ),
        selection=(
            "all 28 archived Fig.3 points reused as-is; no new draws, no redraws, no "
            "selection; denominator for the paper-wide rate and redraw rule remain unconfirmed"
        ),
        budget="no training budget; pure Python 3 standard library; deterministic output",
        paper_insufficiency_rate_nominal=PAPER_RATE,
        inputs=dict(
            metrics="results/tetris-fig3-20261211/metrics.json",
            metrics_sha256=mhash,
            fit_loading="results/tetris-fig3-20261211/fit-loading.json",
            fit_loading_sha256=fhash,
        ),
        points=points,
        aggregates=aggs,
        diagnostic=dict(
            redraw_once=diag,
            note=(
                "redraw-once convention: each point draws at most two independent "
                "arrays; a point fails only if both are insufficient (p^2). The "
                "per-size per-attempt rate is unchanged, pooled weights shift; the "
                "per-final-point drop rate becomes p^2. Whether the authors redraw, "
                "count attempts, or size arrays differently is not confirmed."
            ),
        ),
        meta=dict(
            schema_version=1,
            group_order=GROUP_ORDER,
            points_per_row=POINTS_PER_ROW,
            language="zh",
        ),
    )
    return result


def _csv_rows(result):
    rows = []
    for pt in result["points"]:
        rows.append(
            dict(
                kind="point",
                group=pt["group"],
                L=pt["L"],
                N=pt["N"],
                side=pt["side"],
                sites=pt["sites"],
                trials=pt["trials"],
                observed=pt["observed"],
                observed_rate=pt["observed_rate"],
                insuff_prob=pt["insuff_prob"],
                expected=pt["expected"],
                upper_tail=pt["upper_tail"],
                lower_tail=pt["lower_tail"],
                redraw_fail_prob=pt["redraw_fail_prob"],
                expected_redraw_fail=pt["expected_redraw_fail"],
            )
        )
    for a in result["aggregates"]:
        rows.append(
            dict(
                kind="aggregate",
                group=a["group"],
                L="",
                N="",
                side="",
                sites="",
                trials=a["draws"],
                observed=a["observed"],
                observed_rate=a["observed_rate"],
                insuff_prob="",
                expected=a["expected"],
                upper_tail="",
                lower_tail="",
                redraw_fail_prob="",
                expected_redraw_fail=a["redraw_once_expected"],
            )
        )
    return rows


FIELDS = [
    "kind",
    "group",
    "L",
    "N",
    "side",
    "sites",
    "trials",
    "observed",
    "observed_rate",
    "insuff_prob",
    "expected",
    "upper_tail",
    "lower_tail",
    "redraw_fail_prob",
    "expected_redraw_fail",
]


def write_output(result, out):
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    csv_path = out.with_name("comparison.csv")
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(_csv_rows(result))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", required=True, help="metrics.json 输出路径")
    args = p.parse_args(argv)
    root = Path(__file__).resolve().parents[1]
    result = build(root)
    write_output(result, args.output)
    return result


if __name__ == "__main__":
    main()
