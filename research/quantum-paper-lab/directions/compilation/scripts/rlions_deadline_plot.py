"""按基线编译耗时排列 100 道 QV6 题，同时展示最快一批与首批按时比例。"""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def plot(folder):
    """相同横坐标代表同一题，每题每条批次记录等概率排在第一位。"""
    with (folder/'comparison.csv').open() as f:
        rows = [r for r in csv.DictReader(f) if r['mode'] == 'matched']
    rows.sort(key=lambda r: float(r['heuristic_s']))
    x = np.arange(1, len(rows)+1)
    time = 1000*np.array([float(r['heuristic_s']) for r in rows])
    first = 1000*np.array([float(r['fastest_s']) for r in rows])
    share = np.array([int(r['eligible_first'])/int(r['batches']) for r in rows])
    if not np.array_equal(share == 0, first > time):
        raise ValueError('First-batch counts disagree with durations')
    blue, green, orange, dark = '#305692', '#017568', '#bc4c22', '#223648'
    fig, (ax, bx) = plt.subplots(2, 1, sharex=True, figsize=(10, 6.6),
                                 gridspec_kw={'height_ratios': [1.65, 1]})
    fig.subplots_adjust(left=.095, right=.97, top=.79, bottom=.115, hspace=.165)
    fig.text(.095,.922, 'Can the first search batch finish in time?', size=18, weight='bold', color=dark)
    fig.text(.095,.866, f'On {(first > time).sum()} of {len(x)} circuits, even the fastest recorded batch took longer than the heuristic.',
             color=dark, size=11)
    ax.plot(x,time, color=blue, lw=2, label='Heuristic compile time')
    ax.scatter(x[first > time],first[first > time], color=orange, s=19, label='Fastest batch late')
    ax.scatter(x[first <= time],first[first <= time], color=green, s=19, label='Fastest batch on time')
    ax.set_yscale('log')
    ax.set_yticks([30, 50, 100, 200, 500, 1000, 4000], labels=[30, 50, 100, 200, 500, 1000, 4000])
    ax.set_ylim(25, 5400)
    ax.set_ylabel('Time (ms, log scale)')
    ax.axhline(100,ls='--',lw=1,c='#65788b')
    ax.text(2,115,'Table II budget',color='#516475',size=9)
    ax.legend(loc='upper left', ncol=3, frameon=False, fontsize=9)
    ax.annotate(f'{time[-1]:,.0f} ms', (x[-1],time[-1]), xytext=(-8,-4), textcoords='offset points',
                ha='right', va='center', color=blue)
    bx.bar(x,share*100, color=green, width=.8)
    bx.scatter(x[share == 0], np.zeros((share==0).sum()), color=orange, s=12)
    bx.set_yticks([0, 25, 50, 75, 100], labels=['0%', '25%', '50%', '75%', '100%'])
    bx.set_ylim(-4, 105)
    bx.set_ylabel('First batch on time')
    bx.set_xlabel('QV6 circuit rank by heuristic compile time')
    bx.set_xticks([1, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100])
    bx.set_xlim(0,101)
    for a in (ax, bx):
        a.spines[['right','top']].set_visible(False)
        a.spines[['bottom','left']].set_color('#a2acb5')
        a.tick_params(which='both', length=2, labelsize=9)
        a.grid(axis='y',color='#e4ebef',lw=.75)
        a.set_axisbelow(True)
    fig.savefig(folder/'comparison.png', dpi=150)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    plot(parser.parse_args().folder)
