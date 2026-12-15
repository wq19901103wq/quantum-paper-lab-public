#!/usr/bin/env python3
"""Independent standard-form CSS logical basis for the Lahiri gross code."""
import argparse,csv,hashlib,json
from pathlib import Path
import lahiri_automorphisms as aff,lahiri_gross_basis as gross
import lahiri_incidence as inc,lahiri_logical as log,lahiri_rowspace as row
N=gross.N;K=12;ID=[1<<i for i in range(K)]
URL="https://github.com/qLDPCOrg/qLDPC/blob/b1c8df6f043fa77b31385352ea32f8373876db8c/src/qldpc/codes/common.py"
SHA="791ee4393f797d6659290d9bd505444e176c01b572b585e122edd41d53b5c108"

def remap(m,s): return sum(1<<i for i,q in enumerate(s) if (m>>q)&1)
def unmap(m,s): return sum(1<<s[p] for p in aff.indices(m))

def standard_form(primary,secondary,n=N,expect=K):
    nat=list(range(n))
    r1,p1=log.rref(primary,nat); s1=set(p1)
    o1=[q for q in range(n) if q not in s1]+p1
    r2,p2=log.rref([remap(r,o1) for r in secondary],nat); s2=set(p2)
    o2=[q for q in range(n) if q not in s2]+p2
    final=[o1[q] for q in o2]
    h1=[remap(remap(r,o1),o2) for r in r1]
    h2=[remap(r,o2) for r in r2]
    rx,rz=len(p1),len(p2); k=n-rx-rz
    if expect is not None and k!=expect: raise ValueError("logical dimension")
    for r,rowv in enumerate(h1):
        for c in range(rx):
            if ((rowv>>(k+c))&1)!=(r==c): raise ValueError("X pivot block")
    for r,rowv in enumerate(h2):
        for c in range(rz):
            if ((rowv>>(k+rx+c))&1)!=(r==c): raise ValueError("Z pivot block")
    l1=[];l2=[]
    for i in range(k):
        zp=sum(1<<(k+rx+r) for r,rowv in enumerate(h2) if (rowv>>i)&1)
        xp=sum(1<<(k+r) for r,rowv in enumerate(h1) if (rowv>>i)&1)
        l1.append((1<<i)|zp); l2.append((1<<i)|xp)
    return ([unmap(m,final) for m in l1],[unmap(m,final) for m in l2],
            dict(column_order=final,rank_primary=rx,rank_secondary=rz))

def basis_checks(lx,lz,xs,zs):
    return dict(x_z_commute=all(not gross.joined_parity(x,z) for x in lx for z in zs),
                z_x_commute=all(not gross.joined_parity(z,x) for z in lz for x in xs),
                symplectic=log.pairing(lx,lz)==ID)

def relation(lx,lz,rx_,rz_,xr,xp,zr,zp,want_masks=False):
    xm=log.pairing(lx,rz_); zm=log.pairing(lz,rx_)
    xn=sum(not log.remainder(a^b,xr,xp) for a,b in zip(lx,rx_))
    zn=sum(not log.remainder(a^b,zr,zp) for a,b in zip(lz,rz_))
    out=dict(x_rows_same_coset=xn,z_rows_same_coset=zn,
             same_basis=xn==K and zn==K,
             transform_identity=xm==ID and zm==ID)
    if want_masks: out.update(X_in_ref=xm,Z_in_ref=zm)
    return out

def readout_from_masks(word,masks):
    b=gross.bitstring_bits(word)
    return "".join(str((m&b).bit_count()&1) for m in masks)

def evaluate():
    xs,zs=gross.checks(); bx,bz=gross.logical_basis()
    fi=tuple(gross.read_flip_literal()); flip=gross.bits(fi)
    if len(fi)!=30 or len(set(fi))!=30: raise ValueError("flip")
    bravyi=gross.bitstring_of(gross.syndrome(flip,bz))
    v=gross.verify_code(flip,xs,zs,bx,bz,gross.syndrome(flip,bz))
    if not (v["rank_x_ok"] and v["rank_z_ok"] and v["x_z_checks_commute"] and
            v["logical_x_commutes_z_checks"] and v["logical_z_commutes_x_checks"] and
            v["logical_symplectic_dual"] and v["flip_commutes_z_checks"]):
        raise ValueError("input code")
    lx,lz,meta=standard_form(xs,zs)
    z_first,x_second,smeta=standard_form(zs,xs)
    sx,sz=x_second,z_first
    ck1=basis_checks(lx,lz,xs,zs); ck2=basis_checks(sx,sz,xs,zs)
    if not (all(ck1.values()) and all(ck2.values())): raise ValueError("basis")
    src=gross.syndrome(flip,lz); out=gross.bitstring_of(src)
    ssrc=gross.syndrome(flip,sz); sout=gross.bitstring_of(ssrc)
    dp=log.difference(out,gross.TARGET); db=log.difference(out,bravyi)
    sdp=log.difference(sout,gross.TARGET); sdb=log.difference(sout,bravyi)
    nat=list(range(N)); xr,xp=log.rref(xs,nat); zr,zp=log.rref(zs,nat)
    rb=relation(lx,lz,bx,bz,xr,xp,zr,zp,True)
    rbs=relation(sx,sz,bx,bz,xr,xp,zr,zp,True)
    if (readout_from_masks(bravyi,rb["Z_in_ref"])!=out or
            readout_from_masks(bravyi,rbs["Z_in_ref"])!=sout):
        raise ValueError("readout prediction")
    cands=[]
    for name,order,keep in log.candidates():
        cx,cz=log.canonical(xs,zs,order,keep)
        rp=relation(lx,lz,cx,cz,xr,xp,zr,zp)
        rs=relation(sx,sz,cx,cz,xr,xp,zr,zp)
        cands.append(dict(candidate=name,same_basis_primary=rp["same_basis"],
                          x_rows_match_primary=rp["x_rows_same_coset"],
                          z_rows_match_primary=rp["z_rows_same_coset"],
                          same_basis_css_swap=rs["same_basis"]))
    trans=inc.transversal(xs,zs)
    if len(trans)!=144 or len(set(trans))!=144: raise ValueError("automorphisms")
    rsp=all(row.row_space_preserved(p,xs) and row.row_space_preserved(p,zs) for p in trans)
    rank_ok=dual_ok=coset_ok=read_ok=True; hist={}
    for p in trans:
        cols=aff.action(p,lx,lz); rk=gross.rank_gf2(cols)
        rank_ok&=(rk==K)
        if rk==K:
            zcols=[gross.syndrome(aff.permute(z,p),lx) for z in lz]
            dual_ok&=(zcols==gross.transpose_matrix(gross.invert_matrix(cols,K),K))
        else: zcols=[0]*K; dual_ok=False
        for i in range(K):
            if log.remainder(aff.permute(lx[i],p)^log.combine(cols[i],lx),xr,xp): coset_ok=False
            if log.remainder(aff.permute(lz[i],p)^log.combine(zcols[i],lz),zr,zp): coset_ok=False
        w=gross.syndrome(aff.permute(flip,p),lz)
        read_ok&=(w==aff.act(cols,src))
        t=gross.bitstring_of(w); hist[t]=hist.get(t,0)+1
    if not (rsp and rank_ok and dual_ok and coset_ok and read_ok):
        raise ValueError("automorphism validation")
    tb=gross.bitstring_bits(gross.TARGET)
    hr=[dict(bitstring=s,count=hist[s],
             hamming=(gross.bitstring_bits(s)^tb).bit_count()) for s in sorted(hist)]
    mh=min(r["hamming"] for r in hr); ex=hist.get(gross.TARGET,0)
    def rowv(metric,ref,calc,delta,source):
        return dict(metric=metric,reference=ref,calculated=calc,delta=delta,
                    tolerance=0,source=source)
    rows=[rowv("primary_readout_vs_paper",gross.TARGET,out,dp["hamming"],
               "2611.18504v2 Table I p6"),
          rowv("primary_readout_vs_bravyi",bravyi,out,db["hamming"],
               "Bravyi 2308.07915v2 eq(16), Table 7"),
          rowv("bravyi_vs_paper",gross.TARGET,bravyi,
               log.difference(bravyi,gross.TARGET)["hamming"],"Bravyi reference"),
          rowv("css_swap_readout_vs_paper",gross.TARGET,sout,sdp["hamming"],
               "local CSS-order diagnostic"),
          rowv("css_swap_readout_vs_bravyi",bravyi,sout,sdb["hamming"],
               "local CSS-order diagnostic"),
          rowv("automorphism_min_hamming_local",0,mh,mh,"144 automorphisms; local extension"),
          rowv("automorphism_target_matches_local",1,ex,ex-1,"144 automorphisms; local extension")]
    paths=[Path(__file__),Path(gross.__file__),Path(log.__file__),Path(row.__file__),
           Path(inc.__file__),Path(aff.__file__),gross.SCRIPT]
    res=dict(
        scope="Lahiri gross code standard-form CSS logical basis diagnostic",
        paper_url="https://arxiv.org/pdf/2611.18504v2#page=6",
        flip_url="https://arxiv.org/pdf/2611.18504v2#page=21",
        bravyi_url="https://arxiv.org/pdf/2308.07915v2",
        upstream_url=URL,upstream_sha256=SHA,author_disclosed_upstream=False,
        paper_reproduced=False,reproduction_status="diagnostic-only",
        target=gross.TARGET,bravyi_bits=bravyi,
        bravyi_paper_difference=log.difference(bravyi,gross.TARGET),
        flip=list(fi),input_checks=v,
        input_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
        standard_form=dict(
            css_order="XZ",logical_x_int=lx,logical_z_int=lz,
            bit_order="LSB is physical qubit 0",column_order=meta["column_order"],
            logical_dimension=K,rank_x=meta["rank_primary"],rank_z=meta["rank_secondary"],
            readout=out,readout_vs_paper=dp,readout_vs_bravyi=db,
            validity=ck1,basis_vs_bravyi=rb),
        css_swap_diagnostic=dict(
            css_order="ZX",logical_x_int=sx,logical_z_int=sz,
            column_order=smeta["column_order"],readout=sout,
            readout_vs_paper=sdp,readout_vs_bravyi=sdb,validity=ck2,
            basis_vs_bravyi=rbs),
        sixteen_candidates=cands,primary_same_basis_as_bravyi=rb["same_basis"],
        css_swap_same_basis_as_bravyi=rbs["same_basis"],
        primary_same_basis_candidates=[r["candidate"] for r in cands if r["same_basis_primary"]],
        css_swap_same_basis_candidates=[r["candidate"] for r in cands if r["same_basis_css_swap"]],
        automorphisms=dict(count=len(trans),rowspaces_preserved=bool(rsp),
            all_actions_invertible=bool(rank_ok),all_z_actions_dual=bool(dual_ok),
            all_cosets_restored=bool(coset_ok),all_flip_readouts_match=bool(read_ok),
            distinct_readouts=len(hr),readout_histogram=hr,
            target_exact_matches=ex,target_reachable=ex>0,minimum_hamming=mh),
        comparisons=rows,
        limitations=["Authors did not disclose qLDPC or their ordered logical operators",
                     "Standard-form basis is not asserted to be the author's basis",
                     "Automorphism target hits are local extensions, not paper conditions",
                     "No circuit resource or fault-tolerance reproduction"])
    return res,rows

def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output",required=True,type=Path)
    a=ap.parse_args(argv); res,rows=evaluate()
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open("w",encoding="utf-8",newline="\n") as f:
        f.write(json.dumps(res,ensure_ascii=False,indent=2)+"\n")
    with a.output.with_name("comparison.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader(); w.writerows(rows)
    print(json.dumps({"readout":res["standard_form"]["readout"],
        "css_swap_readout":res["css_swap_diagnostic"]["readout"],
        "paper_hamming":res["standard_form"]["readout_vs_paper"]["hamming"],
        "bravyi_hamming":res["standard_form"]["readout_vs_bravyi"]["hamming"],
        "same_basis_bravyi":res["primary_same_basis_as_bravyi"],
        "same_basis_candidates":len(res["primary_same_basis_candidates"]),
        "automorphism_target_matches":res["automorphisms"]["target_exact_matches"],
        "automorphism_min_hamming":res["automorphisms"]["minimum_hamming"]},ensure_ascii=False))
if __name__=="__main__": main()
