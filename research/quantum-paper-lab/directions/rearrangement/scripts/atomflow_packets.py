"""Test AtomFlow Fig. 8 timestamp alignment and Fig. 7 parking priority, separately."""
import argparse
import base64
import csv
from io import BytesIO
from itertools import accumulate
import json
from pathlib import Path
import re

import atomflow_grid as grid
import atomflow_timeline as timeline

HERE = grid.REFERENCE.parent.parent / 'atomflow-packets-20261217'
OLD = 'a6096620b48034b212ee57e3777510132a5a9f84866824cf7250b2de05518cf2'
INTERVAL = .7745  # ms, README source at 88131be, different build


def read_notebook(path):
    """Read the historical PNG and text only. Never execute notebook cells."""
    from PIL import Image
    timeline.check(path, OLD)
    cells = json.loads(path.read_text())['cells']
    source = ''.join(cells[31]['source'])
    if 'return keep_moves[:-1], keep_ts[1:]' not in source or 'fifo.read(FIFO_RDFD)' not in source:
        raise ValueError('wrong timestamp convention')
    png = base64.b64decode(cells[22]['outputs'][1]['data']['image/png'])
    with Image.open(BytesIO(png)) as pic:
        image = pic.convert('RGB')

    def blue(x, y):
        return any(image.getpixel((u, v))[2]-image.getpixel((u, v))[0] > 75
                   for u in range(round(x)-1, round(x)+2) for v in range(y-1, y+2))

    steps = []
    for i in range(29):
        [n] = [k for k, y in [(2,170),(3,100),(4,29)] if blue(74+602*i/28, y)]
        steps.append(n)
    empty = []
    for i in range(sum(steps)):
        x = 74+602*i/(sum(steps)-1)
        if blue(x, 595) == blue(x, 454):
            raise ValueError('ambiguous raw step')
        if blue(x, 595):
            empty.append(i)
    text = ''.join(cells[28]['outputs'][0]['text'])
    moves = re.findall(r'Move\s+(\d+) @ ([\d.]+) ms\s+\((\d+) steps\)\s+step 0: .*?cols\((\d+)\)',text)
    return dict(steps=steps, empty=empty, displayed=[[int(i), float(t), int(n), int(c)] for i,t,n,c in moves])


def packets(raw):
    steps = raw['steps']
    empty = set(raw['empty'])
    ends = list(accumulate(steps, initial=0))
    if len(steps)!=29 or len(empty)!=len(raw['empty']) or not empty <= set(range(ends[-1])):
        raise ValueError('invalid step trace')
    active = {i:len(set(range(lo,hi))-empty) for i,(lo,hi) in enumerate(zip(ends,ends[1:]),1)}
    kept = [i for i,n in active.items() if n]
    if len(kept)!=23 or len(raw['displayed'])!=22:
        raise ValueError('wrong number of retained packets')
    return active, list(zip(kept, kept[1:]))


def timing(raw, trace):
    active, pairs = packets(raw)
    moves = trace['moves']
    if len(moves)!=22:
        raise ValueError('wrong cleaned trace')
    predicted, rows = [], []
    for i, (content, stamp) in enumerate(pairs):
        t, distance, discard = moves[i]
        if raw['displayed'][i][:3] != [i, t, active[content]]:
            raise ValueError('raw step count or time inconsistent with display')
        n = stamp-pairs[i-1][1] if i else 0
        dt = t-moves[i-1][0] if i else 0
        estimate = moves[0][0]+(stamp-pairs[0][1])*INTERVAL
        predicted.append([estimate, distance, discard])
        rows.append(dict(move=i+1, content=content, stamp=stamp, steps=active[content],
                         columns=raw['displayed'][i][3], discard=discard, spans=n,
                         shown_ms=t, interval_ms=round(dt,6), predicted_interval_ms=n*INTERVAL,
                         residual_us=round(1000*(dt-n*INTERVAL),6), predicted_ms=round(estimate,6)))
    result, edges = timeline.compare(dict(trace,moves=predicted))
    for row, edge in zip(rows, edges[:22]):
        if edge['series']!='generation':
            raise ValueError('wrong series')
        row.update(figure_ms=edge['paper_ms'], delta_ms=edge['delta_ms'],
                   delta_px=edge['delta_px'], within=edge['inside'])
    spans = sum(r['spans'] for r in rows)
    return dict(empty_packets=[i for i,n in active.items() if not n],
                steps=sum(raw['steps']), nonempty_steps=sum(active.values()),
                displayed_steps=sum(r['steps'] for r in rows), spans=spans,
                shown_window_ms=round(moves[-1][0]-moves[0][0],6),
                estimated_window_ms=spans*INTERVAL, vs_table_window_ms=round(spans*INTERVAL-21.3,6),
                serial_ms=round(len(active)*INTERVAL,6), vs_table_rearrangement_ms=round(len(active)*INTERVAL-22.3,6),
                generation=result['series']['generation']), rows


def parking(inner):
    original = json.loads(grid.REFERENCE.read_text())
    if set(inner)!={'moves','executed'}:
        raise ValueError('cannot replace the inputs')
    old, _ = grid.compare(original)
    new, cells = grid.compare(dict(original, **inner))
    return dict(original=old, inner=new, residual=[[r,c,diff] for r,c,*_,diff in cells if diff])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('notebook','src','ap','images'):
        p.add_argument('--'+name, type=Path)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    out = args.output
    out.parent.mkdir(parents=True,exist_ok=True)
    if all([args.notebook,args.src,args.ap,args.images]):
        from atomflow_parking import simulate
        raw = read_notebook(args.notebook)
        inner = simulate(args.src,args.ap,args.images)
        for key, data in [('raw',raw),('inner',inner)]:
            out.with_name(key+'.json').write_text(json.dumps(data,separators=(',',':'))+'\n')
    elif any([args.notebook,args.src,args.ap,args.images]):
        p.error('supply all four inputs or none')
    else:
        raw, inner = [json.loads((HERE/(key+'.json')).read_text()) for key in ('raw','inner')]
    stats, rows = timing(raw, json.loads((timeline.ARCHIVE/'inputs.json').read_text()))
    data = dict(paper_reproduced=False, fig8=stats, fig7=parking(inner))
    out.write_text(json.dumps(data,indent=2)+'\n')
    with out.with_name('comparison.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(data)


if __name__=='__main__':
    main()
