"""Plot the comparison from the archived or recomputed CSV."""
from pathlib import Path
import sys
import numpy as np
import matplotlib.pyplot as plt
from read_birnbaum_delay import HALF

if __name__ == '__main__':
    directory = Path(sys.argv[1])
    t,p,s,d,hit,ink = np.loadtxt(directory/'comparison.csv',delimiter=',',skiprows=1).T
    fig,axes = plt.subplots(2,2,figsize=(10,5.8),sharex='col',sharey='row',
                            gridspec_kw={'height_ratios':[2,1]},layout='constrained')
    for i,limit in enumerate((180,1000)):
        top,bottom = axes[:,i]
        top.plot(t,p,lw=2.6,color='#105688',label='Fig. 6')
        top.plot(t,s,'--',lw=1.6,color='#e37816',label='Simulation')
        top.axhline(1,color='#444444',lw=.9,ls=':')
        top.set_title(('First crossing','Full delay range')[i],loc='left')
        bottom.axhspan(-HALF,HALF,color='#baeadb')
        bottom.plot(t,d,color='#105688',lw=1)
        bottom.scatter(t[ink==0],d[ink==0],s=13,color='#b03934',zorder=3)
        bottom.set_xlabel('Delay (ns)')
        for ax in (top,bottom):
            ax.set_xlim(0,limit)
            ax.spines[['top','right']].set_visible(False)
    axes[0,0].set_ylabel(r'$g^{(2)}_{yz}(\tau)$')
    axes[0,0].annotate('79.993 ns',xy=(80,1),xytext=(100,.58),
                      arrowprops={'arrowstyle':'->','color':'#404040'})
    axes[0,1].legend(frameon=False,loc='center right')
    axes[1,0].set_ylabel('Simulation − Fig. 6')
    fig.savefig(directory/'comparison.png',dpi=170)
