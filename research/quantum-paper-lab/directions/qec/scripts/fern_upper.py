"""Fern & Whaley Eq. (4) and the Upper rows of Tables VII and VIII."""
import argparse
import csv
import json
import math
from pathlib import Path

from fern_bounds import CHANNELS, entropy_bits
from fern_whaley import channel_probs, threshold_percent

UPPER = [(8.3333,1.20752),(14.6447,1.20175),(16.6667,1.25163)]
LOWER = [(6.3767,.0005,1.00739,.00006),(11.280,.006,1.0166,.0004),
         (11.400,.003,1.0025,.0003)]


def residual(column,p):
    _,x,y,z = channel_probs(column,p)
    return x+y+z+math.sqrt(x*y)+math.sqrt(y*z)+math.sqrt(z*x)-.5


def calculate():
    rows,checks = [],[]
    for col,name in enumerate(CHANNELS):
        percent = threshold_percent(lambda p:residual(col,p),0.,.25)
        def entropy(t):
            return entropy_bits(channel_probs(col,t/100))
        for table,paper,local,tol,unit in (
                ('VII',UPPER[col][0],percent,5e-5,'percentage points'),
                ('VIII',UPPER[col][1],entropy(percent),5e-6,'bits')):
            rows.append(dict(table=table,method='Upper',channel=name,paper=paper,local=local,
                             delta=local-paper,unit=unit,tolerance=tol,passed=abs(local-paper)<=tol))
        p,dp,h,dh = LOWER[col]
        lo,hi = entropy(p-dp),entropy(p+dp)
        checks.append(dict(channel=name,printed_percent=p,printed_se_pp=dp,printed_entropy=h,
                           printed_se_bits=dh,substitution=entropy(p),delta_bits=entropy(p)-h,
                           endpoint_entropies=[lo,hi],overlap=max(lo,h-dh)<=min(hi,h+dh)))
    return dict(paper='arXiv:0708.1597v3',equation=4,paper_reproduced=False,
                upper_passed=sum(r['passed'] for r in rows),comparisons=rows,
                lower_simulated=False,printed_lower_diagnostic=checks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    path = parser.parse_args().output
    data = calculate()
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
    with path.with_name('comparison.csv').open('w',newline='') as f:
        rows = data['comparisons']
        w = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


if __name__=='__main__':
    main()
