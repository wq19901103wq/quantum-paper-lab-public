#!/usr/bin/env python3
"""Portable stdlib reproduction of Lougovski 0903.0851v1; JSON stdout."""
import argparse
import json
import math

def variance(a):
    signs=((1,1,1,1),(1,-1,-1,1),(1,1,-1,-1),(1,-1,1,-1))
    return 1-sum((sum(x*s for x,s in zip(a,row))/2)**4 for row in signs)

def root(f,a,b):
    fa=f(a)
    for _ in range(65):
        c=(a+b)/2
        if fa*f(c)<=0: b=c
        else: a,fa=c,f(c)
    return (a+b)/2

def value(q,r,cut):
    p=1-q-r
    if p<=0: return None
    if cut=='separable':
        S=q/p
        f=lambda b:(1+S-3*b)*(1+b)**3-1/p
        bs=[]
        for lo,hi in [(0,S/4),(S/4,S/3)]:
            if abs(f(lo))<1e-13: bs.append(lo)
            if f(lo)*f(hi)<0: bs.append(root(f,lo,hi))
            if abs(f(hi))<1e-13: bs.append(hi)
        return min((variance([math.sqrt(max(0,(S-3*b)/S))]+[math.sqrt(b/S)]*3) for b in bs),default=None)
    d=q*q-4*p*r
    if d < -1e-13: return None
    w=(1-math.sqrt(max(0,d))/q)/2
    if cut=='2+2': return variance([math.sqrt(w/2)]*2+[math.sqrt((1-w)/2)]*2)
    return min(variance([math.sqrt(v)]+[math.sqrt((1-v)/3)]*3) for v in [w,1-w])

def curve(q,cut,n=160):
    end=((1-q)-math.sqrt(max(0,1-2*q)))/2 if q<=.5 else 1-q-1e-10
    if cut=='separable':
        t=root(lambda t:4*t/(1+t)**4-q,0,1/3)
        end=1-q-(1+t)**-4
    rows=[]
    for i in range(n+1):
        r=end*i/n
        v=value(q,r,cut)
        if v is not None: rows.append(dict(r=r,R=8*r*(1-q-r)/(3*q*q),delta=v))
    return rows

def hull(points):
    out=[]
    for c in points:
        while len(out)>1:
            a,b=out[-2:]
            if (b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0])>0: break
            out.pop()
        out.append(c)
    return out

def network(R=.5,T=1):
    r,t=math.sqrt(R),math.sqrt(1-R)
    a=[[r,t,0,0],[t,-r,0,0],[0,0,r,t],[0,0,t,-r]]
    a[0]=[math.sqrt(T)*x for x in a[0]]
    return [[c*x+d*y for x,y in zip(a[i],a[j])] for i,j,c,d in [(0,2,r,t),(0,2,t,-r),(1,3,r,t),(1,3,t,-r)]]

def detected(a,M):
    ps=[sum(x*y for x,y in zip(row,a))**2 for row in M]
    return 1-sum((p/sum(ps))**2 for p in ps)

def tests():
    for k,v in [(1,.75),(2,.5),(3,5/12),(4,0)]:
        assert abs(variance([1/math.sqrt(k)]*k+[0]*(4-k))-v)<1e-12
    err=0
    for q in [.02,.1,.4,.7,.9]:
        for row in curve(q,'2+2',20):
            r=row['r']; e=abs(row['delta']-(.5-2*r*(1-q-r)/q**2)); err=max(err,e)
            assert e<1e-10
        assert abs(value(q,0,'1+3')-5/12)<1e-12
    M=network(.55)
    for i in range(4):
        for j in range(4):
            assert abs(sum(M[i][k]*M[j][k] for k in range(4))-(i==j))<1e-12
    for q in [.02,.1,.2]:
        r=root(lambda r:8*r*(1-q-r)/(3*q*q)-.5,0,.1)
        assert abs(value(q,r,'1+3'))<1e-12
    return dict(passed=True,eq19_max_absolute_error=err)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--test',action='store_true')
    if parser.parse_args().test:
        print(json.dumps(tests())); return
    cuts=['separable','2+2','1+3']
    out=dict(paper='arXiv:0903.0851v1',parameters=dict(grid_intervals=160,bisections=65,seed=None),
        fig2=dict(bounds=[.75,.5,5/12],werner=[dict(v=i/100,delta=.75*(1-(i/100)**2)) for i in range(101)]),figures={},
        limitations=['No original figure digitization: tolerance 0.02 remains unverified.',
        'Ideal boundaries use published extremal families; not an independent proof of global optimality.',
        'Fig3 scalar convex envelope follows paper observation, not a physical varying-q mixed-state optimization.',
        'No random pure/mixed scatter reproduced.',
        'Figs10-12 only implement apparatus and diagnostic inputs, NOT optimized entanglement bounds.',
        '60% loss is assigned to internal arm 0 between stages; exact figure placement unverified.',
        'Loss uses conditional click probabilities, not independently normalized nonorthogonal projectors.',
        'Balanced-loss correction assumes threshold detectors and two-photon truncation.'])
    for fig,q,cut in [(3,.1,'separable'),(4,.1,'2+2'),(5,.1,'1+3'),(6,.4,'1+3'),(7,.7,'1+3'),(8,.9,'1+3')]:
        rows=curve(q,cut)
        out['figures'][str(fig)]=dict(q=q,partition=cut,pure_boundary_family=rows)
        if fig==3: out['figures']['3']['scalar_hull_vertices']=hull([(x['r'],x['delta']) for x in rows])
    out['figures']['9']=[dict(q=i/50,curves={cut:curve(i/50,cut) for cut in cuts}) for i in range(1,11)]
    for fig,R,T in [(10,.55,1),(11,.5,.6),(12,.55,.6)]:
        M=network(R,T)
        out['figures'][str(fig)]=dict(status='apparatus diagnostics only; boundary optimization incomplete',reflectance=R,internal_arm_power_transmission=T,matrix=M,
            diagnostic_curve=[dict(singleton_weight=i/100,delta=detected([math.sqrt(i/100)]+[math.sqrt((1-i/100)/3)]*3,M)) for i in range(101)])
    out['convergence']={cut:dict(shared_node_error=max(abs(a['delta']-b['delta']) for a,b in zip(curve(.1,cut,80),curve(.1,cut,160)[::2])),scope='evaluation consistency only, not global convergence') for cut in cuts}
    out['balanced_loss_correction']=[dict(q=.1,r=r,efficiency=T,c=1+(2-T)*r/.1) for r in [0,.001,.002,.004] for T in [1,.6,.1]]
    print(json.dumps(out,indent=2,allow_nan=False))

if __name__=='__main__': main()
