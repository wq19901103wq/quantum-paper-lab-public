"""Plot Li Fig.5 marker means and standard deviations against replayed counts."""
import csv
from pathlib import Path
import sys
import matplotlib.pyplot as plt

folder = Path(sys.argv[1])
with (folder/'comparison.csv').open(encoding='utf-8') as stream:
    rows = list(csv.DictReader(stream))
fig, axes = plt.subplots(2,2,figsize=(10,6.8),sharex=True)
fig.subplots_adjust(hspace=.22,wspace=.23,top=.795,left=.088,right=.971,bottom=.095)
fig.text(.09,.938,'Parallel rearrangement   /   Fig. 5',fontsize=17,weight='bold',color='#192e46')
fig.text(.09,.89,'Li et al. (2025)    •    1,000 trials per geometry and size    •    Bars show one standard deviation',size=10)
for j, d in enumerate(('paper-square','paper-rect')):
    for i, panel in enumerate(('a','b')):
        ax = axes[i,j]
        pts = [r for r in rows if (r['panel'],r['dataset'])==(panel,d)]
        for key,sd,label,c,sym in [('paper','paper_sd','Paper markers','#1b4260','o'),
                                    ('local','local_sd','Local schedule','#bd4a24','s')]:
            ax.errorbar([int(r['N']) for r in pts],[float(r[key]) for r in pts],
                        yerr=[float(r[sd]) for r in pts],fmt=sym+'-',ms=4,mfc='white',
                        capsize=2,color=c,label=label,lw=1.2)
        ax.spines[['top','right']].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis='y',color='#d9e4eb',lw=.65)
        ax.set_ylim(bottom=0)
        if not i:
            ax.set_title(('Square source','Rectangular source')[j],loc='left',weight='bold',size=11)
        else:
            ax.set_xlabel('Target sites, N')
        if not j:
            ax.set_ylabel(('Steps','Displacement (sites)')[i])
axes[0,0].legend(loc='upper left',frameon=False,fontsize=9)
fig.savefig(folder/'comparison.png',dpi=145)
