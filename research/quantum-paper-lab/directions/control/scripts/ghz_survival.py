"""Murao et al., quant-ph/9712045v1. GHZ-diagonal populations and actual yields."""
import argparse
import csv
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import sys
import tarfile

import numpy as np

import murao_multiparticle_purification as old

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent/'qec/scripts'))
import dejmps

BASE = old.BASE.parent/'ghz-survival-20261226'
TARGET = 1-1e-7
A = ['0.5395','0.4073','0.313','0.245','0.20']
B = [.5, 5/12, 3/8, 17/48, 11/32]


def original(source):
    if hashlib.sha256(source.read_bytes()).hexdigest() != '290a7805fecd6e45ff9293452625800d862ee29304a6d23fa5ce921c2a9854cb':
        raise ValueError('source hash')
    with tarfile.open(source) as tf:
        raw = tf.extractfile('eff-werner.eps').read().decode('latin1')
    x0, dx, y0, dy = map(float,raw.split('% Scaling calculations\n')[1].split()[:4])
    def points(marker):
        p = np.array(re.findall(r'^(\.\d+) (\.\d+) '+marker, raw, re.M), float)
        return (p-[x0,y0])/[dx,dy]
    dots, rings = points('Mdot'), points('0 0 2.5 2.5 Mabsadd')
    assert len(dots)==20 and np.array_equal(dots[:,0], rings[:,0])
    return np.column_stack((dots[:,0],rings[:,1],dots[:,1]))


def werner(n, f, omit_minus=False):
    w = np.full((2,2**(n-1)), (1-f)/(2**n-1-int(omit_minus)))
    w[0,0] = f
    if omit_minus:
        w[1,0] = 0
    return w


@lru_cache(None)
def xor_indices(m):
    r = np.arange(m)
    return r[:,None]^r


def step(w, op):
    if op==1:
        # Match phase signs, then XOR the two bit patterns.
        out = np.einsum('si,sji->sj', w, w[:,xor_indices(w.shape[1])])
    elif op==2:
        # Match patterns, XOR phase signs.
        a, b = w
        out = np.array([a*a+b*b, 2*a*b])
    else:
        raise ValueError(op)
    prob = out.sum()
    return out/prob, float(prob)


def direct(w, ops=(1,2), limit=100):
    prob = 1.
    for j in range(limit+1):
        if w[0,0] >= TARGET:
            return prob, j, float(w[0,0])
        if j < limit:
            w, p = step(w, ops[j % len(ops)])
            prob *= p
    return 0., None, float(w[0,0])


def indirect(n, f, bennett=False, final=False):
    fr = old.reduced_fidelity(n,f)
    if fr<=.5:
        return 0., None, None
    for j, (w, _, fraction) in enumerate(dejmps.trajectory(fr, 200, bennett=bennett)):
        # Bennett targets the singlet, Deutsch targets Phi+.
        good = w[1] if bennett else w[0]
        if final:
            # Identical independent Bell resources: all bit labels zero
            # and even number of phase flips. Reorder for the singlet.
            bad_phase = w[2] if bennett else w[3]
            good = ((good+bad_phase)**(n-1)+(good-bad_phase)**(n-1))/2
        if good>=TARGET:
            return float(fraction*2**j/(n-1)),j,float(good)
    return 0., None, None


def transition(n, limit=100):
    lo, hi = 2.**-n, 1.
    for _ in range(42):
        mid = (lo+hi)/2
        if direct(werner(n,mid),limit=limit)[1] is not None:
            hi = mid
        else:
            lo = mid
    return hi


def density(w):
    n = w.size
    unit = np.eye(n)[:n//2]
    basis = np.vstack([unit+unit[:,::-1], unit-unit[:,::-1]])/np.sqrt(2)
    return (basis.T*w.ravel())@basis


def reduce_pair(rho, n):
    # Explicit X projections on N-2 particles, including the Z feed-forward.
    m = 2**(n-2)
    out = np.zeros((4,4))
    for j,h in enumerate(old.hadamard_kron(n-2)):
        k = np.kron(np.eye(4), h)
        if j.bit_count()%2:
            k[2:] *= -1
        out += k @ rho @ k.T
    return out


def cases(n,f):
    row = dict(n=n,f=f)
    for name, val in [('direct',direct(werner(n,f))),('pair',indirect(n,f)),
                      ('fused',indirect(n,f,final=True)),('bennett',indirect(n,f,True))]:
        eff, j, attained = val
        row.update({name:eff,name+'_J':j,name+'_F':attained,name+'_yield':eff/2**j if j is not None else 0.})
    row['gap'] = row['direct']-row['pair']
    # Large-pool CNOT expectations per delivered state. For two-body
    # purification, use the post-fusion target, not only the marginal.
    w = werner(n,f)
    direct_cost = pair_cost = 0.
    if row['direct_J'] is not None:
        for j in range(row['direct_J']):
            w,p = step(w,1+j%2)
            direct_cost = (2*direct_cost+n)/p
        row['direct_cnot'] = direct_cost
    else:
        row['direct_cnot'] = None
    if row['fused_J'] is not None:
        for j,(_,p,_) in enumerate(dejmps.trajectory(old.reduced_fidelity(n,f),row['fused_J'])):
            if j:
                pair_cost = (2*pair_cost+2)/p
        row['fused_cnot'] = float((n-1)*pair_cost+n-2)
    else:
        row['fused_cnot'] = None
    return row

def table(n):
    val = A[n-2]
    x, unit = float(val), 10.**-len(val.split('.')[1])
    thresholds = [transition(n,limit) for limit in (50,100,200)]
    low = direct(werner(n,x-unit))
    high = direct(werner(n,x))
    # Do the X measurements on the density matrix rather than using the
    # closed formula for the two-particle route.
    from scipy.optimize import brentq
    def bound(no_pair):
        return brentq(lambda f:old.fidelity_plus(reduce_pair(density(werner(n,f,no_pair)),n),2)-.5,0,1)
    p2 = 2.**(1-n)
    out = dict(n=n, paper_A=val, fine=thresholds[-1], diff=thresholds[-1]-x,
               original_2sig=format(thresholds[-1],'.2g')==format(x,'.2g'),
               limit50=thresholds[0], limit100=thresholds[1], predecessor=x-unit,
               previous_J=low[1], paper_J=high[1], paper_B=B[n-2], measured_B=bound(False),
               no_pair_indirect=bound(True), no_pair_direct=p2)
    for tag, f in [('lower',p2-1e-4),('equal',p2),('upper',p2+1e-4)]:
        w = werner(n,f,True)
        out['p2_'+tag] = step(w,2)[0][0,0]-f
    return out


def verify():
    rng = np.random.default_rng(9712045)
    errors, pure, pairing = [], [], []
    for n in range(2,7):
        for _ in range(4):
            w = rng.dirichlet(np.ones(2**n)).reshape(2,-1)
            state = density(w)
            for j in range(6):
                w,p = step(w,1+j%2)
                state,q = (old.step_p1 if j%2==0 else old.step_p2)(state,n)
                errors += [abs(p-q), np.max(abs(density(w)-state))]
        for f in (.3,.5,.7,.9):
            w = np.zeros((2,2**(n-1)))
            w[:,0] = f,1-f
            updated,_ = old.step_p1(density(w),n)
            pairing.append(abs(old.fidelity_plus(updated,n)-f*f/(f*f+(1-f)**2)))
        for a in (.1,.3,.5,.7):
            psi = np.zeros(2**n)
            psi[0],psi[-1] = a,np.sqrt(1-a*a)
            rho = np.outer(psi,psi)
            bell = np.array([a,0.,0.,psi[-1]])
            pair = np.outer(bell,bell)
            full = reduced = 1.
            for j in range(1,21):
                rho,p = old.step_p1(rho,n)
                pair,q = dejmps.purify(pair,pair)
                full *= p
                reduced *= q
                f, g = old.fidelity_plus(rho,n), dejmps.populations(pair)[0]
                errors += [abs(f-g),abs(p-q)]
                if min(f,g)>=TARGET:
                    break
            else:
                raise RuntimeError('pure state did not reach target')
            pure.append(dict(n=n,a=a,J=j,direct=full,pair=reduced/(n-1),ratio=(n-1)*full/reduced))
    return pure,dict(density_max=float(max(errors)),pairing_max=float(max(pairing)),
                     ratio_max=float(max(abs(r['ratio']-(r['n']-1)) for r in pure)))


def save(path, rows):
    with path.open('w',newline='') as fp:
        wr = csv.DictWriter(fp,fieldnames=list(rows[0]),lineterminator='\n')
        wr.writeheader()
        wr.writerows(rows)


def run(output,source=None,plot=False):
    from scipy.optimize import brentq
    output.parent.mkdir(parents=True, exist_ok=True)
    if source:
        ref = original(source)
        np.savetxt(output.with_name('vertices.csv'),ref,delimiter=',',header='f,direct,indirect',comments='')
    else:
        ref = np.loadtxt(BASE/'vertices.csv',delimiter=',',skiprows=1)
    previous = np.loadtxt(old.BASE/'fig2_reference.csv',delimiter=',',skiprows=1)
    old_errors = [max(abs(old.efficiency(f, direct)-values[int(not direct)]) for f,*values in previous)
                  for direct in (True,False)]
    pure, checks = verify()
    thresholds = [table(n) for n in range(2,7)]
    rows, curves, checks_by_size = [], [], []
    for n in range(3,7):
        mesh = [cases(n,f) for f in ref[:,0]]
        near = [cases(n,B[n-2]+delta) for delta in (1e-5,1e-4,.001,.01,.03)]
        for r in mesh+near:
            r['group'] = 'threshold' if r in near else 'figure_grid'
        rows.extend(mesh+near)
        checks_by_size.append(dict(n=n, grid_wins=sum(r['gap']>0 for r in mesh),
            min_grid_gap=min(r['gap'] for r in mesh),min_near_gap=min(r['gap'] for r in near),
            cnot_lower=sum(r['direct_cnot'] is not None and r['fused_cnot'] is not None
                           and r['direct_cnot']<r['fused_cnot'] for r in mesh),
            cnot_comparable=sum(r['direct_cnot'] is not None and r['fused_cnot'] is not None for r in mesh),
            wins_after_cost=sum(r['direct_yield']>r['pair_yield'] for r in mesh),
            wins_after_fusion_cost=sum(r['direct_yield']>r['fused_yield'] for r in mesh)))
        if n==3:
            for r,(_,d,b) in zip(mesh,ref):
                curves.append(dict(**r,paper_direct=d,paper_pair=b,direct_error=r['direct']-d,
                    pair_error=r['pair']-b,caption_p1=direct(werner(3,r['f']),(1,))[0]))
    roots = [brentq(lambda f:cases(3,f)['gap'],a,b) for a,b in [(.42,.45),(.5,.54)]]
    for f in (.5,.51,.52,.521,.9,*roots):
        rows.append(dict(**cases(3,f),group='diagnostic'))
    diffs = np.array([r['gap'] for r in rows if r['group']=='figure_grid']).reshape(4,-1)
    # Test the effect of a small nonzero pairing component under P2.
    w = werner(3,.8,True)
    w[0,0] -= 1e-6
    w[1,0] = 1e-6
    for _ in range(26):
        w,_ = step(w,2)
    metrics = dict(checks=checks, table=thresholds, sizes=checks_by_size,
        tiny_pair_after26=w[:,0].tolist(), legacy_errors=old_errors, local_crossings=roots,
        min_gap_increase=float(np.min(np.diff(diffs,axis=0))),
        low_max_gap=max(abs(r['gap']) for r in curves if r['f']<=.5),
        high_min_gap=min(r['gap'] for r in curves if r['f']>.5),
        high_min_gap_paper=min(r['paper_direct']-r['paper_pair'] for r in curves if r['f']>.5),
        tracks={})
    for name, key in [('direct','paper_direct'),('caption_p1','paper_direct'),('pair','paper_pair'),
                      ('fused','paper_pair'),('bennett','paper_pair')]:
        err = np.array([r[name]-r[key] for r in curves])
        metrics['tracks'][name] = dict(max_error=float(max(abs(err))),within=int(sum(abs(err)<=.01)),
                                       worst_f=curves[int(np.argmax(abs(err)))]['f'])
    for key, data in [('curves',curves),('sizes',rows),('pure',pure),('thresholds',thresholds)]:
        save(output.with_name(key+'.csv'),data)
    output.write_text(json.dumps(metrics,indent=2,allow_nan=False)+'\n')
    if plot:
        draw(output.with_name('comparison.png'),curves,rows,thresholds)
    return metrics

def draw(dest, curves, rows, table_rows):
    import matplotlib.pyplot as plt
    fig, panels = plt.subplots(2,2,figsize=(10.8,7),layout='constrained')
    blue, red = '#145982','#bc441c'
    def values(rs, key):
        return np.array([r[key] for r in rs])
    x = values(curves,'f')
    for name, ref, c, label in [('direct','paper_direct',blue,'Direct'),
                                ('pair','paper_pair',red,'Via pairs')]:
        panels[0,0].plot(x, values(curves,name),color=c,label=label)
        panels[0,0].scatter(x,values(curves,ref),s=24,edgecolors=c,facecolors='none')
    panels[0,0].set(title='Fig. 2    Normalized efficiency (N = 3)',xlabel='Initial fidelity')
    ax = panels[0,1]
    t = np.linspace(.4073,.56,160)
    ax.axhline(0,color='#585c62',lw=.9)
    ax.plot(t,[cases(3,f)['gap'] for f in t],color=blue,label='Recomputed')
    ax.scatter(x[:6],(values(curves,'paper_direct')-values(curves,'paper_pair'))[:6],
               s=20,color=red,label='Figure markers')
    ax.set(title='Direct minus pair route (N = 3)',xlabel='Initial fidelity')
    ax = panels[1,0]
    n = np.arange(2,7)
    ax.plot(n,values(table_rows,'fine'),color=blue,label='Direct boundary')
    ax.scatter(n,values(table_rows,'paper_A').astype(float),facecolors='none',edgecolors=blue,
               label='Table I A')
    ax.plot(n,values(table_rows,'measured_B'),'.-',color=red,label='Via pairs')
    ax.set(title='Thresholds for Werner-type inputs',xlabel='Number of particles',xticks=n)
    ax = panels[1,1]
    for i,c in enumerate([blue,red,'#078470','#8c5a98'],3):
        subset = [r for r in rows if r['group']=='figure_grid' and r['n']==i]
        ax.plot(x,values(subset,'gap'),color=c,label='N = '+str(i))
    ax.set(title='Normalized advantage by size',xlabel='Initial fidelity')
    for ax in panels.flat:
        ax.grid(alpha=.15)
        ax.legend(frameon=False,fontsize=8)
        ax.spines[['right','top']].set_visible(False)
    fig.savefig(dest,dpi=145)
    plt.close(fig)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--source', type=Path)
    ap.add_argument('--output', type=Path, default=BASE/'metrics.json')
    ap.add_argument('--plot', action='store_true')
    args = ap.parse_args()
    run(args.output, args.source, args.plot)
