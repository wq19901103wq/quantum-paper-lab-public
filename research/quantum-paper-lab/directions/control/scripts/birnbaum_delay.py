"""Finite-delay regression, Birnbaum et al., quant-ph/0507065v1 Fig. 6."""
import argparse
import csv
import json
from pathlib import Path
import numpy as np
import qutip as qt
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import expm_multiply, spsolve

from birnbaum_blockade import operators, CORRECTED
from read_birnbaum_delay import HALF

REFERENCE = Path(__file__).resolve().parents[1]/'results/birnbaum-delay-20261216/reference.csv'


def system():
    n,m,e,z,y,v,a,b,ds = operators(4, (2,1))
    g,k,gamma,split,trap = CORRECTED
    beta = np.array([-.15,-.14,-.10,-.03,.06,.18])
    h = g*v + qt.qdiags(g*n - split*y + trap*e*beta[abs(m)], 0)
    h += 1j*k*np.sqrt(.21)*(b.dag()-b)
    jumps = [np.sqrt(2*k)*op for op in (a,b)] + [np.sqrt(2*gamma)*op for op in ds]
    parity = (m+z+e) % 2
    keep = np.flatnonzero((parity[:,None] == parity).ravel())
    return h, jumps, a, keep, z


def simulate():
    h, jumps, a, keep, z = system()
    full = qt.liouvillian(h, jumps).to('csr').data.as_scipy()
    liouv = full[keep][:,keep]
    diag = keep % (len(z)+1) == 0
    rhs = np.zeros(len(keep))
    rhs[0] = 1
    vec = np.zeros(full.shape[0], complex)
    vec[keep] = spsolve((liouv + csr_matrix(rhs[:,None]) @ csr_matrix(diag[None,:])).tocsc(),rhs)
    rho = vec.reshape(a.shape,order='F')
    mean = float((z@rho.diagonal()).real)
    check = dict(residual=float(abs(full@vec).max()),
                 trace_error=float(abs(rho.trace()-1)),
                 hermiticity=float(abs(rho-rho.conj().T).max()),
                 negativity=max(0.,-float(np.linalg.eigvalsh((rho+rho.conj().T)/2)[0])))
    if max(check.values()) > 1e-9 or mean <= 0:
        raise ArithmeticError(check)
    density = qt.Qobj(rho)
    conditional = (a*density*a.dag()).full().ravel(order='F')/mean
    # Hamiltonian is in MHz, time in microseconds. A z jump flips both parities.
    if np.count_nonzero(conditional) != np.count_nonzero(conditional[keep]):
        raise ArithmeticError('unexpected population in odd coherences')
    blocks = expm_multiply(2*np.pi*liouv, conditional[keep], start=0, stop=1, num=501)
    pop = blocks[:,diag]
    g2 = (pop@z)/mean
    check.update(conditional_trace=float(abs(pop.sum(axis=1)-1).max()),
                 imaginary=float(abs(g2.imag).max()),
                 factorial_error=float(abs(g2[0]-(z*(z-1))@rho.diagonal()/mean**2)))
    if max(check.values()) > 1e-8 or not np.isfinite(g2).all():
        raise ArithmeticError(check)
    # Independent full-space time integrator using QuTiP's operator ordering.
    idx = np.array([0, 1, 2, 10, 40, 90, 250, 500])
    corr = qt.correlation_3op_1t(h,density,idx*2*np.pi/500,jumps,a.dag(),a.dag()*a,a,
              options={'atol':1e-14, 'rtol':1e-11, 'nsteps':100000, 'method':'dop853'})
    check['qutip_max_error'] = float(abs(corr/mean**2-g2[idx]).max())
    if not check['qutip_max_error'] < 1e-5:
        raise ArithmeticError(check)
    return g2.real, mean, check


def crossing(g):
    for i,(lo,hi) in enumerate(zip(g,g[1:])):
        if lo < 1 <= hi:
            return 2*(i+float((1-lo)/(hi-lo)))
    raise ValueError('no rising crossing')


def run(output):
    with REFERENCE.open(encoding='utf8') as f:
        rows = list(csv.DictReader(f))
    if [int(r['ns']) for r in rows] != list(range(0,1001,2)):
        raise ValueError('incomplete reference')
    paper = np.array([float(r['g2']) for r in rows])
    sim, mean, check = simulate()
    err = sim-paper
    path = output.parent
    path.mkdir(parents=True, exist_ok=True)
    hits = np.array([float(r['ink_low']) <= g <= float(r['ink_high']) for r,g in zip(rows,sim)])
    with (path/'comparison.csv').open('w',newline='',encoding='utf8') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['ns','paper','computed','difference','within_halfwidth','inside_ink'])
        for i,g in enumerate(sim):
            w.writerow([2*i,paper[i],g,err[i],int(abs(err[i])<=HALF),int(hits[i])])
    data = dict(paper_reproduced=False, empty_cavity=.21, detuning=-1, n_z=mean,
                dimension=120, checks=check, points=len(paper), tolerance=HALF,
                within_halfwidth=int(sum(abs(err)<=HALF)),inside_ink=int(hits.sum()),
                max_abs=float(abs(err).max()), worst_ns=int(abs(err).argmax()*2),
                text_ns=80, figure_ns=crossing(paper), simulated_ns=crossing(sim),
                difference_ns=crossing(sim)-80, text_pass=abs(crossing(sim)-80)<=5)
    output.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n',encoding='utf8')
    print(data)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    run(parser.parse_args().output)
