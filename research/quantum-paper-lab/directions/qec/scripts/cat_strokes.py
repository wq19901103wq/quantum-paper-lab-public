"""Integer-anchor rendering diagnostics for DSS Fig. 8 (standard library)."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

from cat_capacity import BASE, ARCHIVE, STROKES, read, sample_grid, polyline_distance
from cat_interpolation import pchip, distance, roots, evaluate

TOLERANCE = 2
SAMPLING_SHA = '5f168d8f7ef1240ec8686b470927a3e1b2eefd3df82c324d38398f1572f5e75c'
RULES = ('continuous','integer_linear','integer_pchip','detached','chordal')


def chordal(points):
    """Chord-length Hermite interpolation in both coordinates, without fitting."""
    steps = [math.dist(a,b) for a,b in zip(points,points[1:])]
    secants = [tuple((y-x)/h for x,y in zip(a,b))
               for a,b,h in zip(points,points[1:],steps)]
    tangent = [secants[0]]
    for i in range(1,len(points)-1):
        h0,h1=steps[i-1:i+1]
        tangent.append(tuple((h1*u+h0*v)/(h0+h1)
                             for u,v in zip(secants[i-1],secants[i])))
    tangent.append(secants[-1])
    return [tuple((x,h*u,3*(y-x)-h*(2*u+v),2*(x-y)+h*(u+v))
                  for x,y,u,v in zip(a,b,ta,tb))
            for a,b,h,ta,tb in zip(points,points[1:],steps,tangent,tangent[1:])]


def parametric_distance(point, curves):
    best = math.inf
    for cs in curves:
        offsets = [(c[0]-v,*c[1:]) for c,v in zip(cs,point)]
        polynomial = [0.0]*6
        for c in offsets:
            for i,a in enumerate(c):
                for j in range(1,4):
                    polynomial[i+j-1] += a*j*c[j]
        for t in [0,1]+roots(polynomial,1e-11):
            best=min(best,math.hypot(*(evaluate(c,t) for c in offsets)))
    return best


def anchors(p, integer=True):
    points = [(572+(f-.8095)*1461/.0055,
               601-(1+math.log10(r))*1744/5) for f, r in sample_grid(p)]
    return [tuple(round(v) for v in a) for a in points] if integer else points


def summarize(rows, field):
    ds = [r[field] for r in rows]
    return dict(count=len(ds), outside=sum(d > TOLERANCE for d in ds),
                max_distance_ps=max(ds, default=0))


def calculate():
    strokes = list(csv.DictReader(read(BASE/'strokes.csv', STROKES)))
    vertices = [r for r in csv.DictReader(read(BASE/'vertices.csv', ARCHIVE)) if r['figure']=='8']
    previous = {(r['method'],float(r['x']),float(r['y'])):float(r['curve_distance_ps'])
                for r in csv.DictReader(read(BASE/'sampling.csv', SAMPLING_SHA))}
    rows, checks, dashes, turns, grids = [], [], [], [], {}
    for p in range(1,8):
        name = f'cat_{p}'
        points = anchors(p)
        smooth = pchip(points)
        geometric = chordal(points)
        # A separate declared geometric hypothesis: straight placeholder segment,
        # positive-rate PCHIP independent of the artificial negative-rate value.
        positive_smooth = pchip(points[1:])
        observed = [r for r in strokes if r['method']==name]
        if p % 2:
            if len(observed)!=len(points):
                raise ValueError('solid anchor count changed')
            for i,(s,a,raw) in enumerate(zip(observed,points,anchors(p,False))):
                actual = (int(s['x']),int(s['y']))
                checks.append(dict(method=name,index=i,placeholder=i==0,
                                   observed=list(actual),predicted=list(a),
                                   integer_match=actual==a,raw_distance_ps=math.dist(actual,raw)))
        selected = [v for v in vertices if v['method']==name]
        if p % 2:
            # Source line numbers locate the first join independently of distance fitting.
            join_line = int(observed[1]['line'])
            before = [v for v in selected if int(v['line']) < join_line][-2:]
            after = [v for v in selected if int(v['line']) > join_line][:2]
            turns.append(dict(method=name,anchor=points[1],
                              before=[[float(v['x']),float(v['y'])] for v in before],
                              after=[[float(v['x']),float(v['y'])] for v in after]))
        if not p % 2:
            groups = {}
            for v in selected:
                groups.setdefault(v['line'],[]).append((float(v['x']),float(v['y'])))
            lengths = [math.dist(*pair) for pair in groups.values() if len(pair)==2]
            dashes.append(dict(method=name,complete_dashes=len(lengths),
                               incomplete_dashes=sum(len(v)!=2 for v in groups.values()),
                               median_length_ps=sorted(lengths)[len(lengths)//2],
                               min_length_ps=min(lengths),max_length_ps=max(lengths),
                               width_identifiable=False))
        grid = sample_grid(p)
        grids[name] = dict(first_positive_f=grid[1][0],first_positive_rate=grid[1][1],
                           first_integer_anchor=points[1],placeholder=points[0])
        for v in selected:
            x,y = float(v['x']),float(v['y'])
            d,_ = distance(x,y,smooth)
            dp,_ = distance(x,y,positive_smooth)
            row = dict(method=name,line=int(v['line']),x=x,y=y,
                       role='inference_solid' if p%2 else 'even_transfer',
                       first_segment=y>=anchors(p,False)[1][1],
                       continuous_distance_ps=previous[name,x,y],
                       integer_linear_distance_ps=polyline_distance(x,y,points),
                       integer_pchip_distance_ps=d,
                       detached_distance_ps=min(dp,polyline_distance(x,y,points[:2])),
                       chordal_distance_ps=parametric_distance((x,y),geometric),
                       tolerance_ps=TOLERANCE)
            for rule in RULES:
                row[rule+'_passed']=row[rule+'_distance_ps']<=TOLERANCE
            rows.append(row)
    if len(rows)!=1259:
        raise ValueError('expected 1259 coordinates')
    fields = RULES
    def stats(rs):
        return {f:summarize(rs,f+'_distance_ps') for f in fields}
    inputs = (BASE/'strokes.csv',BASE/'vertices.csv',BASE/'sampling.csv',Path(__file__),
              Path(__file__).with_name('cat_capacity.py'),Path(__file__).with_name('cat_interpolation.py'))
    result = dict(paper='quant-ph/9706061v3',figure=8,diagnostic_only=True,
                  tolerance_ps=TOLERANCE,training_steps=0,
                  selection='four fixed integer-anchor hypotheses; all reported; no pointwise tuning; chordal is follow-up exploration',
                  anchor_summary=dict(count=len(checks),matches=sum(c['integer_match'] for c in checks),
                                      max_raw_distance_ps=max(c['raw_distance_ps'] for c in checks)),
                  anchors_by_method={f'cat_{p}':dict(
                      count=sum(c['method']==f'cat_{p}' for c in checks),
                      integer_matches=sum(c['method']==f'cat_{p}' and c['integer_match'] for c in checks),
                      max_raw_distance_ps=max(c['raw_distance_ps'] for c in checks if c['method']==f'cat_{p}'))
                      for p in (1,3,5,7)},
                  first_turns=turns,dash_geometry=dashes,grids=grids,
                  placeholder=dict(rate=1e-54,raw_y=19087.4,integer_y=19087,
                                   inverse_integer_rate=10**(-1-(19087-601)*5/1744)),
                  overall=stats(rows),
                  by_method={f'cat_{p}':stats([r for r in rows if r['method']==f'cat_{p}']) for p in range(1,8)},
                  by_role={role:stats([r for r in rows if r['role']==role]) for role in ('inference_solid','even_transfer')},
                  by_first_segment={str(b):stats([r for r in rows if r['first_segment']==b]) for b in (True,False)},
                  inputs={str(path.relative_to(BASE.parents[1])):hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs},
                  limitations=['Raw dash polygons absent: width cannot be independently measured.',
                               'Solid anchors infer grid/rounding; even curves are holdout.',
                               'Original continuous criterion and Note 36 unchanged.'])
    return result,rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    result,rows=calculate()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    with args.output.with_name('comparison.csv').open('w',newline='',encoding='utf-8') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__=='__main__':
    main()
