#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lahiri gross 表 I：仅保持 CSS 行空间的物理重编号诊断（纯标准库，Py3.9+）。

对 X、Z 校验行空间各枚举全部重量≤6 码字（66 秩行基消元签名 + 全部≤3 元位置
子集分桶的 MITM），每个非零候选在行空间复核。若两行空间最小重量集合都恰为原
生成行，则保持行空间⟺保持行集合，完整归约到 lahiri_incidence 已完备证明的
144 个置换，固定 Bravyi 逻辑基读原 30 位 flip。

运行（在 directions/qec 下）：
    python3 -B scripts/lahiri_rowspace.py \
        --output results/lahiri-rowspace-20261215/metrics.json
"""
import argparse
import csv
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import lahiri_gross_basis as gross
import lahiri_automorphisms as affine
import lahiri_incidence as incidence

MAXW = 6


def low_weight_codewords(rows, n):
    """Return {mask: weight} for every nonzero codeword of weight<=MAXW.

    签名=单比特向量对行基的消元余项；枚举全部≤3 元位置子集后做零签名与
    1+3/2+2/2+3/3+3 碰撞。重量≤6 码字总能拆成两个≤3 元部分，故完备。
    """
    basis = affine.row_basis(rows)
    sig = [affine.remainder(1 << q, basis) for q in range(n)]
    singles, pairs, triples = defaultdict(list), defaultdict(list), defaultdict(list)
    for a in range(n):
        sa = sig[a]
        singles[sa].append(1 << a)
        for b in range(a + 1, n):
            m2 = (1 << a) | (1 << b)
            sb = sa ^ sig[b]
            pairs[sb].append(m2)
            for c in range(b + 1, n):
                triples[sb ^ sig[c]].append(m2 | (1 << c))
    found = {}

    def add(mask):
        w = mask.bit_count()
        if 0 < w <= MAXW and affine.remainder(mask, basis) == 0:
            found[mask] = w

    for s, ms in singles.items():
        if s == 0:
            for m in ms:
                add(m)
    for s, ms in pairs.items():
        if s == 0:
            for m in ms:
                add(m)
    for s, ms in triples.items():
        if s == 0:
            for m in ms:
                add(m)
    for ms in pairs.values():
        for i in range(len(ms) - 1):
            for j in range(i + 1, len(ms)):
                if not (ms[i] & ms[j]):
                    add(ms[i] | ms[j])
    for ms in triples.values():
        for i in range(len(ms) - 1):
            for j in range(i + 1, len(ms)):
                if not (ms[i] & ms[j]):
                    add(ms[i] | ms[j])
    for s, ms2 in pairs.items():
        for m2 in ms2:
            for m3 in triples.get(s, ()):
                if not (m2 & m3):
                    add(m2 | m3)
    for s, ms1 in singles.items():
        for m1 in ms1:
            for m3 in triples.get(s, ()):
                if not (m1 & m3):
                    add(m1 | m3)
    return found


def row_space_preserved(perm, rows):
    rk = gross.rank_gf2(rows)
    return gross.rank_gf2(rows + [affine.permute(r, perm) for r in rows]) == rk


def low_weight_stats(rows, n):
    found = low_weight_codewords(rows, n)
    byw = {}
    for m, w in found.items():
        byw.setdefault(w, []).append(m)
    minw = min(byw) if byw else None
    gen = set(rows)
    w6 = set(byw.get(6, ()))
    eq = bool(minw == 6 and len(w6) == len(gen) and w6 == gen)
    stats = {
        "min_weight": minw,
        "weight_histogram": {str(w): len(ms) for w, ms in sorted(byw.items())},
        "weight6_count": len(w6),
        "generator_row_count": len(gen),
        "minimum_weight_set_equals_generators": eq,
    }
    minset = set(m for m, w in found.items() if w == minw) if minw else set()
    return stats, minset


def stabilizer_image(n, xrows, zrows, image, budget):
    """row-structure 自同构搜索：源位置 0 送到目标位置 image（个体化版本）。"""
    adj, colors = incidence.tanner(n, xrows, zrows)
    left, right = list(colors), list(colors)
    left[0] = right[image] = 3
    found, nodes, cutoffs = [], 0, 0

    def visit(a, b):
        nonlocal nodes, cutoffs
        if nodes >= budget:
            cutoffs += 1
            return
        nodes += 1
        refined = incidence.refine(adj, a, b)
        if refined is None:
            return
        a, b = refined
        cells, targets = defaultdict(list), defaultdict(list)
        for q in range(n):
            cells[a[q]].append(q)
            targets[b[q]].append(q)
        choices = [(len(v), c) for c, v in cells.items() if len(v) > 1]
        if not choices:
            perm = tuple(targets[a[q]][0] for q in range(n))
            if not incidence.row_sets_preserved(perm, xrows, zrows):
                raise AssertionError("refinement leaf violates row multiset")
            found.append(perm)
            return
        _, color = min(choices)
        q = cells[color][0]
        fresh = max(max(a), max(b)) + 1
        for img in targets[color]:
            aa, bb = a[:], b[:]
            aa[q] = bb[img] = fresh
            visit(aa, bb)

    visit(left, right)
    return found, dict(nodes=nodes, budget=budget, cutoffs=cutoffs,
                       complete=cutoffs == 0)


def refine_by_low_weight(xs, zs, x_low, z_low, n, budget):
    """低重结构完整自同构群（0 的像逐位取并），再按原行空间复核筛选。"""
    fx, fz = sorted(x_low), sorted(z_low)
    found = {}
    search = dict(nodes=0, complete=True, budget=budget)
    remaining = budget
    for image in range(n):
        res, info = stabilizer_image(n, fx, fz, image, remaining)
        search["nodes"] += info["nodes"]
        search["complete"] = search["complete"] and info["complete"]
        remaining = max(1, remaining - info["nodes"])
        for p in res:
            if row_space_preserved(p, xs) and row_space_preserved(p, zs):
                found[p] = True
        if not info["complete"]:
            break
    return list(found), search


def evaluate(budget=20000):
    xs, zs = gross.checks()
    lx, lz = gross.logical_basis()
    flip = gross.bits(gross.read_flip_literal())
    source = gross.syndrome(flip, lz)
    target = gross.bitstring_bits(gross.TARGET)
    verification = gross.verify_code(flip, xs, zs, lx, lz, source)
    if not (verification["rank_x_ok"] and verification["rank_z_ok"] and all(
            verification[k] for k in verification
            if k not in ("rank_x_checks", "rank_z_checks", "flip_syndrome"))):
        raise AssertionError("Imported gross code is invalid")

    stats, reduced, low_sets = {}, True, {}
    for name, rows in (("X", xs), ("Z", zs)):
        ls, minset = low_weight_stats(rows, gross.N)
        stats[name] = ls
        low_sets[name] = minset
        reduced = reduced and ls["minimum_weight_set_equals_generators"]

    histogram, witnesses = {}, {}
    group = {"reduction_certified": bool(reduced)}
    if reduced:
        trans = incidence.transversal(xs, zs)
        all_pres = True
        for p in trans:
            all_pres = all_pres and row_space_preserved(p, xs) \
                and row_space_preserved(p, zs)
            moved = affine.permute(flip, p)
            word = gross.syndrome(moved, lz)
            histogram[word] = histogram.get(word, 0) + 1
            witnesses.setdefault(word, dict(
                permutation=list(p), flip_support=sorted(affine.indices(moved))))
        group.update(order=len(trans), complete=True,
                     all_preserve_rowspaces=bool(all_pres),
                     transversal="144 row-set-complete transversal")
    else:
        keep, search = refine_by_low_weight(xs, zs, low_sets["X"], low_sets["Z"],
                                            gross.N, budget)
        for p in keep:
            moved = affine.permute(flip, p)
            word = gross.syndrome(moved, lz)
            histogram[word] = histogram.get(word, 0) + 1
            witnesses.setdefault(word, dict(
                permutation=list(p), flip_support=sorted(affine.indices(moved))))
        group.update(order=len(keep) if search["complete"] else None,
                     lower_bound=len(keep), complete=bool(search["complete"]),
                     search=search)

    exact = histogram.get(target, 0)
    min_hamming = min((w ^ target).bit_count() for w in histogram)
    rows = [
        dict(metric="logical_bitstring_identity", reference=gross.TARGET,
             calculated=gross.bitstring_of(source),
             delta=(source ^ target).bit_count(), tolerance=0,
             passed=gross.bitstring_of(source) == gross.TARGET,
             source="2611.18504v2 Table I p6"),
        dict(metric="rowspace_min_hamming", reference=0, calculated=min_hamming,
             delta=min_hamming, tolerance=0, passed=min_hamming == 0,
             source="local css-rowspace diagnostic"),
        dict(metric="exact_rowspace_hits", reference=1, calculated=exact,
             delta=exact - 1, tolerance=0, passed=exact >= 1,
             source="local css-rowspace diagnostic"),
        dict(metric="rowspace_group_order", reference=144, calculated=group["order"],
             delta=(group["order"] or 0) - 144, tolerance=0,
             passed=group["order"] == 144,
             source="min-weight reduction + incidence complete row-set group"),
        dict(metric="minimum_weight_set_equals_generators", reference=True,
             calculated=bool(reduced), delta=0, tolerance=0,
             passed=bool(reduced), source="both X and Z row spaces"),
    ]
    result = dict(
        scope="任意保持 X、Z 校验行空间的物理重编号（不预设保持行集合），在固定 "
              "Bravyi 逻辑基下能否把 v2 附录 30 位 flip 读成表 I 的 010101000000；"
              "纯 GF(2)/整数、容差 0 的离线诊断。",
        paper_url="https://arxiv.org/pdf/2611.18504v2#page=6",
        flip_url="https://arxiv.org/pdf/2611.18504v2#page=21",
        logical_basis_url="https://arxiv.org/pdf/2308.07915v2",
        paper_reproduced=False, reproduction_status="diagnostic-only",
        posthoc_basis_change=False, fixed_basis=True,
        source=gross.bitstring_of(source), target=gross.TARGET,
        gf2_verification=verification,
        low_weight=stats, reduction_certified=bool(reduced),
        group=group, min_hamming=min_hamming, exact_matches=exact,
        target_reachable=(target in histogram), source_orbit_size=len(histogram),
        readouts=[dict(bitstring=gross.bitstring_of(w), count=histogram[w],
                       hamming=(w ^ target).bit_count())
                  for w in sorted(histogram)],
        witnesses={gross.bitstring_of(w): witnesses[w] for w in witnesses
                   if (w ^ target).bit_count() == min_hamming},
        comparisons=rows,
        input_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in (Path(__file__), Path(gross.__file__),
                                Path(affine.__file__), Path(incidence.__file__),
                                gross.SCRIPT)},
        limitations=[
            "X/Z 互换与逻辑读出重定义不在范围内",
            "作者完整有序逻辑算符未取得，不能判定论文标签有误",
            "结果不是表 I 目标态复现；物理重编号后的命中为本地扩展"],
    )
    return result, rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--node-budget", type=int, default=20000)
    args = parser.parse_args(argv)
    if args.node_budget < 1:
        parser.error("--node-budget must be positive")
    result, rows = evaluate(args.node_budget)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with args.output.with_name("comparison.csv").open(
            "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({k: result[k] for k in (
        "source", "reduction_certified", "min_hamming", "exact_matches",
        "target_reachable", "source_orbit_size")}, ensure_ascii=False))
    print(json.dumps({"group_order": result["group"]["order"],
                      "group_complete": result["group"]["complete"]}))


if __name__ == "__main__":
    main()
