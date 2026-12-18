"""BK98 奇猫态的位移特征函数与相干态矩阵元传播。"""
import argparse
import csv
import json
from math import cos, cosh, exp, fsum, pi, sinh, sqrt
from pathlib import Path

if __package__:
    from . import bk_projection as proj
else:
    import bk_projection as proj

H, LOSS, R = exp(-4.5), .01/.99, 1.15
S = exp(-2*R) + LOSS
B = 1 + 2*S
U = range(-360, 361)


def fidelity(s, n):
    # D(x+ip) 与 D(iξ) 相差积分轴旋转。合并两个高斯权重。
    step = 8/n
    axis = [j*step for j in range(-n, n+1)]
    weights = [exp(-(1+s)*x*x) for x in axis]
    c = [cos(3*sqrt(s)*x) for x in axis]
    d = [H*cosh(3*sqrt(s)*p) for p in axis]
    return step**2 / (pi*(1-H)**2) * fsum(
        wx*wp*(a-b)**2 for wx, a in zip(weights, c) for wp, b in zip(weights, d))


def surface(width, m=1.5, ratio=H, mass=1):
    # 两峰均值 (0,±m)，非对角项 (±im,0)，每轴方差 width/4。
    k = 2/width
    norm = mass*k/(pi*(1-ratio))
    def w(x, p):
        return norm*exp(-k*(x*x+p*p))*(
            exp(-k*m*m)*cosh(2*k*m*p) - ratio*exp(k*m*m)*cos(2*k*m*x))
    return w


def conditional():
    a, c = cosh(2*R), sinh(2*R)
    d = 1+a+2*LOSS
    t = H*exp(9/d)
    density = 2*exp(-4.5/d)*(1-t)/(pi*d*(1-H))
    return surface(a-c*c/d, 1.5*c/d, t), density


def column(w, u, n):
    a, c = 470/3, 276/5.6
    lo, hi = max(-2.8, (-235-u)/c), min(2.8, (235-u)/c)
    def y(p):
        x = (u+c*p)/a
        return 573.5-23*x-117*p/5.6-1174*w(x, p)
    ps = [lo+(hi-lo)*i/n for i in range(n+1)]
    ys = list(map(y, ps))
    values = [ys[0], ys[-1]]
    for i in range(1, n):
        if (ys[i]-ys[i-1])*(ys[i+1]-ys[i]) <= 0:
            sign = 1 if ys[i] <= ys[i-1] else -1
            values.append(proj.golden(y, ps[i-1], ps[i+1], sign))
    return min(values), max(values)


def run(output):
    archive = proj.read_archive()
    zero, density = conditional()
    result = dict(s=S, b=B, zero_density=density)
    checks = []
    for name, s, target in [('quantum', S, .6285), ('classical', 1+LOSS, .2487)]:
        f = fidelity(s, 160)
        exact = (1-(1+H*H-exp(-9*s/(1+s))-exp(-9/(1+s)))/(2*(1-H)**2))/(1+s)
        drift = abs(f-fidelity(s, 80))
        checks.extend([abs(f-target)<=5e-5, drift<=1e-7, abs(f-exact)<=1e-9])
        result[name] = dict(F=f, delta=f-target, drift=drift, analytic_error=abs(f-exact),
                            center=surface(1+2*s)(0, 0))
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.with_name('comparison.csv').open('w', newline='') as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow('case edge offset_px paper_y calc_y dy paper_to_calc_px calc_to_paper_px'.split())
        for name, w in [('input', surface(1)), ('quantum', surface(B)),
                        ('height', surface(B, mass=B)), ('coordinates', surface(1, 1.5/sqrt(B))),
                        ('zero', zero)]:
            panel = 'input' if name == 'input' else 'quantum'
            center = w(0, 0)
            delta = center + (.636 if panel == 'input' else .270)
            info = result.setdefault(name, {})
            info.update(center=center, center_delta=delta, integral=B if name=='height' else 1)
            coarse, fine = [[column(w, u, n) for u in U] for n in (128, 256)]
            change = max(abs(x-y) for a, b in zip(coarse, fine) for x, y in zip(a, b))
            info['change_px'] = change
            passed = [center < 0, abs(delta)<=.01, change<=1e-6]
            for j, edge in enumerate(('top', 'bottom')):
                paper = [row[:2] for row in archive[panel, edge]]
                calc = [(u, pair[j]) for u, pair in zip(U, fine)]
                ab, ba = proj.distances(paper, calc), proj.distances(calc, paper)
                info[edge] = [proj.stats(ab, paper), proj.stats(ba, calc)]
                passed.extend(t['passed'] for t in info[edge])
                for (u, y), (_, z), d, e in zip(paper, calc, ab, ba):
                    writer.writerow([name, edge, int(u), y, z, z-y, d, e])
            if name == panel:
                checks.extend(passed)
    result['paper_reproduced'] = all(checks)
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    run(parser.parse_args().output)
