"""Rebuild compact inputs from Schier et al. (CC BY 4.0) and arXiv:2605.22463v1."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

REVISION = "61cc190395ff237ec31de9d72a8d596ee711270a"
PDF_SHA256 = "fd6d8aa0a0396743b2abfd062d4c4fb64eb58d55e905eab03a95742afda00201"
# Transcribed from the x axis, not derived from the public evaluation data.
LABELS = """ae_6 bmw_quark_cardinality_8 bmw_quark_copula_6 bv_10
cdkm_ripple_carry_adder_6 dj_20 draper_qft_adder_6 full_adder_6 ghz_20
graphstate_10 grover_3 half_adder_7 hhl_6 modular_adder_6 multiplier_4
qaoa_6 qft_6 qftentangled_6 qnn_20 qpeexact_7 qpeinexact_7 qwalk_3
randomcircuit_4 rg_qft_multiplier_4 vbe_ripple_carry_adder_4 vqe_real_amp_9
vqe_su2_9 vqe_two_local_4 wstate_14""".split()


def stacks(data):
    state = data['chip_state']
    right = state.get('temp_storage', state.get('tempstorage'))
    return [state['spam'], state['storage'], right, state['compute']]


def read_cases(data):
    with (data / 'rlions/mqt-ppo_x50_b_fd_l4.csv').open() as src:
        for r in csv.DictReader(src):
            name = r['problem_name']
            ref = json.loads((data / 'heuristic' / (name + '.json')).read_text())
            sat_file = data / 'sat' / (name + '.json')
            sat = json.loads(sat_file.read_text()) if sat_file.exists() else {}
            if sat and ref['circuit'] != sat['circuit']:
                raise ValueError(f'baseline circuit mismatch in {name}')
            if r['solved'] != 'True' or not float(r['duration']).is_integer():
                raise ValueError(f'unexpected duration or status in {name}')
            h = ref['compiler_movements']
            solved = isinstance(sat.get('compiler_movements'), list)
            yield dict(name=name, ions=int(r['ion_count']), ops=int(r['op_count']),
                       stacks=stacks(ref), circuit=ref['circuit'],
                       actions=list(map(int, r['actions'].split())),
                       duration=int(float(r['duration'])),
                       heuristic=h if isinstance(h, int) else len(h),
                       sat=len(sat['compiler_movements']) if solved else None,
                       sat_stacks=stacks(sat) if sat else None,
                       sat_integer=None if solved else sat.get('compiler_movements'),
                       rl_s=float(r['compile_time']), heuristic_s=ref['compile_time'],
                       sat_s=sat['compile_time'] if solved else None)


def read_table(lines, columns):
    rows = {}
    for line in lines:
        fields = line.split()
        if len(fields) < columns + 2 or not fields[-columns-1].isdecimal():
            continue
        name = '_'.join(fields[:-columns])
        if not re.fullmatch(r'[a-z][a-z0-9_]+', name) or name in rows:
            raise ValueError(line)
        rows[name] = [None if x == '-' else int(x) for x in fields[-columns:]]
    return rows


def figure(svg):
    """Read marker translations against the page's own horizontal grid lines."""
    colors = {'58': 'sat', '100': 'heuristic', '17': 'rl'}
    markers = {k: [] for k in colors.values()}
    grid, bottoms = [], set()
    for path in ET.parse(svg).iter():
        match = re.match(r'rgb\((\d+)', path.get('stroke', ''))
        if not match:
            continue
        color = match.group(1)
        a, _, _, d, x, y = map(float, path.get('transform')[7:-1].split(','))
        if color == '69':
            _, x0, y0, _, x1, y1 = path.get('d').split()
            if x0 == x1:
                bottoms.add(y + d * float(y0))
            if y0 == y1:
                grid.append(y + d * float(y0))
                origin = (x, y)
        elif color in colors:
            markers[colors[color]].append((x, y))
    if len(grid) != 11 or len(bottoms) != 2:
        raise ValueError('Expected four log and seven linear grid lines')
    upper_bottom = min(bottoms)
    grid.sort(reverse=True)
    time, steps = grid[7:], grid[:7]
    out = {label: {} for label in LABELS}
    for method, xy in markers.items():
        # Legend paths use the grid's own origin. The two panels share x positions.
        pts = sorted((x, y) for x, y in xy if (x, y) != origin)
        if len(pts) != 2 * len(LABELS):
            raise ValueError((method, len(pts)))
        for name, (x, yt), (xx, ys) in zip(LABELS, pts[::2], pts[1::2]):
            if abs(xx - x) > 0.01 or not yt < upper_bottom < ys:
                raise ValueError((name, method, x, yt, xx, ys))
            out[name][method] = 120 * (ys - steps[0]) / (steps[-1] - steps[0])
            out[name][method + '_s'] = 10 ** (-1 + 6 * (yt - time[0]) / (time[-1] - time[0]))
    return out


def extract(pdf, checkout):
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != PDF_SHA256:
        raise ValueError('Expected the v1 PDF')
    head = subprocess.check_output(['git', '-C', checkout, 'rev-parse', 'HEAD'], text=True)
    if head.strip() != REVISION:
        raise ValueError('Wrong data revision')
    subprocess.run(['git', '-C', checkout, 'diff', '--quiet', 'HEAD', '--', 'Data/mqt', 'Data/LICENSE.md'], check=True)
    pages = subprocess.check_output(['pdftotext', '-layout', pdf, '-'], text=True).split('\f')
    left = [line[:56].strip() for line in pages[9].splitlines()]
    # Poppler separates the first numeric pair from its label in the left column.
    ae = left.index('ae 15')
    left[ae] += ' ' + left[ae-1]
    main = read_table(left[ae:], 2)
    supplement = read_table('\n'.join(pages[16:24]).splitlines(), 3)
    with tempfile.TemporaryDirectory() as td:
        svg = Path(td) / 'fig.svg'
        subprocess.run(['pdftocairo', '-f', '9', '-l', '9', '-svg', pdf, svg], check=True)
        fig = figure(svg)
    data = checkout / 'Data'
    cases = list(read_cases(data / 'mqt'))
    return dict(source=f'https://github.com/m-schier/rlions/tree/{REVISION}/Data/mqt',
                license=(data / 'LICENSE.md').read_text().strip(),
                modifications='Selected circuit, placement, moves, costs and timings. Added PDF table and plot readings.',
                paper='https://arxiv.org/pdf/2605.22463v1', paper_sha256=PDF_SHA256,
                cases=cases, main=main, supplement=supplement, figure3=fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ('checkout', 'pdf', 'output'):
        parser.add_argument('--' + flag, type=Path, required=True)
    args = parser.parse_args()
    payload = extract(args.pdf, args.checkout)
    print({k: len(payload[k]) for k in ('cases', 'main', 'supplement', 'figure3')})
    raw = json.dumps(payload, separators=(',', ':'), ensure_ascii=False).encode()
    args.output.write_bytes(gzip.compress(raw, mtime=0))
