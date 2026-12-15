"""Peters et al. Fig. 7. Compare the authors' simulation log with arXiv v1."""
import argparse
import csv
import json
from math import isfinite, sqrt
from pathlib import Path
import re
from statistics import mean, stdev
import subprocess
import xml.etree.ElementTree as ET

REF = Path(__file__).resolve().parents[1] / 'references' / 'peters'
LOG = REF / 'mlp_sim_training_log.csv'
DIGITIZED = REF / 'fig7.csv'
WIDTH = 100
COLOURS = {'pre': (86, 180, 233), 'train': (0, 114, 178)}


def extract(pdf):
    """Read local plot coordinates. The ticks and bars share one transform."""
    svg = subprocess.check_output(['pdftocairo', '-svg', '-f', '11', '-l', '11', str(pdf), '-'])
    lines = []
    for node in ET.fromstring(svg).iter('{http://www.w3.org/2000/svg}path'):
        d = node.get('d', '').split()
        if len(d) != 6 or d[0] != 'M' or d[3] != 'L':
            continue
        rgb = tuple(round(float(v)*2.55) for v in re.findall(r'([.\d]+)%', node.get('stroke', '')))
        x, y, u, v = map(float, (d[1], d[2], d[4], d[5]))
        lines.append((node.get('transform'), rgb, x, y, u, v))

    # The plotted bars are drawn before the legend. The latter spans 20 units
    # vertically and has no matching bin centre. Use only integer bin positions.
    transform = next(t for t, rgb, *_ in lines if rgb == COLOURS['pre'])
    ticks = [(x, y, u, v) for t, rgb, x, y, u, v in lines
             if t == transform and rgb == (0, 0, 0)]
    xs = sorted(x for x, y, u, v in ticks if x == u and 2.9 < v-y < 3.1)
    ys = sorted(y for x, y, u, v in ticks if y == v and 2.9 < u-x < 3.1)
    if len(xs) != 6 or len(ys) != 5:
        raise ValueError('Unexpected Fig. 7 tick layout')
    points = {}
    for phase, colour in COLOURS.items():
        legend = 0
        for t, rgb, x, y, u, v in lines:
            if t != transform or rgb != colour or x != u:
                continue
            if abs(v-y-20) < 0.02:
                legend += 1
                continue
            episode = (x-xs[0])*10000/(xs[-1]-xs[0])
            center = int(episode//WIDTH)*WIDTH + WIDTH//2
            key = phase, center
            if abs(episode-center) > 0.5 or key in points or y > v:
                raise ValueError(f'Invalid bar at {key}')
            scale = 400/(ys[-1]-ys[0])
            points[key] = episode, ((y+v)/2-ys[0])*scale, (v-y)/2*scale
        if legend != 1:
            raise ValueError('Unexpected legend count')
    return points


def save(path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(columns.split())
        writer.writerows(rows)


def load_points(path):
    with path.open() as f:
        rows = list(csv.reader(f))[1:]
    points = {(phase, int(center)): tuple(map(float, a)) for phase, center, *a in rows}
    if len(points) != len(rows):
        raise ValueError('Repeated figure point')
    return points


def bin_log(path):
    groups = {}
    steps = []
    with path.open() as f:
        for row in csv.DictReader(f):
            ep, ts, reward = (float(row[k] or 'nan') for k in
                              ('time/episodes', 'time/total_timesteps', 'rollout/ep_rew_mean'))
            if not all(map(isfinite, (ep, ts, reward))):
                continue
            phase = 'pre' if ts <= 10000 else 'train'
            key = phase, int(ep//WIDTH)*WIDTH + WIDTH//2
            groups.setdefault(key, []).append(reward)
            steps.append((int(ts), int(ep)))
    return groups, steps


def compare(points, groups, steps, output):
    if points.keys() != groups.keys():
        raise ValueError(f'Different plotted bins {points.keys() ^ groups.keys()}')
    rows, rewards = [], {}
    for (phase, center), values in sorted(groups.items()):
        episode, reference, error = points[phase, center]
        reward = mean(values)
        sem = stdev(values)/sqrt(len(values)) if len(values) > 1 else 0.0
        dy, de = reward-reference, sem-error
        ok = abs(episode-center) <= 0.5 and max(abs(dy), abs(de)) <= 0.05
        rows.append((phase, center, len(values), episode, reference, reward, dy, error, sem, de, ok))
        if phase == 'train':
            rewards[center] = reward
    save(output.with_name('comparison.csv'),
         'phase center n pdf_episode pdf_mean log_mean delta_mean pdf_sem log_sem delta_sem pass', rows)

    def crossing(final):
        first = next((e for e, r in rewards.items() if r >= 0.9*final), None)
        return dict(final=final, threshold=0.9*final, first=first, delta=None if first is None else first-2250,
                    within_half_bin=first is not None and abs(first-2250) <= 50)
    result = dict(records=len(steps), last_episode=max(steps)[1], last_timestep=max(steps)[0],
                  excess_steps=max(steps)[0]-1020000, bins=len(rows), matched=sum(r[-1] for r in rows),
                  max_episode_delta=max(abs(r[3]-r[1]) for r in rows),
                  max_mean_delta=max(abs(r[6]) for r in rows), max_sem_delta=max(abs(r[9]) for r in rows),
                  phase_bins={p: sum(r[0] == p for r in rows) for p in COLOURS},
                  last_bin=crossing(rewards[max(rewards)]),
                  last_ten_bins=crossing(mean(list(rewards.values())[-10:])))
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pdf', type=Path, help='Re-extract page 11 instead of using digitized data')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.pdf:
        raw = extract(args.pdf)
        save(args.output.with_name('fig7.csv'), 'phase center pdf_episode pdf_mean pdf_sem',
             ((*key, *raw[key]) for key in sorted(raw)))
    else:
        raw = load_points(DIGITIZED)
    compare(raw, *bin_log(LOG), args.output)
