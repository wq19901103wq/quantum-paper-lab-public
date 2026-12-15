"""Plot re-digitized EPS vertices, independent propagation and amplitude errors."""
import csv
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import ScalarFormatter, NullFormatter

from qnd_optics import fig4_curve

folder = Path(sys.argv[1])
with (folder/'comparison.csv').open(encoding='utf-8') as stream:
    rows = [r for r in csv.DictReader(stream) if r['curve'] == 'fixed']
x, y, g, delta = np.array([[float(r[s]) for s in ('x','paper','gwinc','relative')] for r in rows]).T
support = json.loads((folder/'metrics.json').read_text())['certificates']['all']
mask = [int(r['eps_line']) in support['lines'] for r in rows]
u = np.geomspace(x.min(), x.max(), 600)
z = [fig4_curve(v, 'fixed') for v in u]
ink, red, teal = '#192e46', '#b03b20', '#007566'
plt.rcParams.update({'text.color': ink, 'axes.labelcolor': ink, 'axes.spines.top': False,
                     'axes.spines.right': False, 'xtick.color': ink, 'ytick.color': ink})
fig, (a,b) = plt.subplots(2,1,sharex=True, figsize=(9.2,6.9), height_ratios=(1.6,1))
fig.subplots_adjust(hspace=.1, left=.105, right=.964, bottom=.12, top=.86)
fig.text(.105,.938,'Fixed squeezing angle   /   Fig. 4',weight='bold',size=17)
fig.text(.105,.895,'Kimble et al. (2002)     •     No optical loss     •     10 dB squeezing     •     117 path vertices',size=10)
a.set_yscale('log')
a.plot(u,z,color=red,lw=1.7,label='Eq. (52)')
a.scatter(x,g,s=16,facecolors='white',edgecolors=red,lw=.85,label='GWINC')
a.plot(x,y,color=ink,ls='--',lw=1.4,marker='.',ms=3,label='Paper (EPS)')
a.set_ylabel(r'$\sqrt{S_h}\,/\,h_{\rm SQL}(\gamma)$',size=12)
a.set_yticks([.3,.5,1,2,5,10])
a.yaxis.set_major_formatter(ScalarFormatter())
a.legend(frameon=False,loc='upper center',ncols=3,fontsize=9)
b.axhspan(-3,3,color='#cce9de')
b.text(.432,0,'±3%',color=teal,va='center',size=9)
b.plot(x,100*delta,'.-',lw=1.2,ms=4,color=red)
b.scatter(x[mask],100*delta[mask],s=73,edgecolor=ink,facecolor='white',label='Four constraints on any quadratic',zorder=4)
b.legend(frameon=False,loc='lower right',fontsize=9)
b.set_ylim(-9,31)
b.set_yticks([-3,3,10,20,30])
b.set_ylabel('Eq. (52) vs paper (%)')
b.set_xlabel(r'Frequency  $\Omega/\gamma$',size=11)
for ax in (a,b):
    ax.set_xscale('log')
    ax.set_xlim(.39,11)
    ax.set_xticks([.4,.6,.8,1,1.5,2,3,5,7,10],['0.4','0.6','0.8','1','1.5','2','3','5','7','10'])
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.grid(True,color='#dbe2ea',lw=.65)
    ax.set_axisbelow(True)
fig.savefig(folder/'comparison.png',dpi=160)
