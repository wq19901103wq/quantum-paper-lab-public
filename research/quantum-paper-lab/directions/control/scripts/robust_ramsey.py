"""Fig16 fixed 0.995 Ramsey comparison, standard library only."""
import argparse
import ast
import csv
import hashlib
import json
import math
from pathlib import Path
import struct
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NPZ = 'results/robust-qubit-20261102/curves.npz'
TOP = 'results/robust-response-20261215/figure16.csv'
THRESHOLD = .995
TOL = .767/(2*38.078)
BARS = ((102.617188,103.640625),(221.351562,222.375))
PAPER = [((a+b)/2-151.552)*10/26.5325 for a,b in BARS]
HALF = [(b-a)*5/26.5325 for a,b in BARS]


def read_npy(data, shape):
    if data[:6] != b'\x93NUMPY':
        raise ValueError('NPY magic')
    version = tuple(data[6:8])
    if version == (1,0):
        start, size = 10, struct.unpack_from('<H',data,8)[0]
    elif version in ((2,0),(3,0)):
        start, size = 12, struct.unpack_from('<I',data,8)[0]
    else:
        raise ValueError('NPY version')
    header = ast.literal_eval(data[start:start+size].decode('latin1'))
    if header != dict(descr='<f8',fortran_order=False,shape=shape):
        raise ValueError('NPY dtype, order or shape')
    payload = data[start+size:]
    if len(payload) != 8*math.prod(shape):
        raise ValueError('NPY length')
    values = struct.unpack('<'+'d'*math.prod(shape),payload)
    if not all(math.isfinite(v) for v in values):
        raise ValueError('nonfinite NPY')
    return values


def transfer(t):
    return 4*t*(1-t)


def inferred(c0,cz,tol=TOL):
    lo = sum(max(0,abs(v)-tol)**2 for v in (c0,cz))
    hi = min(1,sum((abs(v)+tol)**2 for v in (c0,cz)))
    if lo > hi:
        raise ValueError('box incompatible with SU(2)')
    return (transfer(1-c0*c0-cz*cz), min(transfer(lo),transfer(hi)),
            1. if lo <= .5 <= hi else max(transfer(lo),transfer(hi)))


def zero_region(x,y):
    if len(x)!=len(y) or len(x)<3 or any(a>=b for a,b in zip(x,x[1:])):
        raise ValueError('frequency grid')
    k = min(range(len(x)),key=lambda i:abs(x[i]))
    if abs(x[k])>1e-10 or y[k]<=THRESHOLD:
        return None
    left = right = k
    while left>0 and y[left-1]>THRESHOLD:
        left-=1
    while right+1<len(x) and y[right+1]>THRESHOLD:
        right+=1
    def cross(a,b):
        return x[a]+(THRESHOLD-y[a])*(x[b]-x[a])/(y[b]-y[a])
    return dict(grid_inside_mhz=[x[left],x[right]],
                brackets_mhz=[[x[left-1],x[left]] if left else None,
                              [x[right],x[right+1]] if right+1<len(x) else None],
                linear_mhz=[cross(left-1,left) if left else None,
                            cross(right,right+1) if right+1<len(x) else None])


def calculate(output):
    with zipfile.ZipFile(ROOT/NPZ) as z:
        x=read_npy(z.read('delta_mhz_60ns.npy'),(1201,))
        flat=read_npy(z.read('neural_coefficients.npy'),(1201,4))
    coeff=[flat[i:i+4] for i in range(0,len(flat),4)]
    grid_error=max(abs(v-(-50+i/12)) for i,v in enumerate(x))
    norm_error=max(abs(sum(v*v for v in c)-1) for c in coeff)
    if grid_error>1e-10 or norm_error>1e-10:
        raise ValueError('grid or normalization')
    y=[transfer(c[1]**2+c[2]**2) for c in coeff]
    identity_error=max(abs(p-4*(c[1]**2+c[2]**2)*(c[0]**2+c[3]**2)) for p,c in zip(y,coeff))
    dense=zero_region(x,y)
    endpoints=[dict(side=s,paper_mhz=p,local_mhz=v,delta_mhz=v-p,half_width_mhz=t,within=abs(v-p)<=t)
               for s,p,v,t in zip(('left','right'),PAPER,dense['linear_mhz'],HALF)]
    with (ROOT/TOP).open(newline='') as stream:
        rows=list(csv.DictReader(stream))
    expected=[(s,c,f) for s in ('3','4','5','neural') for c in ('c0','cz') for f in range(-50,51)]
    if [(r['scheme'],r['component'],int(r['MHz'])) for r in rows]!=expected:
        raise ValueError('upper panel order or coverage')
    table={(r['scheme'],r['component'],int(r['MHz'])):r for r in rows}
    cross_error=max(abs(float(table['neural',name,f]['computed'])-coeff[(f+50)*12][axis])
                    for name,axis in (('c0',0),('cz',3)) for f in range(-50,51))
    if cross_error>1e-12:
        raise ValueError('upper neural mismatch')
    csv_rows=[['dense','neural',f,c[0],c[3],'',p,'','','',''] for f,c,p in zip(x,coeff,y)]
    summaries={}
    for scheme in ('neural','3','4','5'):
        paper=[]; local=[]; lower=[]; upper=[]
        for f in range(-50,51):
            a,b=table[scheme,'c0',f],table[scheme,'cz',f]
            p,lo,hi=inferred(float(a['paper']),float(b['paper']))
            c0,cz=float(a['computed']),float(b['computed'])
            v=transfer(1-c0*c0-cz*cz)
            paper.append(p);local.append(v);lower.append(lo);upper.append(hi)
            csv_rows.append(['upper_inference',scheme,f,c0,cz,p,v,lo,hi,v-p,lo<=v<=hi])
        summaries[scheme]=dict(points=101,within=sum(lo<=v<=hi for lo,v,hi in zip(lower,local,upper)),
            mae=sum(abs(a-b) for a,b in zip(paper,local))/101,
            zero=dict(paper=paper[50],local=local[50],delta=local[50]-paper[50],bounds=[lower[50],upper[50]]),
            regions={name:zero_region(list(range(-50,51)),values) for name,values in
                     (('paper_central',paper),('local',local),('lower',lower),('upper',upper))})
    metrics=dict(paper='https://doi.org/10.1103/4zzl-qbsf',paper_reproduced=False,
        scope='Fig16 robust endpoints; upper panel indirect inference',threshold=THRESHOLD,
        pdf_sha256='c3e3bc681d994f445df1d45a91de917e28617e7e184ed99f2b4f5e7b135eac58',
        svg=dict(bars_pt=BARS,zero_pt=151.552,pt_per_10mhz=26.5325),
        sources_sha256={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in (NPZ,TOP)},
        grid=dict(points=1201,step_mhz=1/12,max_error=grid_error),normalization_max_error=norm_error,
        transfer_identity_max_error=identity_error,upper_neural_cross_max_error=cross_error,
        neural_zero_region=dense,endpoints=endpoints,both_endpoints_within=all(r['within'] for r in endpoints),
        upper_component_half_width=TOL,upper_inference=summaries)
    output=Path(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with (output.parent/'comparison.csv').open('w',newline='') as stream:
        w=csv.writer(stream,lineterminator='\n')
        w.writerow(['source','scheme','MHz','local_c0','local_cz','paper_inferred','local_max_p1','paper_lower','paper_upper','delta','within'])
        w.writerows(csv_rows)
    output.write_text(json.dumps(metrics,sort_keys=True,indent=2,allow_nan=False)+'\n')
    return metrics


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(calculate(args.output),sort_keys=True))


if __name__=='__main__':
    main()
