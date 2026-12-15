"""Plot Fig. 6, 7, 10 paper markers against the full-budget replay."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D


def plot(source, output):
    with source.open() as f:
        data = list(csv.DictReader(f))
    titles = {'gn_paper':'10    GN 41 × 41', 'gn81':'10    GN 81 × 81',
              'roi':'6    ROI r = 5','roi2':'6    ROI r = 2',
              'wiener3':'7    Wiener 3', 'wiener10':'7    Wiener 10',
              'wiener35':'7    Wiener 35','unsupervised':'7    Unsupervised Wiener'}
    colors = ['#15608a','#c85218']
    fig, axes = plt.subplots(2, 4, figsize=(14,7), sharex=True)
    for ax, (name,title) in zip(axes.flat,titles.items()):
        for kind,color in zip(('empty','occupied'),colors):
            r = [v for v in data if v['kind']==kind and v['method']==name]
            if len(r) != 12:
                raise ValueError('expected 12 exposures')
            vis = [v for v in r if v['visibility']=='visible']
            ax.plot([int(v['exposure_ms']) for v in vis],[float(v['paper']) for v in vis],
                    c=color,lw=1.6)
            if len(vis)<len(r):
                tail = r[len(vis)-1:]
                ax.plot([int(v['exposure_ms']) for v in tail],[float(v['paper']) for v in tail],
                        c=color,lw=1.4,ls=':')
            ax.scatter([int(v['exposure_ms']) for v in r],[float(v['local']) for v in r],
                       s=26,edgecolors=color,facecolors='white',zorder=4)
        ax.set_title('Fig. '+title,loc='left',fontsize=11,weight='bold')
        ax.set_ylim(0,2600 if name=='roi2' else 900)
        ax.set_xticks([5,20,40,60,80])
        ax.grid(axis='y',alpha=.25)
        ax.spines[['top','right']].set_visible(False)
    fig.subplots_adjust(top=.81,bottom=.14,left=.07,right=.985,wspace=.32,hspace=.33)
    fig.text(.07,.93,'Reconstruction variance across 12 exposures',fontsize=19,weight='bold')
    fig.text(.07,.88,'100 test images per exposure    /    1,600 sites per image    /    ROI r = 2 uses a taller scale',fontsize=11)
    fig.supxlabel('Exposure (ms)',y=.04)
    fig.supylabel('Variance (photoelectrons²)',x=.012)
    fig.legend(handles=[Line2D([],[],color=c,label=l) for c,l in zip(colors,['Empty','Occupied'])]
               + [Line2D([],[],c='#344257',label='Paper'),Line2D([],[],ls='',marker='o',
                  mfc='white',mec='#344257',label='Simulation'),
                  Line2D([],[],c='#344257',ls=':',label='Obscured or clipped path')],
               ncol=3,frameon=False,loc='upper right',bbox_to_anchor=(.995,.985))
    fig.savefig(output,dpi=140)
    plt.close(fig)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv',type=Path)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    plot(args.csv,args.output)
