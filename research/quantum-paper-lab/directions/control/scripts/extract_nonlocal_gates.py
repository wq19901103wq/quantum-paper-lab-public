"""Read the signed two-ended edges from the four arXiv:2511.04648v1 vector figures."""

import argparse
import hashlib
import json
from pathlib import Path

import fitz

# Node disks in PDF paint order, verified against the port labels. Inputs first,
# outputs second, then ancillas. The four overlays below Fig. 3d repeat one graph.
PANELS = [
    [('1f', 4), ('1g', 6), ('1h', 10)],
    [('2e', 10)],
    [('3d', 6)] + [('overlay', 6)] * 4 + [('3f22', 8), ('3f24', 12), ('3e33', 8), ('3e24', 8), ('3e23', 6)],
    [('4a', 10), ('4b', 10), ('4c', 10)],
]
PALETTE = [
    (102, 153, 209),
    (242, 107, 109),
    (126, 198, 133),
    (250, 168, 80),
    (161, 141, 195),
    (77, 198, 223),
    (255, 209, 104),
    (242, 135, 183),
]


def rgb(d):
    return tuple(round(channel * 255) for channel in d['color'] or ())


def center(d):
    return (d['rect'].tl + d['rect'].br) * 0.5


def extract(path, panels):
    with fitz.open(path) as doc:
        strokes = doc[0].get_drawings()
    nodes = [center(d) for d in strokes if rgb(d) == (130, 159, 210)]
    ports = [(idx, j) for idx, (_, size) in enumerate(panels) for j in range(size)]
    assert len(nodes) == len(ports)

    def locate(p):
        [pos] = [i for i, q in enumerate(nodes) if abs(p - q) < 0.03]
        return ports[pos]

    halves = [j for j, d in enumerate(strokes) if abs((d['width'] or 0) - 2.183) < 0.007 and d['color']]
    diamonds = {
        j
        for j, d in enumerate(strokes)
        if rgb(d) == (207, 208, 208) and d['items'][0][0] == 'qu' and abs(d['width'] - 1.572) < 0.005
    }
    graphs = [[] for _ in panels]
    assert len(halves) % 2 == 0
    for i, j in zip(halves[::2], halves[1::2]):
        a, b = strokes[i], strokes[j]
        assert j == i + 1 and a['stroke_opacity'] == b['stroke_opacity'] == 1
        mid = a['items'][-1][-1]
        assert abs(mid - b['items'][0][1]) < 0.03
        ia, u = locate(a['items'][0][1])
        ib, v = locate(b['items'][-1][-1])
        assert ia == ib and u != v
        x, y = PALETTE.index(rgb(a)), PALETTE.index(rgb(b))
        negative = j + 1 in diamonds
        if negative:
            assert abs(center(strokes[j + 1]) - mid) < 0.03
            diamonds.remove(j + 1)
        if u > v:
            u, v, x, y = v, u, y, x
        graphs[ia].append([u, v, x, y, -1 if negative else 1])
    assert not diamonds
    for (name, n), edges in zip(panels, graphs):
        assert {v for edge in edges for v in edge[:2]} == set(range(n))
        if name == 'overlay':
            assert sorted(edges) == sorted(graphs[0])
        else:
            yield name, sorted(edges)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--figs', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    data = dict(sha256={}, graphs={})
    for number, panels in enumerate(PANELS, 1):
        file = args.figs / f'fig{number}.pdf'
        data['sha256'][file.name] = hashlib.sha256(file.read_bytes()).hexdigest()
        data['graphs'].update(extract(file, panels))
    args.output.write_text(json.dumps(data, indent=1).replace('\n    ', '').replace('\n   ]', ']') + '\n')
