"""Compare full 100-frame runs with Fig. 6, 7, 10 and 11, arXiv:2409.16856v1."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from detection_protocol import choose_threshold
from detection_threshold import crossing
from detection_variance import EXPOSURES_MS, KINDS, PE_PER_S
from detection_window import slopes
from detection_fig11 import HALF_WIDTH_PT, paper_error_from_reference

BASE = Path(__file__).resolve().parents[1]/'results'
HERE = BASE/'detection-replay-20261215'
NEW = ('gn81', 'roi2', 'wiener3', 'wiener35', 'unsupervised')
OLD = ('gn_paper', 'roi', 'wiener10')
GROUP = dict(gn81='GNS',gn_paper='GNS',roi='ROI',roi2='ROI',wiener10='Wiener',
             wiener3='Wiener',wiener35='Wiener',unsupervised='Wiener')


def write(path, data):
    path.write_text(json.dumps(data, allow_nan=False, indent=2)+'\n')


def table(path, rows):
    with path.open('w',newline='') as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def stats(scores, y):
    if (scores.shape != (120,1600) or y.shape != scores.shape or
            not np.isfinite(scores).all() or y.dtype != bool):
        raise ValueError('expected 20 calibration and 100 test frames')
    result = {}
    for kind, label in zip(KINDS, (False,True)):
        train = scores[:20][y[:20] == label]
        test = scores[20:][y[20:] == label]
        result[kind+'_mean'] = float(test.mean())
        result[kind+'_var'] = float(test.var())
        result[kind+'_sites'] = len(test)
        result[kind+'_cal'] = [float(train.mean()),float(train.std())]
    for rule, threshold in [('empirical',choose_threshold(scores[:20], y[:20])),
                            ('gaussian',crossing(*result['empty_cal'], *result['occupied_cal']))]:
        pred = scores[20:] > threshold
        result[rule] = dict(threshold=threshold, fp=int((pred & ~y[20:]).sum()),
                            fn=int((~pred & y[20:]).sum()))
    return result


def reduce_frames(cache):
    manifest = json.loads((HERE/'frames.json').read_text())
    if manifest != json.loads((cache/'frames.json').read_text()):
        raise ValueError('unexpected frame list')
    rows = []
    for ms in EXPOSURES_MS:
        scores = np.empty((5,120,1600))
        labels = np.empty((120,1600),bool)
        for fi, (seed, digest) in enumerate(manifest[str(ms)]):
            if seed != 20261102 + 100000*EXPOSURES_MS.index(ms) + fi:
                raise ValueError('unexpected seed')
            with np.load(cache/f'{ms}-{fi}.npz') as z:
                if hashlib.sha256(z['image'].tobytes()).hexdigest() != digest:
                    raise ValueError('frame changed')
                labels[fi] = z['labels']
                scores[:4,fi] = z['scores']
            scores[4,fi] = np.load(cache/f'unsupervised-{ms}-{fi}.npy')
        if len(manifest[str(ms)]) != 120:
            raise ValueError('incomplete data')
        for name, values in zip(NEW, scores, strict=True):
            rows.append(dict(algorithm=name,exposure_ms=ms,**stats(values,labels)))
    return rows


def references():
    refs = {}
    for f in (BASE/'detection-variance-20261215/reference.csv', HERE/'reference.csv'):
        with f.open() as stream:
            for row in csv.DictReader(stream):
                key = row['method'],row['kind'],int(row['exposure_ms'])
                ref = int(row['figure']),float(row['paper']),float(row['tolerance']),row.get('visibility','visible')
                if key in refs and refs[key] != ref:
                    raise ValueError('reference calibration mismatch')
                refs[key] = ref
    with (BASE/'detection-fig11-20261215/reference.csv').open() as stream:
        errors = {(r['method'],int(r['exposure_ms']),r['kind']):
                  (paper_error_from_reference(r),float(r['pt_per_decade'])) for r in csv.DictReader(stream)}
    return refs, errors


def evaluate(rows):
    refs, errors = references()
    baseline = json.loads((BASE/'author-detection-full-20261102/metrics.json').read_text())['records']
    baseline = [dict(r,empirical=r) for r in baseline if r['algorithm'] in OLD]
    data = {(r['algorithm'],r['exposure_ms']):r for r in rows+baseline}
    if len(rows) != 60 or len(data) != 96:
        raise ValueError('expected 5 new configurations and 3 baselines')
    variances, rates, summaries = [], [], {}
    for name in (*NEW,*OLD):
        group = [data[name,ms] for ms in EXPOSURES_MS]
        slope,bias,origin = slopes(EXPOSURES_MS,[r['occupied_mean']-r['empty_mean'] for r in group])
        factor = (.11 * PE_PER_S/origin)**2
        summary = dict(variance_factor=factor)
        if name.startswith('gn'):
            summary.update(slope_pe_s=slope, intercept=bias, slope_delta=slope-PE_PER_S,
                           origin_pe_s=origin, origin_delta=origin-PE_PER_S)
        for ms,r in zip(EXPOSURES_MS,group,strict=True):
            for kind in KINDS:
                if r[kind+'_sites'] != data['gn_paper',ms][kind+'_sites']:
                    raise ValueError('different denominator')
                target = 'gn' if name.startswith('gn') else name
                fig,paper,half,visibility = refs[target,kind,ms]
                var = r[kind+'_var']*factor
                variances.append(dict(method=name,figure=fig,kind=kind,exposure_ms=ms,
                                      paper=paper,local=var,delta=var-paper,tolerance=half,
                                      within=int(abs(var-paper)<=half),visibility=visibility))
            if ms > 40:
                continue
            for rule in (('empirical','gaussian') if name in NEW else ('empirical',)):
                both = True
                row = dict(method=name,exposure_ms=ms,threshold_rule=rule,threshold=r[rule]['threshold'])
                for k,kind in [('fp','empty'),('fn','occupied')]:
                    n = r[kind+'_sites']
                    actual = r[rule][k]/n
                    paper,scale = errors[GROUP[name],ms,k.upper()]
                    hit = actual > 0 and abs(scale*math.log10(actual/paper))<=HALF_WIDTH_PT
                    both &= hit
                    for field,num in (('n',n),('count',r[rule][k]),('paper',paper),('local',actual),
                                      ('delta',actual-paper),('hit',int(hit))):
                        row[k+'_'+field] = num
                rates.append(dict(**row,joint=int(both)))
        v = [r for r in variances if r['method']==name]
        visible = [r for r in v if r['visibility']=='visible']
        summary.update(path_hits=sum(r['within'] for r in v),visible_points=len(visible),
                       visible_hits=sum(r['within'] for r in visible))
        for kind in KINDS:
            summary[kind+'_hits'] = sum(r['within'] for r in v if r['kind']==kind)
        for rule in ('empirical','gaussian'):
            tested = [r for r in rates if r['method']==name and r['threshold_rule']==rule]
            if tested:
                summary[rule] = {k:sum(r[k] for r in tested) for k in ('fp_hit','fn_hit','joint')}
        summaries[name] = summary
    return dict(paper_reproduced=False,calibration_frames=240,test_frames=1200,
                test_sites_per_configuration=1920000,paper_pe_s=PE_PER_S,methods=summaries),variances,rates


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache',type=Path,help='optional regenerated frames and scores')
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    out = args.output.parent
    out.mkdir(exist_ok=True,parents=True)
    if args.cache:
        rows = reduce_frames(args.cache)
        write(out/'scores.json',rows)
    else:
        rows = json.loads((HERE/'scores.json').read_text())
    metrics, variances, rates = evaluate(rows)
    write(args.output,metrics)
    table(out/'comparison.csv',variances)
    table(out/'rates.csv',rates)


if __name__ == '__main__':
    main()
