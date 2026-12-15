"""Lower bound on assignment distances for arXiv:2604.08669v1 Fig. 3.

The distance h to the complement of the target is 1-Lipschitz. The sum
of h at distinct starting sites cannot exceed the sum at all occupied
sites. Subtracting this from the total at the endpoints leaves at least
the sum over vacant targets. Both mean and maximum displacement are
therefore bounded below by this sum divided by the target count.
"""
import argparse
import csv
import json
import math
import random
from pathlib import Path

PAPER = "arXiv:2604.08669v1 Fig.3 (2026-04-09)"
INIT_SIDE, TARGET_SIDE = 127, 101
N_SITES, N_TARGET = INIT_SIDE ** 2, TARGET_SIDE ** 2
N_INSTANCES, RING_SITES = 1024, N_SITES - N_TARGET
# 论文图 3 记录值（FAST_LOADING_COMPARISON.md）：(指标, 数值, 小数位数)
OBSERVED = [("avg_hungarian", 0.5112, 4), ("avg_gnn", 0.5120, 4),
            ("max_hungarian", 1.82, 2), ("max_gnn", 1.93, 2)]
# 解析的 8 档装载率，覆盖论文 50%–80% 并含 10201/16129 附近。
P_LEVELS = [0.50, 0.62, N_TARGET/N_SITES, 0.64, 0.645, 0.65, 0.70, 0.80]
SIM_SEEDS = [(0.50, 20261215), (0.80, 20261216)]


# ---------------------------------------------------------------- potential
def flat_potential(init_side, target_side):
    """全阵列一维势；目标区 min(i+1,j+1,side-i,side-j)，区外 0。"""
    return [potential_site(init_side, target_side, x, y)
            for x in range(init_side) for y in range(init_side)]


def potential_site(init_side, target_side, x, y):
    """单个格点势：目标内到外沿最短欧氏步数，目标外 0。"""
    off = (init_side - target_side) // 2
    if off <= x < off + target_side and off <= y < off + target_side:
        i, j = x - off, y - off
        return min(i + 1, j + 1, target_side - i, target_side - j)
    return 0


H = flat_potential(INIT_SIDE, TARGET_SIDE)
S1 = math.fsum(H)                    # sum h
S2 = math.fsum(v * v for v in H)     # sum h^2
# 势和恒等式：sum h = sum_{k=1,3,...,101} k^2
assert int(S1) == sum(k * k for k in range(1, TARGET_SIDE + 1, 2)), "potential sum identity"


# ---------------------------------------------------------------- sampling
def log_binom(k, n, p):
    """ln C(n,k) p^k (1-p)^(n-k)。"""
    return (math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)
            + k * math.log(p) + (n - k) * math.log1p(-p))


def feasible_dist(p, n, s_min=N_TARGET):
    """S >= s_min 的二项分布；logpmf 减最大值归一。返回 (S, 权重, P(S>=s_min))。"""
    Ss = list(range(s_min, n + 1))
    lp = [log_binom(S, n, p) for S in Ss]
    m0 = max(lp)
    raw = [math.exp(x - m0) for x in lp]
    z = math.fsum(raw)
    return Ss, [r / z for r in raw], min(1., math.exp(m0 + math.log(z)))


def cond_moments(S, n, n_target, s1, s2):
    """固定已装载总数 S 时 L 的期望与方差（不放回抽样，有限总体修正）。"""
    sigma2 = s2 / n - (s1 / n) ** 2
    return ((n - S) / n * s1 / n_target,
            S * (n - S) / (n - 1.0) * sigma2 / (n_target * n_target))


def marginal_moments(p, n, n_target, s1, s2, s_min=N_TARGET):
    """对 S 的条件二项（截断到 >= s_min）用全方差公式求 E[L]、Var[L]。"""
    Ss, w, p_feas = feasible_dist(p, n, s_min)
    ev = [cond_moments(S, n, n_target, s1, s2) for S in Ss]
    e_bar = math.fsum(wi * el for (el, _), wi in zip(ev, w))
    v_cond = math.fsum(wi * vl for (_, vl), wi in zip(ev, w))
    v_exp = math.fsum(wi * (el - e_bar) ** 2 for (el, _), wi in zip(ev, w))
    return e_bar, v_cond + v_exp, p_feas, Ss, w


def cantelli_upper_bound(mu, var, a):
    """下尾 Cantelli：若均值 mu>a，Pr[W(1024 平均)<=a]<=vw/(vw+(mu-a)^2)。"""
    if mu <= a:
        return None
    vw = var / N_INSTANCES
    return vw / (vw + (mu - a) ** 2)


# ---------------------------------------------------------------- simulation
def simulate(p, seed, n=N_INSTANCES, h=H, n_sites=N_SITES, n_target=N_TARGET):
    """固定种子：先按条件二项抽装载总数，再不放回抽空格，计算 L。"""
    rng = random.Random(seed)
    Ss, w, _ = feasible_dist(p, n_sites, n_target)
    return [math.fsum(h[i] for i in rng.sample(range(n_sites), n_sites - S)) / n_target
            for S in rng.choices(Ss, weights=w, k=n)]


# ---------------------------------------------------------------- build
def half_last_digit(decimals):
    return 0.5 * 10.0 ** (-decimals)


def level_entries(p):
    mu, var, p_feas, _, _ = marginal_moments(p, N_SITES, N_TARGET, S1, S2)
    rows = []
    for metric, value, decimals in OBSERVED:
        a = value + half_last_digit(decimals)
        rows.append(dict(metric=metric, paper_value=value, decimals=decimals,
                         threshold_a=a,
                         difference_paper_minus_mu=value - mu,
                         cantelli_upper_bound=cantelli_upper_bound(mu, var, a)))
    logs = [log_binom(k, N_SITES, p) for k in range(N_TARGET, N_SITES + 1)]
    m = max(logs)
    log10_supply = min(0., (m + math.log(math.fsum(math.exp(x-m) for x in logs))) / math.log(10))
    return dict(loading_fraction=p, log10_supply=log10_supply, expected_supply=N_SITES * p,
                feasible_supply_probability=p_feas or None, expected_L_mu=mu,
                variance_L=var, sd_L=math.sqrt(var), cantelli=rows)


def monte_carlo_runs():
    out = {}
    for p, seed in SIM_SEEDS:
        vals = simulate(p, seed)
        mean = math.fsum(vals) / len(vals)
        var = math.fsum((x - mean) ** 2 for x in vals) / (len(vals) - 1)
        mu, v, _, _, _ = marginal_moments(p, N_SITES, N_TARGET, S1, S2)
        out["%.2f" % p] = dict(seed=seed, n=len(vals), sample_mean=mean,
                               sample_var=var, analytic_mu=mu, analytic_var=v)
    return out


def build():
    levels = [level_entries(p) for p in P_LEVELS]
    return dict(
        paper=PAPER, paper_reproduced=False,
        primary_metric=(
            "per-instance one-to-one assignment lower bound L on Euclidean mean "
            "and max displacement for a fixed concentric 101x101 target inside a "
            "127x127 array under independent Bernoulli(p) loading; L sums a "
            "position-only potential h=min(i+1,j+1,101-i,101-j) over initially "
            "empty target cells divided by 10201"),
        baseline=(
            "Fig.3 observed values from FAST_LOADING_COMPARISON.md: avg GNN "
            "0.5120 / Hungarian 0.5112; max GNN 1.93 / Hungarian 1.82; 1024 "
            "instances; author loading fractions and target spacing unstated"),
        model=(
            "concentric same-lattice 127^2 -> 101^2; each site loaded "
            "independently with probability p; only fixed global potential h "
            "(no empty balls, nearest-neighbour, circles or truncation); "
            "supply-conditioned on S>=10201; displacement in lattice units"),
        assumptions=[
            "independent Bernoulli loading with rate p (50-80% per FAST_LOADING_COMPARISON.md)",
            "target is the concentric 101x101 square on the same square lattice",
            "a match cannot reuse an atom: total displacement >= sum h over empty target cells",
            "h is position-only and equals the Euclidean distance to outside the target square",
            "analytic moments use the truncated binomial on S>=10201 with a normalized logpmf",
            "author actual loading, screening and target spacing UNKNOWN; conditional diagnostic only",
        ],
        selection=(
            "no result selection; eight analytic loading levels plus Monte Carlo "
            "at 50% and 80% (1024 each, fixed seeds); no resampling, no network"),
        geometry=dict(initial_side=INIT_SIDE, target_side=TARGET_SIDE,
                      n_sites=N_SITES, n_target=N_TARGET,
                      ring_sites=RING_SITES, n_instances=N_INSTANCES),
        potential=dict(sum_h=S1, sum_h2=S2, mean_target_h=S1 / N_TARGET,
                       population_mean_h=S1 / N_SITES,
                       population_variance_h=S2 / N_SITES - (S1 / N_SITES) ** 2,
                       identity="sum h == sum_{k=1,3,..,101} k^2"),
        levels=levels, monte_carlo=monte_carlo_runs(),
        observed={name: value for name, value, _ in OBSERVED},
        limit="Conditional batch tail bounds only. Unknown geometry, selection and distance units prevent attribution to an algorithm.",
        meta=dict(schema_version=1, language="zh", impl_note=(
            "Python 3 standard library only; no scipy, no network, no training")))


def csv_rows(levels):
    rows = []
    for lv in levels:
        for r in lv["cantelli"]:
            rows.append(dict(
                loading_fraction=lv["loading_fraction"], metric=r["metric"],
                paper_value=r["paper_value"], threshold_a=r["threshold_a"],
                log10_supply=lv["log10_supply"], lower_bound_mu=lv["expected_L_mu"],
                difference_paper_minus_mu=r["difference_paper_minus_mu"],
                cantelli_upper_bound=r["cantelli_upper_bound"],
                feasible_supply_probability=lv["feasible_supply_probability"],
                note="conditional diagnostic; author loading and target spacing unknown"))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", required=True, help="输出目录/metrics.json")
    args = ap.parse_args(argv)
    data = build()
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2,
                              allow_nan=False) + "\n", encoding="utf-8")
    with out.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        rows = csv_rows(data["levels"])
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return data


if __name__ == "__main__":
    main()
