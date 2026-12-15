"""Fig. 8 capacity differences, in units of the fixed per-point tolerance."""
import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
from matplotlib.colors import TwoSlopeNorm
import matplotlib.pyplot as plt
import numpy as np


def draw(rows, output):
    fig, panels = plt.subplots(2, 6, figsize=(12, 6.5))
    fig.subplots_adjust(left=.082, right=.974, top=.80, bottom=.21, wspace=.12, hspace=.26)
    fig.suptitle('How capacity changes with the number of spins', weight='bold', y=.975, size=16)
    fig.text(.52,.89,'Each cell compares 20 systems with Fig. 8. A dot marks agreement. Grey cells have no paper reading.',
             ha='center',size=10)
    cmap = plt.get_cmap('RdBu_r').copy()
    cmap.set_bad('#d6d9dd')
    for i, task in enumerate(('STM','PC')):
        for j,v in enumerate((1,2,5,10,25,50)):
            ax = panels[i,j]
            a = np.full((8,6), np.nan)
            for row in rows:
                if row['task']==task and int(row['v'])==v and row['delta']:
                    y = int(np.log2(float(row['tau'])))
                    a[y, int(row['n'])-2] = float(row['delta'])/float(row['limit'])
            im = ax.imshow(a, cmap=cmap, norm=TwoSlopeNorm(0,-3,3), interpolation='nearest')
            y,x = np.where(np.abs(a)<=1)
            ax.scatter(x,y,c='#132844',marker='.',s=12)
            if not i:
                ax.set_title(f'V = {v}',size=11,weight='bold')
            ax.set_xticks(range(6),range(2,8))
            ax.set_yticks(range(8),[2**k for k in range(8)])
            ax.tick_params(length=0,labelsize=8,labelleft=(j==0))
            ax.spines[:].set_visible(False)
            if not j:
                ax.set_ylabel(task+'    ·    τΔ',weight='bold',size=10)
    fig.text(.525,.14,'Number of spins N',ha='center')
    cbar = fig.colorbar(im, cax=fig.add_axes([.30,.065,.45,.024]), orientation='horizontal',
                        extend='both',ticks=[-3,-2,-1,0,1,2,3])
    cbar.ax.tick_params(labelsize=8)
    cbar.ax.set_title('(Simulation − paper) / tolerance',size=9)
    fig.savefig(output,dpi=145)
    plt.close(fig)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('csv',type=Path)
    ap.add_argument('output',type=Path)
    args = ap.parse_args()
    with args.csv.open(newline='') as stream:
        draw(list(csv.DictReader(stream)), args.output)
