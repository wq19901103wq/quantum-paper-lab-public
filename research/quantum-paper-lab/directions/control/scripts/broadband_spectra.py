"""van Loock 等，宽带传态图 5–7 的双侧截止与频率标尺。"""
import argparse
import csv
import json
import math
from fractions import Fraction as Q
from itertools import combinations, product
from pathlib import Path

import broadband_cavity as cavity
import broadband_network as relay

PUMPS = tuple(map(Q, (".1", ".2", ".4", ".6", "1")))
PAPER = {5: tuple(map(Q, ("5.8", "8.6", "12.4", "15.2", "19.6"))),
         6: tuple(map(Q, ("1.2", "2.6", "4.2", "5.2", "6.8")))}
PEAK = {5: (.6, .69, .84, .94, 1.), 6: (.52, .57, .74, .89, 1.)}
CUT, TOL = Q(".51"), Q(".05")


def formula(fig, e, w):
    """给出式 (65)、(71)、(78) 的保真度，分数输入时保留精确结果。"""
    d = 1+e*e+w*w
    if fig == 5:
        return Q(1, 2)+e/d
    if fig == 6:
        return Q(1, 2)+2*(e/d)**2
    if fig == 7:
        return 1/(1+Q(100, 97)-Q(18, 5)*e/(d+2*e))
    raise ValueError(fig)


def optical(fig, e, w):
    """由腔场或四模中继网络计算保真度，另查方差和中继增益。"""
    a, b = (1+e)**2+w*w, (1-e)**2+w*w
    if fig == 6:
        gain, x, p, f = relay.network(e, w)
        ref = 2*a*b/(a*a+b*b)
        return f, max(abs(x-ref), abs(p-ref)), abs(gain-(a*a-b*b)/(a*a+b*b))
    beta, eta2 = (.9, .97) if fig == 7 else (1., 1.)
    v, f = cavity.variance_fidelity(e, w, beta, eta2)
    return f, abs(v-2*(1/eta2-4*e*beta/a)), 0.


def source_checks():
    """在原图的全部横坐标处按半个源图线宽检查谱与理想经典参照。"""
    counts, errors = {}, [0., 0., 0.]
    for row in cavity.load_reference():
        fig, e = int(row["figure"]), float(row["epsilon"])
        w = 12*(float(row["x"])-cavity.X0)/(cavity.X1-cavity.X0)-6
        target = .4+(float(row["y"])-cavity.Y0)*cavity.YSCALE
        model = 5 if not e else fig
        f, dv, dg = optical(model, e, w)
        errors = list(map(max, errors, (abs(f-formula(model, e, w)), dv, dg)))
        group = counts.setdefault(f"{fig}_{'quantum' if e else 'classical'}", [0, 0])
        group[0] += int(abs(f-target) <= float(row["linewidth"])*cavity.YSCALE/2)
        group[1] += 1
    if max(errors[:2]) > 1e-9 or errors[2] > 1e-6:
        raise ArithmeticError(errors)
    return dict(counts=counts, fidelity_error=errors[0], noise_error=errors[1], gain_error=errors[2])


def boundary(fig, pump, sign):
    """在正频或负频单独二分，保留最后一对带内、带外频率。"""
    e = float(pump)
    def inside(r):
        return optical(fig, e, sign*r)[0] >= .51
    lo, hi = 0., 16.
    if not inside(lo) or inside(hi):
        raise ArithmeticError("no crossing")
    for _ in range(45):
        mid = (lo+hi)/2
        if inside(mid):
            lo = mid
        else:
            hi = mid
    return sign*lo, sign*hi


def edges(fig, i):
    """从两侧求宽度，在更靠近和更远离原点的位置核对阈值方向。"""
    e = PUMPS[i]
    if fig == 7:
        r2 = Q(18, 5)*e/(1+Q(100, 97)-1/CUT)-(1+e)**2
    else:
        r2 = (100 if fig == 5 else math.sqrt(200))*e-1-e*e
    root = math.sqrt(r2)
    out = dict(figure=fig, pump=float(e), analytic=2*root)
    for sign, label in ((-1, "left"), (1, "right")):
        a, b = boundary(fig, e, sign)
        w = (a+b)/2
        out[label] = w
        out[label+"_error"] = w-sign*root
        near, far = [formula(fig, e, Q(w)+sign*h) for h in (Q("-1e-9"), Q("1e-9"))]
        if abs(w-sign*root) >= 1e-9 or not near > CUT > far:
            raise ArithmeticError((fig, i, sign))
        out[label+"_inside_margin"] = float(near-CUT)
        out[label+"_outside_margin"] = float(CUT-far)
    width = out["right"]-out["left"]
    out["width"] = width
    if fig != 7:
        p = PAPER[fig][i]
        out.update(printed=float(p), delta=width-float(p), missed_fraction=1-float(p)/width)
        for label, step in (("printed", 0), ("plus_01", Q(".01")), ("upper_half", TOL/2)):
            excess = formula(fig, e, p/2+step)-CUT
            out[label+"_excess"] = str(excess)
            out[label+"_fidelity"] = float(CUT+excess)
    return out


def invariant():
    """以有理数消去两图的共同频率倍率、泵浦倍率和各图的固定阈值。"""
    cases = []
    for e, a, b in zip(PUMPS, PAPER[5], PAPER[6], strict=True):
        center, slope = (a*a-b*b)/e, 2*(a+b)/e
        cases.append(dict(pump=e, center=center, slope=slope,
                          low=center-slope*TOL, high=center+slope*TOL))
    conflicts, bounds = [], []
    for i, j in combinations(cases, 2):
        need = abs(i["center"]-j["center"])/(i["slope"]+j["slope"])
        bounds.append((need, i["pump"], j["pump"]))
        if need > TOL:
            conflicts.append((i["pump"], j["pump"]))
    t, a, b = max(bounds)
    return dict(intervals=cases, conflicts=conflicts, tight_pair=[a,b], minimum=t)


def polynomials(t):
    """消去共同频率倍率，返回所有要求非负的二次式及其对应的两条谱。"""
    rows = []
    for fig in (5, 6):
        for i, e in enumerate(PUMPS):
            g = (2*e, 0, -1-e*e) if fig == 5 else (0, 2*e, -1-e*e)
            rows.append((f"fig{fig}_e{float(e):.1f}", PAPER[fig][i], g))
    # Scale each polynomial by a positive integer to speed up rational subdivision.
    polys = []
    for (na, a, ga), (nb, b, gb) in product(rows, repeat=2):
        if na != nb:
            coefs = [(b+t)**2*u-(a-t)**2*v for u, v in zip(ga, gb)]
            den = math.lcm(*(x.denominator for x in coefs))
            polys.append((na, nb, *(int(x*den) for x in coefs)))
    return rows, polys


def feasible(t):
    """严格覆盖所有阈值。返回一个共同解，或给出逐区间排除它的多项式。"""
    rows, polys = polynomials(t)
    limit = min(2*e/(1+e*e) for e in PUMPS)
    pending, excluded = [(Q(0), limit)], []
    while pending:
        l, r = pending.pop()
        m = (l+r)/2
        if m.denominator.bit_length() > 96:
            raise ArithmeticError("undecided interval")
        candidate = True
        for a, b, c0, c1, c2 in polys:
            if c0 + m*(c1+c2*m) >= 0:
                continue
            candidate = False
            # Bernstein coefficients on [l,r]. Negativity throughout is sufficient.
            if max(c0+l*(c1+c2*l), c0+c1*m+c2*l*r, c0+r*(c1+c2*r)) < 0:
                excluded.append(dict(left=l, right=r, lower=a, upper=b))
                break
        else:
            if not candidate:
                pending.extend([(l,m), (m,r)])
                continue
            lows, highs = [], []
            for _, p, (a,b,c) in rows:
                h = 4*(a+b*m+c*m*m)/(m*m)
                lows.append((p-t)**2/h)
                highs.append((p+t)**2/h)
            scale2 = (max(lows)+min(highs))/2
            if not 0 < max(lows) <= scale2 <= min(highs):
                raise ArithmeticError("inconsistent scale")
            return dict(q=m, scale2=scale2, threshold=float((1+m*m)/2), scale=math.sqrt(scale2))
    return dict(excluded=sorted(excluded, key=lambda z: z["left"]))


def minimax():
    """二分共同误差上限，下端须有全域排除记录，上端须有可行点。"""
    lo, hi = Q(0), Q(1,4)
    for _ in range(20):
        m = (lo+hi)/2
        if "q" in feasible(m):
            hi = m
        else:
            lo = m
    lower, upper = feasible(lo), feasible(hi)
    if "excluded" not in lower or "q" not in upper:
        raise ArithmeticError("no certificate")
    return dict(low=lo, high=hi, low_float=float(lo), high_float=float(hi),
                exclusions=lower["excluded"], solution=upper)


def three_width_check():
    """只用三条谱的宽度比求误差下界，独立于全域区间划分。"""
    def bounds(q):
        a = .8-1.16*q*q
        r, v = math.sqrt((.2-1.01*q*q)/a), math.sqrt(2*q*(1-q)/a)
        return (12.4*r-5.8)/(1+r), (12.4*v-6.8)/(1+v)

    lo, hi = 0., 20/101
    for _ in range(54):
        x = (lo+hi)/2
        u, v = bounds(x)
        if u > v:
            lo = x
        else:
            hi = x
    q = Q(str(x))
    step = Q("1e-11")
    t = (Q(str(min(u, v)))//step)*step
    # Below q the first ratio is larger, above q the second is larger.
    a = Q(".8")-Q("1.16")*q*q
    for b, p in ((Q(".2")-Q("1.01")*q*q, Q("5.8")), (2*q*(1-q), Q("6.8"))):
        if (Q("12.4")-t)**2*b <= (p+t)**2*a:
            raise ArithmeticError("unverified lower bound")
    radius = t+step
    scale2 = (Q("12.4")-radius)**2*q*q/(4*a)
    deltas = []
    for fig in (5, 6):
        for e, p in zip(PUMPS, PAPER[fig], strict=True):
            squared = 4*scale2*(2*e/q**(7-fig)-1-e*e)
            if not (p-radius)**2 <= squared <= (p+radius)**2:
                raise ArithmeticError("upper bound fails")
            deltas.append(math.sqrt(squared)-float(p))
    return dict(lower=t, upper=radius, q=q, scale2=scale2, threshold=float((1+q*q)/2),
                scale=math.sqrt(scale2), residuals=deltas)


def plot(data, path):
    """对比正文带宽与连续解，标出每档泵浦允许的平方差范围。"""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (left, right) = plt.subplots(1, 2, figsize=(10.6, 4.3), layout="constrained")
    navy, blue, rust = "#172F46", "#087C80", "#BC471B"
    y = list(range(5))
    for ax in (left, right):
        ax.set_yticks(y, [f"{float(e):.1f}" for e in PUMPS])
        ax.set_ylim(4.65, -.65)
        ax.tick_params(length=0, pad=7, labelcolor=navy)
        ax.spines[:].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis="x", color="#E0E6EC")
        ax.set_ylabel(r"Pump $\epsilon$", color=navy)
    left.axvspan(0, .05, color="#D9EBDF")
    left.axvline(.05, color="#4A7857", ls="--", lw=1)
    left.set_xlim(0, .22)
    left.set_xticks([0, .05, .10, .15, .20])
    for j, (color, symbol, label) in enumerate(((navy, "o", "Fig. 5   Direct"), (blue, "D", "Fig. 6   Swapped"))):
        rows = data["spectra"][5*j:5*j+5]
        left.scatter([r["delta"] for r in rows], [i+.24*(j-.5) for i in y],
                     s=44, marker=symbol, color=color, label=label)
    left.set_title("A   Excess bandwidth", loc="left", color=navy, weight="bold", pad=35)
    left.legend(frameon=False, ncol=2, loc="lower left", bbox_to_anchor=(-.04, .98), fontsize=9)
    left.set_xlabel(r"Continuous $\Delta\omega$ minus reported $\Delta\omega$")
    for i, r in enumerate(data["paired"]["intervals"]):
        a, b = float(r["low"]), float(r["high"])
        color = rust if i == 0 else blue
        right.plot([a,b],[i,i], lw=3, marker="|", ms=10, mew=1.5, color=color)
        right.text((a+b)/2, i-.21, f"{a:g} – {b:g}", ha="center", color=color, fontsize=9)
    right.set_xlim(312, 348)
    right.set_title("B   No common value", loc="left", color=navy, weight="bold", pad=35)
    right.text(0, 1.04, "Each width may vary by ±0.05", transform=right.transAxes, color=navy, fontsize=10)
    right.set_xlabel(r"$(\Delta\omega_5^2 - \Delta\omega_6^2) / \epsilon$")
    fig.savefig(path, dpi=140)
    plt.close(fig)


def evaluate():
    """按 24 个原指标和 1,049 个绘图点比较，并单列频率标尺诊断。"""
    spectra = [edges(fig, i) for fig in (5, 6, 7) for i in range(5)]
    comparison = []
    def add(fig, e, metric, paper, v, tol):
        comparison.append(dict(figure=fig, pump=e, metric=metric, printed=paper,
                               calculated=v, delta=v-paper, tolerance=tol, passed=abs(v-paper)<=tol))
    for row in spectra[:10]:
        fig, e = row["figure"], row["pump"]
        i = PUMPS.index(Q(str(e)))
        tol = 1e-9 if e == 1 else (.05 if (fig,i)==(5,0) else .005)
        add(fig,e,"peak",PEAK[fig][i],optical(fig,e,0.)[0],tol)
        add(fig,e,"width",row["printed"],row["width"],float(TOL))
    v, f = cavity.variance_fidelity(.77, .56, .9, .97)
    for name in ("Vx", "Vp"):
        add(78,.77,name,.453,v,.0005)
    add(78,.77,"F",.815,f,.0005)
    add(62,None,"omega",.56,2*1.1*180/790,.005)
    return dict(comparison=comparison, spectra=spectra, source=source_checks(),
                paired=invariant(), calibrated=minimax(), three=three_width_check(),
                narrower=[spectra[i+5]["width"] < spectra[i]["width"] for i in range(5)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    path = parser.parse_args().output
    data = evaluate()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, default=str)+"\n", encoding="utf8")
    plot(data, path.with_name("comparison.png"))
    for name in ("comparison", "spectra"):
        with path.with_name(name+".csv").open("w", newline="", encoding="utf8") as f:
            writer = csv.DictWriter(f, data[name][0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(data[name])
