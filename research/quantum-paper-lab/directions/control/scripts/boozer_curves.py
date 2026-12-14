"""Digitize Boozer Figs. 2, 4–6, 9, 11 from the v2 PDF (pdftocairo 26.06)."""
import hashlib
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

import numpy as np
from read_optics_curves import SHA256, calibrate, join

# Page, x/y tick pair in points and labels, frame height, curve path indices.
def populations(start, step):
    return {name: range(i, i+step, 2) for name, i in
            zip(('e4', 'g3', 'e3', 'g4'), range(start, start+4*step, step))}


def triplet(start):
    return {'g2': [start], 'normalized': [start+1], 'semiclassical': [start+2]}


def pair(start, names):
    return {name: [start+4*j, start+4*j+2] for j, name in enumerate(names.split())}


PANELS = {
    '2a': (4, (134.738,300.379,0,2), (158.684,65.426,0,.75),108.136,{'normalized':range(313,324,2)}),
    '2b': (4, (345.336,523.902,0,10), (158.848,77.488,0,.75),108.082,{'normalized':range(433,444,2)}),
    '2c': (4, (134.688,300.812,0,2), (266.012,163.879,0,1),107.215,populations(239,12)),
    '2d': (4, (345.281,523.957,0,10), (266.117,163.660,0,1),107.594,populations(357,12)),
    '4a': (6, (92.148,288.750,0,1), (180.148,57.051,0,2),123.699,triplet(296)),
    '4b': (6, (329.949,526.648,0,1), (180.148,57.051,0,2),123.699,triplet(356)),
    '4c': (6, (92.148,288.750,0,1), (333.949,210.852,0,2),123.699,triplet(269)),
    '4d': (6, (328.051,524.648,0,100), (334.551,228.449,-.1,.2),123.699,
           {'g2':[329], 'n':[330], 'Q':[331]}),
    '5a': (7, (121.613,293.246,0,50), (156.555,54.934,0,1),111.757,
           {'normalized':[272,274], 'semiclassical':range(284,295,2)}),
    '5b': (7, (355.984,527.395,0,50), (163.828,54.105,0,1),111.758,pair(361,'e4 e3 g4 g3')),
    '5c': (7, (117.262,297.652,0,50), (277.461,203.102,0,20),112.035,pair(232,'Q g2 n')),
    '5d': (7, (356.039,527.781,0,50), (238.957,201.887,.1,.2),111.758,pair(325,'R')),
    '6a': (8, (118.941,291.680,0,50), (160.238,53.340,0,2),112.219,
           {'normalized':[362,364], 'semiclassical':range(374,385,2)}),
    '6b': (8, (354.801,528.645,0,50), (164.172,53.227,0,1),113.000,pair(276,'e4 e3 g4 g3')),
    '6c': (8, (114.785,296.223,0,50), (275.949,187.281,0,2),111.609,pair(322,'Q g2 n')),
    '6d': (8, (354.523,528.699,0,50), (238.984,201.414,.25,.5),112.773,pair(240,'R')),
    '9a': (11, (134.602,298.711,.05,10), (168.598,53.891,.001,10),114.707,
           {'Q+1':[626,628], 'g2':[630,632,634], 'n':[636,638]}),
    '9b': (11, (365.176,529.438,.05,10), (168.121,53.469,.001,1),114.652,pair(1095,'e4 e3 g4 g3')),
    '9c': (11, (134.762,298.867,.05,10), (264.387,188.465,1,5),113.859,pair(364,'normalized')),
    '9d': (11, (365.121,529.438,.05,10), (283.512,172.453,.1,100),114.703,pair(869,'R')),
    '11a': (12,(229.867,415.984,-30,30), (396.688,291.668,0,6),115.078,
            {str(x):[*range(s+14,s+27,2), *range(s,s+13,2)] for x,s in zip((.1,1,10),(924,952,980))}),
    '11b': (12,(230.383,415.574,-30,30), (499.855,402.949,.001,1),116.258,
            {'0.5':[*range(651,660,2), *range(639,650,2)]}),
}
LOG_Y = {'9a','9b','9d','11b'}


def display(panel, y):
    return np.log10(y) if panel in LOG_Y else y


def full_scale(panel):
    _, _, (a,b,lo,hi), height, _ = PANELS[panel]
    return height*abs((display(panel, hi)-display(panel, lo))/(b-a))


def extract(pdf):
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != SHA256['boozer']:
        raise ValueError('Expected quant-ph/0309133v2')
    with tempfile.TemporaryDirectory() as tmp:
        pages = {}
        for panel, (page, xs, ys, _, curves) in PANELS.items():
            if page not in pages:
                svg = Path(tmp)/f'{page}.svg'
                subprocess.run(['pdftocairo','-svg','-f',str(page),'-l',str(page),str(pdf),str(svg)], check=True)
                pages[page] = list(ET.parse(svg).iter('{http://www.w3.org/2000/svg}path'))
            for name, paths in curves.items():
                # Fig. 2b has a 0.055 pt vertical step at a shared abscissa.
                xy = (np.concatenate([join(pages[page], [i]) for i in paths])
                      if panel == "2b" else join(pages[page], paths))
                if xy[0,0] > xy[-1,0]:
                    xy = xy[::-1]
                if np.any(np.diff(xy[:,0]) < -1e-6):
                    raise ValueError((panel, name))
                x = calibrate(xy[:,0], xs, panel.startswith('9'))
                y = calibrate(xy[:,1], ys, panel in LOG_Y)
                yield from ((panel, name, a, b) for a, b in zip(x, y))
