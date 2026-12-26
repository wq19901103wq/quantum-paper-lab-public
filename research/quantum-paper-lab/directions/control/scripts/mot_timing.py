"""Read episode spacing and drift inputs from the published MOT figure, independently of deployment."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

import numpy as np

from compare_mot_fig5a import PDF_SHA256, RATES, X_ZERO, X_140K, Y_ZERO, Y_FIVE, REWARD_BOTTOM, VISIBLE_TOP, sample
from mot_fig5a_compare import smooth

ROOT = Path(__file__).resolve().parents[1] / 'results'
OUT = ROOT / 'mot-timing-20261226'
INITIAL = 1200 + 210*np.arange(138)
UNIT = 140000/(X_140K-X_ZERO)/256


def save_csv(path, header, rows):
    with path.open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(header.split())
        writer.writerows(rows)


def endpoints(d):
    """Cubic control points and extra points used to render curves are not samples."""
    values = iter(d.split())
    for cmd in values:
        n = {'M': 2, 'L': 2, 'C': 6}[cmd]
        coords = [float(next(values)) for _ in range(n)]
        yield coords[-2:]


def read_pdf(pdf):
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != PDF_SHA256:
        raise ValueError('expected journal article')
    with tempfile.TemporaryDirectory() as tmp:
        svg = Path(tmp)/'page.svg'
        subprocess.run(['pdftocairo','-f','7','-l','7','-svg',pdf,svg], check=True)
        paths = ET.parse(svg).findall('.//{*}path')
    rows, drift, heights = [], [], []
    for i, rate in enumerate(RATES):
        path = paths[351+i]
        if path.get('stroke') != paths[396+i].get('stroke') or not path.get('stroke'):
            raise ValueError('unexpected curve order')
        a,b,c,d,tx,ty = map(float, path.get('transform')[7:-1].split(','))
        if b or c:
            raise ValueError('non-axis-aligned transform')
        xgrid = X_ZERO + INITIAL*(X_140K-X_ZERO)/140000
        values = (REWARD_BOTTOM - sample(path, xgrid)) / (REWARD_BOTTOM - VISIBLE_TOP)
        heights.extend(zip([rate]*len(INITIAL), INITIAL, values))
        for j,(x,_) in enumerate(endpoints(path.get('d'))):
            rows.append([rate, j, (tx+a*x-X_ZERO)*140000/(X_140K-X_ZERO)])
        path = paths[388+i]
        if path.get('stroke') != paths[396+i].get('stroke'):
            raise ValueError('unexpected drift order')
        a,b,c,d,tx,ty = map(float, path.get('transform')[7:-1].split(','))
        if b or c:
            raise ValueError('non-axis-aligned drift transform')
        for x,y in endpoints(path.get('d')):
            ep = (tx+a*x-X_ZERO)*140000/(X_140K-X_ZERO)
            height = (Y_ZERO-(ty+d*y))*5/(Y_ZERO-Y_FIVE)
            drift.append([rate,ep,height])
    return rows, drift, heights


def timing(rows):
    counts = []
    for rate in RATES:
        xs = np.array([x for r, _, x in rows if rate == r])
        for start in [600, 1200]:
            for stride in [200, 210, 220]:
                index = np.maximum(0, np.rint((xs-start)/stride))
                delta = xs - (start+stride*index)
                ok = abs(delta) <= 2*UNIT
                counts.append([rate, start, stride, len(xs), int(sum(ok)), max(abs(delta)),
                               int(len(np.unique(index[ok])))])
    return counts


def drift_errors(rows):
    rate, ep, ref = np.array(rows).T
    t = np.maximum(0, ep-30000)/10000
    original = np.clip(rate*t, -5, 5)
    inferred = np.clip(np.rint(rate*6.063)*t, -30, 30)/6.063
    return {label: dict(total=len(rows), matches=int(sum(abs(y-ref)<=.01)),
                        maximum=max(abs(y-ref)), mean=np.mean(abs(y-ref)))
            for label,y in [('printed',original),('integer_MHz',inferred)]}


def original_inputs(pdf, out):
    if pdf:
        reward, drift, heights = read_pdf(pdf)
        save_csv(out/"initial.csv", "rate episode height", heights)
        save_csv(out/'endpoints.csv','rate vertex episode',reward)
        save_csv(out/'drift.csv','rate episode height_Gamma',drift)
    else:
        heights = np.loadtxt(OUT/'initial.csv',delimiter=',',skiprows=1)
        reward = np.loadtxt(OUT/'endpoints.csv',delimiter=',',skiprows=1)
        drift = np.loadtxt(OUT/'drift.csv',delimiter=',',skiprows=1)
    counts = timing(reward)
    save_csv(out/'timing.csv','rate origin step total matches max_error distinct',counts)
    raw = ROOT/'mot-fig5a-20261211/drift-and-paper-curves.csv'
    return heights, dict(pdf_sha256=PDF_SHA256, vertex_unit=UNIT,
        drift_vertices=drift_errors(drift),
        drift_grid=drift_errors(np.loadtxt(raw,delimiter=',',skiprows=1,usecols=[0,1,2])))


def initial_shapes(heights):
    """One archived seed; retain the 107 complete centered 32-sample windows."""
    base = ROOT/'mot-fig5a-init-20261224'
    with (base/'training.jsonl').open() as f:
        training = [json.loads(line)['reward'] for line in f]
    episodes = np.arange(200, 27601, 200)
    samples = []
    for ep in episodes:
        data = json.loads((base/f'evaluations/episode-{ep:06d}.json').read_text())
        if data['training_episode'] != ep or len(data['records']) != 10:
            raise ValueError('incorrect evaluation batch')
        samples.append([data['policy_mean_reward'], data['reference_mean_reward']])
    policy, reference = np.array(samples).T
    if len(training) != 30000 or not np.all(reference > 0):
        raise ValueError('incomplete training or invalid baseline')
    inputs = {'train32': smooth(training)[1000+episodes-1],
              'eval32': smooth(policy), 'ratio32': smooth(policy/reference)}
    middle = slice(16,-15)
    rows = []
    for rate in RATES:
        y = np.array([h for r, _, h in heights if r == rate])[middle]
        for label, values in inputs.items():
            x = values[middle]
            slope = max(0., (x-x.mean())@(y-y.mean())/sum((x-x.mean())**2))
            intercept = y.mean() - slope*x.mean()
            rmse = np.sqrt(np.mean((y - (slope*x + intercept))**2))
            rows.append([rate, label, len(y), slope, intercept, np.corrcoef(x,y)[0,1], rmse])
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pdf', type=Path, help='regenerate page-7 coordinates from journal PDF')
    parser.add_argument('--output', type=Path, default=OUT)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    heights, metrics = original_inputs(args.pdf, args.output)
    rows = initial_shapes(heights)
    save_csv(args.output/'shapes.csv', 'rate series count slope intercept correlation rmse', rows)
    metrics['mean_rmse'] = {k: np.mean([r[-1] for r in rows if r[1]==k])
                            for k in ('train32','eval32','ratio32')}
    metrics['paper_reproduced'] = False
    (args.output/'metrics.json').write_text(json.dumps(metrics,indent=2,allow_nan=False)+'\n')
