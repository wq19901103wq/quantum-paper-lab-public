"""AtomMovr Fig. 5c. Diagnose stalling while keeping the 30-round data intact."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]/'results'
PREV = ROOT/'atommovr-pairs-20261215'
TRACE = ROOT/'atommovr-rounds-20261216/trace.csv.gz'
SIZES = (4,16,36,64,100,144)


def classify(record, endpoint):
    states, empty, wrong, pairs, paths, moves = [
        list(map(int,record[key].split()))
        for key in ('states','empty','wrong','pairs','paths','moves')]
    for seq in (states,empty,wrong,pairs,paths,moves):
        if len(seq)!=60 or min(seq)<0:
            raise ValueError('invalid trajectory')
    if (empty[29],wrong[29])!=endpoint or not sum(endpoint):
        raise ValueError('mismatched round 30')
    # State IDs are assigned to distinct full arrays in encounter order, starting at 0.
    seen = {0:0}
    repeat = None
    for i, state in enumerate(states,1):
        if state > len(seen):
            raise ValueError('nonconsecutive IDs')
        if state in seen:
            if not repeat:
                repeat = (seen[state],i-seen[state])
        else:
            seen[state]=i
    start,period = repeat or (60,0)
    series = [0]+states
    if repeat and series[start:61-period]!=series[start+period:]:
        raise ValueError('state recurrence broken')
    if period==1 and any(len(set(seq[start:]))!=1 for seq in (pairs,paths,moves,empty,wrong)):
        raise ValueError('not fixed')
    if period==1:
        category = ('no_pair' if not pairs[-1] else 'no_path' if not paths[-1]
                    else 'no_move' if not moves[-1] else 'unchanged')
    else:
        category = 'cycle' if repeat else 'open'
    complete = [j+1 for j,(a,b) in enumerate(zip(empty,wrong)) if a+b==0]
    return category,start,period,complete


def analyze():
    with (PREV/'endpoints.csv').open() as f:
        endpoints = {(int(r['n_targets']),int(r['shot'])):
                     (int(r['vacant']),int(r['wrong_species'])) for r in csv.DictReader(f)}
    if set(endpoints)!={(n,j) for n in SIZES for j in range(1000)}:
        raise ValueError('bad endpoint set')
    with (PREV/'comparison.csv').open() as f:
        prior = {(r['algorithm'],int(r['n_targets'])):r for r in csv.DictReader(f)}
    trace = {}
    with gzip.open(TRACE,'rt',encoding='utf8') as f:
        for record in csv.DictReader(f):
            key = int(record['n']),int(record['shot'])
            if key in trace:
                raise ValueError('duplicate trace')
            trace[key] = classify(record,endpoints[key])
    if set(trace)!={key for key,x in endpoints.items() if sum(x)}:
        raise ValueError('missing failure')
    rows = []
    causes = Counter()
    for i,n in enumerate(SIZES):
        stats = Counter()
        starts = []
        for j in range(1000):
            if (n,j) not in trace:
                continue
            cause,start,period,complete = trace[n,j]
            stats[cause] += 1
            if period==1:
                starts.append(start)
            if (cause=='no_pair') != (60 in complete):
                raise ValueError('check late success classification')
            stats['extended_success'] += int(any(t>30 for t in complete))
            stats['round60_success'] += int(60 in complete)
            stats['earlier_success'] += int(any(t<30 for t in complete))
            if i<5 and (SIZES[i+1],j) not in trace:
                causes[cause]+=1
                stats['larger_success']+=1
        baseline = prior['NaiveParHung',n]
        inside = prior['InsideOut',n]
        success, author = int(baseline['local_successes']),int(baseline['author_successes'])
        if success+sum(stats[k] for k in ('no_pair','no_path','no_move','unchanged','cycle','open'))!=1000:
            raise ValueError('inconsistent margins')
        rows.append(dict(n=n,inside_paper=int(inside['author_successes']),
                         inside_local=int(inside['local_successes']),paper=author,local=success,
                         delta_pp=(success-author)/10,failed=1000-success,
                         **{k:stats[k] for k in ('no_pair','no_path','no_move','unchanged',
                             'cycle','open','earlier_success','extended_success','round60_success','larger_success')},
                         latest_fixed_round=max(starts,default=None)))
    return dict(paper_reproduced=False,shots_per_point=1000,simulation_count=len(trace),
                observed_rounds=60*len(trace),baseline_rounds=30,
                first_repeat_periods=dict(sorted(Counter(x[2] for x in trace.values()).items())),
                larger_size_recoveries=dict(causes),by_size=rows,
                sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in (TRACE,PREV/'endpoints.csv',PREV/'comparison.csv')})


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    out = parser.parse_args().output
    data = analyze()
    out.parent.mkdir(exist_ok=True,parents=True)
    out.write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
    with out.with_name('comparison.csv').open('w',encoding='utf8',newline='') as f:
        w = csv.DictWriter(f,fieldnames=list(data['by_size'][0]),lineterminator='\n')
        w.writeheader()
        w.writerows(data['by_size'])
