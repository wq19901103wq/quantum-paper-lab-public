"""Extract Schier et al. QV action records and independent PDF markers."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

from rlions_mqt_inputs import REVISION, PDF_SHA256, stacks

SIZES = range(6, 51, 4)
X = 'ppo_x50_b_fd_l4'
AGENTS = dict(x=X, linear=X+'_linear', same_gamma=X+'_same_gamma',
              noshaped=X+'_noshaped', basic=X+'_basic_enc',
              q='ppo_q50_b_fd_l4', q3='ppo_q50_s3_b_fd_l4')


def curves(svg, page):
    # Curves and grid paths share the axes' native space. Ignore legend samples.
    colors, low, high = {
        10: ({17: 'x', 100: 'heuristic'}, .7, 1.0),
        11: ({12: 'x', 100: 'q', 17: 'q3'}, 4., 10.),
        12: ({12: 'x', 100: 'linear'}, 3., 10.)
    }[page]
    ticks, lines = [], {}
    for path in ET.parse(svg).iter():
        rgb = path.get('stroke', '')
        if not rgb.startswith('rgb('):
            continue
        color = int(float(rgb.split('%')[0][4:]))
        d = path.get('d', '').split()
        if color == 69 and len(d) == 6 and d[2] == d[5]:
            ticks.append(float(d[2]))
        if color not in colors or path.get('stroke-width') != '1.5':
            continue
        if len(d) == 36:
            xs = list(map(float, d[1::3]))
            if any(abs(x - xs[0] - i * (xs[-1] - xs[0]) / 11) > .02 for i, x in enumerate(xs)):
                raise ValueError('Irregular sampling')
            lines[colors[color]] = list(map(float, d[2::3]))
        elif page == 10 and color == 100 and len(d) == 6 and float(d[4])-float(d[1]) > 300:
            if d[2] != d[5]:
                raise ValueError('Expected a horizontal reference line')
            lines['heuristic'] = [float(d[2])] * len(SIZES)
    if len(ticks) != (8 if page == 12 else 4) or set(lines) != set(colors.values()):
        raise ValueError((ticks, lines))
    scale = (high - low) / (max(ticks) - min(ticks))
    return {k: [low + (y - min(ticks)) * scale for y in ys] for k, ys in lines.items()}


def cases(root, n):
    records = {}
    for label, agent in AGENTS.items():
        with (root / 'rlions' / f'qv{n}-{agent}.csv').open() as src:
            for row in csv.DictReader(src):
                name = row['problem_name']
                item = records.setdefault(name, dict(name=name, ions=n, ops=int(row['op_count']), runs={}))
                if (row['agent'] != agent or int(row['ion_count']) != n or
                        int(row['op_count']) != item['ops'] or label in item['runs']):
                    raise ValueError((label, name))
                solved = row['solved'] == 'True'
                if solved != bool(row['actions']) or solved != bool(row['duration']):
                    raise ValueError('Inconsistent solve status')
                moves = ''.join(format(int(x), 'x') for x in row['actions'].split())
                item['runs'][label] = [float(row['duration']) if solved else None, moves]
                if label == 'x':
                    item['compile_s'] = float(row['compile_time'])
    if set(records) != {f'qv{n}_{i}' for i in range(100)}:
        raise ValueError('Expected 100 circuits per size')
    for name, item in sorted(records.items()):
        ref = json.loads((root / 'heuristic' / (name + '.json')).read_text())
        if item['runs'].keys() != AGENTS.keys():
            raise ValueError('Missing ablation row')
        yield dict(item, stacks=stacks(ref), circuit=ref['circuit'],
                   heuristic=len(ref['compiler_movements']), heuristic_s=ref['compile_time'])


def build(pdf, checkout, output):
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != PDF_SHA256:
        raise ValueError('Expected v1')
    rev = subprocess.check_output(['git', '-C', checkout, 'rev-parse', 'HEAD'], text=True)
    if rev.strip() != REVISION:
        raise ValueError('Unexpected revision')
    subprocess.run(['git', '-C', checkout, 'diff', '--quiet', 'HEAD', '--', 'Data/qv', 'Data/LICENSE.md'], check=True)
    data = checkout / 'Data'
    meta = dict(source=f'https://github.com/m-schier/rlions/tree/{REVISION}/Data/qv',
                license=(data / 'LICENSE.md').read_text().strip(), paper_sha256=PDF_SHA256,
                modifications='Selected fields, shared inputs per circuit, one hex digit per move. Added figure readings.',
                agents=AGENTS)
    with tempfile.TemporaryDirectory() as td:
        svg = Path(td) / 'chart.svg'
        for p in (10, 11, 12):
            subprocess.run(['pdftocairo', '-f', str(p), '-l', str(p), '-svg', pdf, svg], check=True)
            meta[str(p-6)] = curves(svg, p)
    with output.open('wb') as dest, gzip.GzipFile(filename='', fileobj=dest, mode='wb', mtime=0, compresslevel=6) as out:
        def emit(obj):
            out.write((json.dumps(obj, separators=(',', ':')) + '\n').encode())
        emit(meta)
        for n in SIZES:
            for item in cases(data / 'qv', n):
                emit(item)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ('checkout', 'pdf', 'output'):
        parser.add_argument('--' + flag, type=Path, required=True)
    build(**vars(parser.parse_args()))
