from pathlib import Path
import csv
import re
import sys


def curves(path):
    """Read the initial MATLAB MP strokes. Stack order reverses relative moves."""
    body = path.read_text(encoding='latin1').split('gs 899 389 5361 4227 MR c np', 1)[1].split('\ngr', 1)[0]
    points = {}
    for data in re.findall(r'((?:-?\d+\s+){20,})MP stroke', body):
        a = list(map(int, data.split()))
        n = a.pop()
        assert len(a) == 2*n
        y, x = a.pop(), a.pop()
        for _ in range(n):
            assert points.setdefault(x, y) == y
            if a:
                y += a.pop()
                x += a.pop()
        if 899 in points:
            yield sorted(points.items())
            points = {}
    assert not points


def extract(directory, dest):
    files = ['xyz_bf_plots', 'xyz_shor_plots', 'z_shor_l_plots', 'R_z_plot']
    labels = [['bare', 'xy', 'z'], ['bare', 'x', 'y', 'z'], ['bare', 'z1', 'z2', 'z3', 'z4'], ['identity', 'R']]
    with dest.open('w', newline='') as f:
        out = csv.writer(f, lineterminator='\n')
        out.writerow(['figure', 'curve', 'index', 'x', 'y'])
        for figure, (file, names) in enumerate(zip(files, labels), 3):
            seen = []
            for line in curves(directory/(file+'.eps')):
                if line not in seen:
                    seen.append(line)
                else:
                    print('duplicate path', file, seen.index(line))
            assert len(seen) == len(names)
            for name, line in zip(names, seen):
                print(figure, name, len(line), line[0], line[250], line[-1])
                for i, (x, y) in enumerate(line):
                    out.writerow([figure, name, i, x, y])


if __name__ == '__main__':
    extract(Path(sys.argv[1]), Path(sys.argv[2]))
