"""Offline BB72 nine-point fixed-budget comparison, standard library only."""
import argparse
from collections import Counter
import csv
import json
from math import isfinite
from pathlib import Path
import graphqec_band as band
from graphqec_neighbor import COMMIT, SHA

REF = {
 .0035: (1343,8348,.0014599210045908584,7),
 .004: (2267,13825,.002429495345107946,8),
 .0045: (3876,23560,.004176529463136125,9),
 .005: (6116,37034,.006646518870959517,10),
 .0055: (9036,54814,.010003523067172837,11),
 .006: (13015,79020,.014767088175157206,12),
 .0065: (17272,104768,.020104759401624483,13),
 .007: (22683,136542,.027129663915034408,14),
 .0075: (28754,173205,.03594316074349674,15)}
CONFIG = dict(
 code=dict(code_type="ETHBBCode",profile_name="[[72,12,6]]",check_basis="Z"),
 decoder=dict(name="BPOSD",max_iter=3000,osd_order=10),
 dataset=dict(error_range=[.001,.0075,14],rmax_range=5,seed=424242),
 distributed=dict(type="slurm",partition=None,account=None,ntasks_per_node=8,cpus_per_task=16,job_name="BPOSD_BB72_Acc",array_parallelism=16),
 metrics=dict(benchmark="acc",num_fails_required=1000,chunk_size=10000,batch_size=25))

def finite_tree(x):
    if isinstance(x,float) and not isfinite(x):
        raise ValueError("nonfinite input")
    if isinstance(x,dict):
        for v in x.values(): finite_tree(v)
    if isinstance(x,list):
        for v in x: finite_tree(v)

def archive_name(p):
    """Stable logical source, independent of the location of a replay."""
    if p <= .0045:
        return "graphqec-band-20261215/raw"
    if p == .005:
        return "graphqec-band-20261215/locked"
    if p == .0055:
        return "graphqec-neighbor-20261215/raw"
    if p == .0075:
        return "graphqec-bposd-budget-20261211"
    return "graphqec-tail-20261215/raw"

def validate(folder, expected, versions):
    folder=Path(folder)
    run=band.read(folder/"run.json")
    data=band.read(folder/"metrics.json")
    finite_tree(run)
    finite_tree(data)
    if (run["status"]!="passed" or run["commit"]!=COMMIT or
        run["source_csv_sha256"]!=SHA or run["config"]!=CONFIG or
        (run["stim"],run["ldpc"])!=versions):
        raise ValueError("incomplete run or configuration/source/version mismatch")
    if [r["p"] for r in data["records"]]!=list(expected):
        raise ValueError("missing, duplicate or unexpected point")
    out=[]
    for row in data["records"]:
        for k in ("shots","author_shots","failed_shots","failed_qubits","author_failed_shots","author_failed_qubits"):
            if type(row[k]) is not int or row[k]<0: raise ValueError("integer count")
        f,t,center,line=REF[row["p"]]
        if (row["author_failed_shots"],row["author_failed_qubits"],row["author_per_round"])!=(f,t,center):
            raise ValueError("author CSV mismatch")
        if any(type(r["seed"]) is not int for r in row["ranks"]): raise ValueError("seed type")
        result=band.compare(row)
        if "difference" in row and abs(row["difference"]-result["difference"])>1e-15:
            raise ValueError("stored difference mismatch")
        streams=[]
        for rank,r in enumerate(row["ranks"]):
            h=r["wrong_bits_histogram"]
            n=sum(h)
            total=sum(i*c for i,c in enumerate(h))
            ss=sum(i*i*c for i,c in enumerate(h))
            rate,se=band.rate_and_se(n,total,ss)
            streams.append(dict(rank=rank,seed=r["seed"],shots=n,failed_shots=n-h[0],failed_qubits=total,sum_squared_wrong_bits=ss,per_round=rate,se=se))
        result.update(stim=versions[0],ldpc=versions[1],first_seed=424242,author_csv_line=line,source=archive_name(row["p"]),paper_reproduced=False)
        out.append((result,streams))
    return out

def summary(rows):
    return dict(points=len(rows),shots=sum(r["shots"] for r in rows),author_shots=sum(r["shots"] for r in rows),verdict_counts=dict(Counter(r["verdict"] for r in rows)),max_absolute_difference=max(abs(r["difference"]) for r in rows))

def calculate(raw=band.ROOT/"graphqec-tail-20261215/raw", low=band.BAND/"raw", locked=band.BAND/"locked", neighbor=band.ROOT/"graphqec-neighbor-20261215/raw", high=band.HIGH):
    panel=[(low,[.0035,.004,.0045],("1.16.0","2.4.1")),(locked,[.005],("1.15.0","2.3.6")),(neighbor,[.0055],("1.15.0","2.3.6")),(raw,[.006,.0065,.007],("1.15.0","2.3.6")),(high,[.0075],("1.16.0","2.4.1"))]
    pairs=[pair for folder,points,version in panel for pair in validate(folder,points,version)]
    rows=[r for r,_ in pairs]
    groups={}
    for version in sorted({(r["stim"],r["ldpc"]) for r in rows}):
        selected=[r for r in rows if (r["stim"],r["ldpc"])==version]
        groups["stim="+version[0]+",ldpc="+version[1]]=dict(rates=[r["p"] for r in selected],**summary(selected))
    return dict(paper_reproduced=False,paper="2502.19971v2",records=rows,
      streams=[dict(p=r["p"],stim=r["stim"],ldpc=r["ldpc"],**s) for r,ss in pairs for s in ss],
      summary=summary(rows),by_version=groups,source_csv_sha256=SHA,author_commit=COMMIT,
      source_locator="full_acc_results.csv header-inclusive lines 7-15",
      formula="K=wrong logical bits per shot; q=T/(12N); L=(1-(1-2q)^(1/6))/2",
      uncertainty="Shot-cluster delta SE from K moments; author SE extrema from block/bit totals; narrow/wide=3*hypot(local_se,author_se_min/max), via graphqec_band.compare.",
      boundary="0<=T<6N; N=80000; eight seeds 424242..424249 each 10000 shots. Equality to either bound is undetermined.",
      limitations=["Nine of fourteen author configuration points only; five lower points need multiple chunks; published p>=.008 is outside configuration.","Mixed versions identified per point. Summaries are descriptive, no joint independence assumption or pooled rate.","Fixed budgets do not reconstruct distributed-time/failure-count stopping.","BP+OSD baseline only, no neural training or full-paper reproduction."])

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name,default in dict(raw=band.ROOT/"graphqec-tail-20261215/raw",low=band.BAND/"raw",locked=band.BAND/"locked",neighbor=band.ROOT/"graphqec-neighbor-20261215/raw",high=band.HIGH).items():
        parser.add_argument("--"+name,type=Path,default=default)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    result=calculate(args.raw,args.low,args.locked,args.neighbor,args.high)
    payload=json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(payload,encoding="utf-8",newline="\n")
    with args.output.with_name("comparison.csv").open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=result["records"][0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["records"])

if __name__=="__main__": main()
