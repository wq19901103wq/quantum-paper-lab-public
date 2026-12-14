#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lahiri & Marquardt v2 表 I gross 码逻辑基诊断（纯标准库、无 Stim、Py3.9 兼容）。

独立做三件事：
  1. GF(2) 验证附录 30 位 flip 与 Bravyi 式 (16)/表 7 逻辑基的稳定子、辛对偶与读数；
  2. 穷举两物理块共同的 12×6 平移与逻辑位重排，判断能否解释 010101000000；
  3. 在原始固定顺序下，求保持稳定子与逻辑辛对偶关系的最短逻辑 CNOT 基变换
     （给出 M、逆转置 M^{-T} 与核验）。

旧脚本常量用 ast.literal_eval 从 scripts/lahiri_gross.py 读取，不使用 Stim。
运行（在 directions/qec 下）：
    python3 -B scripts/lahiri_gross_basis.py --output results/lahiri-gross-basis-20261215/metrics.json
"""

import argparse
import ast
import csv
import hashlib
import json
from itertools import product
from pathlib import Path

QEC = Path(__file__).resolve().parent.parent
SCRIPT = QEC / "scripts" / "lahiri_gross.py"
BASELINE = QEC / "results" / "lahiri-gross-20261213" / "metrics.json"

N = 144
W = 12
TARGET = "010101000000"


def parity(value):
    return bin(value).count("1") & 1


def joined_parity(a, b):
    return bin(a & b).count("1") & 1


def bits(items):
    mask = 0
    for q in items:
        mask |= 1 << q
    return mask


def bitstring_of(mask, width=W):
    return "".join("1" if (mask >> i) & 1 else "0" for i in range(width))


def bitstring_bits(text):
    return bits(i for i, ch in enumerate(text) if ch == "1")


def block(i, j):
    return 6 * (i % 12) + j % 6


def make_block(a, b):
    def blk(i, j):
        return 6 * ((i + a) % 12) + ((j + b) % 6)

    return blk


def checks(blk=None):
    blk = blk or block
    xs, zs = [], []
    for i, j in product(range(12), range(6)):
        xs.append(
            bits(
                (
                    blk(i + 3, j),
                    blk(i, j + 1),
                    blk(i, j + 2),
                    72 + blk(i, j + 3),
                    72 + blk(i + 1, j),
                    72 + blk(i + 2, j),
                )
            )
        )
        zs.append(
            bits(
                (
                    blk(i, j - 3),
                    blk(i - 1, j),
                    blk(i - 2, j),
                    72 + blk(i - 3, j),
                    72 + blk(i, j - 1),
                    72 + blk(i, j - 2),
                )
            )
        )
    return xs, zs


def logical_basis(blk=None):
    """Bravyi 等 arXiv:2308.07915v2 式 (16)+表 7 的十二对逻辑算符。"""
    blk = blk or block
    f = [(i, 0) for i in (0, 1, 2, 3, 6, 7, 8, 9)] + [(i, 3) for i in (1, 5, 7, 11)]
    g = [(0, 4), (2, 3), (0, 2), (1, 2), (2, 1), (1, 0)]
    h = [(0, 3), (1, 3), (0, 2), (0, 1), (1, 1), (0, 0)]
    ns = [(0, 0), (0, 1), (2, 1), (2, 5), (3, 2), (4, 0)]
    ms = [(0, 1), (0, 5), (1, 1), (0, 0), (4, 0), (5, 2)]

    def translate(a, b, shifts, sign):
        return [
            bits(
                72 * k + blk(i + sign * u, j + sign * v)
                for k, terms in enumerate((a, b))
                for u, v in terms
            )
            for i, j in shifts
        ]

    lx = translate(f, [], ns, 1) + translate(g, h, ns, 1)
    lz = translate(h, g, ms, -1) + translate([], f, ms, -1)
    return lx, lz


def rank_gf2(rows):
    basis = {}
    for row in rows:
        v = row
        while v:
            p = v.bit_length() - 1
            if p in basis:
                v ^= basis[p]
            else:
                basis[p] = v
                break
    return len(basis)


def invert_matrix(mask_rows, width):
    """GF(2) 逆矩阵（rows 为 12 位掩码），返回逆矩阵的 12 行掩码。"""
    n = len(mask_rows)
    aug = [mask_rows[i] | (1 << (width + i)) for i in range(n)]
    r = 0
    for c in range(width):
        sel = None
        for i in range(r, n):
            if (aug[i] >> c) & 1:
                sel = i
                break
        if sel is None:
            continue
        aug[r], aug[sel] = aug[sel], aug[r]
        for i in range(n):
            if i != r and ((aug[i] >> c) & 1):
                aug[i] ^= aug[r]
        r += 1
    if r != n:
        raise ValueError("singular logical-CNOT matrix")
    return [row >> width for row in aug]


def transpose_matrix(mask_rows, width):
    return [bits(i for i in range(width) if (mask_rows[i] >> j) & 1) for j in range(width)]


def read_flip_literal(path=SCRIPT):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "FLIP":
                    value = ast.literal_eval(node.value)
                    return tuple(value)
    raise ValueError("FLIP 常量未在 %s 中找到" % path)


def translated_flip(flip, a, b):
    blk = make_block(a, b)
    mask = 0
    for q in flip:
        k = q // 72
        r = q % 72
        mask |= 1 << (72 * k + blk(r // 6, r % 6))
    return mask


def syndrome(flip, lz):
    return bits(j for j, z in enumerate(lz) if joined_parity(flip, z))


def verify_code(flip, xs, zs, lx, lz, flip_syndrome):
    out = {
        "rank_x_checks": rank_gf2(xs),
        "rank_z_checks": rank_gf2(zs),
        "x_z_checks_commute": all(joined_parity(x, z) == 0 for x in xs for z in zs),
        "logical_x_commutes_z_checks": all(joined_parity(x, z) == 0 for x in lx for z in zs),
        "logical_z_commutes_x_checks": all(joined_parity(z, x) == 0 for z in lz for x in xs),
        "logical_symplectic_dual": all(
            joined_parity(lx[i], lz[j]) == (1 if i == j else 0) for i in range(W) for j in range(W)
        ),
        "flip_commutes_z_checks": all(joined_parity(flip, z) == 0 for z in zs),
        "flip_syndrome": bitstring_of(flip_syndrome),
    }
    out["rank_x_ok"] = out["rank_x_checks"] == 66
    out["rank_z_ok"] = out["rank_z_checks"] == 66
    return out


def shortest_cnot(v_mask, t_mask):
    common = v_mask & t_mask
    if not common:
        raise ValueError("没有共同为 1 的枢轴位，本数据不适用该最短构造")
    pivot = (common & -common).bit_length() - 1
    diff = v_mask ^ t_mask
    targets = [i for i in range(W) if (diff >> i) & 1]
    gates = [(pivot, b) for b in targets]
    return gates


def build_matrix(gates):
    m = [1 << i for i in range(W)]
    for control, target in gates:
        m[target] ^= m[control]
    return m


def matrix_rows_dict(rows, width=W):
    return {j: [1 if (rows[j] >> i) & 1 else 0 for i in range(width)] for j in range(width)}


def evaluate(script=SCRIPT, baseline=BASELINE):
    flip_literal = read_flip_literal(script)
    flip = bits(flip_literal)
    target = bitstring_bits(TARGET)
    script_sha = hashlib.sha256(script.read_bytes()).hexdigest()

    xs, zs = checks()
    lx, lz = logical_basis()
    synd = syndrome(flip, lz)
    v_check = verify_code(flip, xs, zs, lx, lz, synd)

    # 平移穷举（两物理块共同平移）。
    trans_records = []
    fixed = []
    distinct = {}
    for a in range(12):
        for b in range(6):
            blk = make_block(a, b)
            xt, zt = checks(blk)
            lxt, lzt = logical_basis(blk)
            ft = translated_flip(flip_literal, a, b)
            st = syndrome(ft, lzt)
            ok = (
                rank_gf2(xt) == 66
                and rank_gf2(zt) == 66
                and all(
                    joined_parity(lxt[i], lzt[j]) == (1 if i == j else 0)
                    for i in range(W)
                    for j in range(W)
                )
                and set(xt) == set(xs)
                and set(zt) == set(zs)
                and all(joined_parity(ft, z) == 0 for z in zs)
            )
            active = syndrome(ft, lz)
            fixed.append(
                dict(
                    a=a,
                    b=b,
                    bitstring=bitstring_of(active),
                    distance=bin(active ^ target).count("1"),
                    weight=bin(active).count("1"),
                )
            )
            trans_records.append(
                {
                    "a": a,
                    "b": b,
                    "valid_code": bool(ok),
                    "bitstring": bitstring_of(st),
                }
            )
            distinct.setdefault(st, 0)
            distinct[st] += 1
    distinct_items = [(bitstring_of(k), v) for k, v in distinct.items()]
    exact_matches = sum(v for k, v in distinct.items() if k == target)
    min_hamming = min(abs(bin(k).count("1") - bin(target).count("1")) for k in distinct)
    target_weight = bin(target).count("1")
    observed_weight = bin(next(iter(distinct))).count("1") if distinct else None
    raw_hamming = bin(synd ^ target).count("1")

    # 在固定逻辑基下，移动 flip 的支撑会改变读数。等重是允许任意重排的充要条件。
    equal = [row for row in fixed if row["weight"] == target_weight]
    witness = None
    if equal:
        first = equal[0]
        indices = {
            bit: iter([i for i, v in enumerate(first["bitstring"]) if v == bit]) for bit in "01"
        }
        order = [next(indices[bit]) for bit in TARGET]
        witness = dict(
            **first,
            source_index_for_each_target=order,
            reordered="".join(first["bitstring"][i] for i in order)
        )

    example_perm = None
    example_min_string = None
    if distinct:
        old_ones = [i for i in range(W) if (synd >> i) & 1]
        new_one_set = {i for i in range(W) if (target >> i) & 1}
        extra = next(i for i in range(W) if i not in new_one_set and i not in old_ones)
        new_ones = sorted(set(range(W)) & (new_one_set | {extra}))
        target_remaining = [i for i in range(W) if i not in new_ones]
        source_remaining = [i for i in range(W) if i not in old_ones]
        perm = dict(zip(old_ones, new_ones))
        perm.update(zip(source_remaining, target_remaining))
        example_perm = {str(k): v for k, v in sorted(perm.items())}
        example_min_string = bitstring_of(bits(perm[q] for q in old_ones))

    # 最短逻辑 CNOT 基变换。
    gates = shortest_cnot(synd, target)
    m = build_matrix(gates)
    m_inv = invert_matrix(m, W)
    m_inv_t = transpose_matrix(m_inv, W)
    m_acts = [parity(m[j] & synd) for j in range(W)]
    m_maps = bitstring_bits("".join("1" if b else "0" for b in m_acts)) == target

    lz1 = [0] * W
    for j in range(W):
        acc = 0
        for k in range(W):
            if (m[j] >> k) & 1:
                acc ^= lz[k]
        lz1[j] = acc
    lx1 = [0] * W
    for j in range(W):
        acc = 0
        for k in range(W):
            if (m_inv_t[j] >> k) & 1:
                acc ^= lx[k]
        lx1[j] = acc

    new_syndrome = syndrome(flip, lz1)
    symplectic_after = all(
        joined_parity(lx1[i], lz1[j]) == (1 if i == j else 0) for i in range(W) for j in range(W)
    )
    stab_after = all(joined_parity(x, z) == 0 for x in lx1 for z in zs) and all(
        joined_parity(z, x) == 0 for z in lz1 for x in xs
    )
    reads_target = new_syndrome == target

    # 与归档对照。
    baseline_text = baseline.read_text(encoding="utf-8")
    baseline_obj = json.loads(baseline_text)
    baseline_bits = baseline_obj.get("ideal", {}).get("bravyi_bits")
    archive_consistent = baseline_bits == v_check["flip_syndrome"]

    def compare(metric, reference, value, source="local"):
        delta = (
            sum(a != b for a, b in zip(value, reference))
            if isinstance(value, str)
            else value - reference
        )
        return dict(
            metric=metric,
            reference=reference,
            calculated=value,
            delta=delta,
            tolerance=0,
            passed=value == reference,
            source=source,
        )

    rows = [
        compare("logical_bitstring", TARGET, bitstring_of(synd), "v2 Table I (Hamming)"),
        compare(
            "bravyi_bits_archive_consistent", baseline_bits, bitstring_of(synd), "archive (Hamming)"
        ),
        compare("weight", target_weight, observed_weight),
        compare("translation_exact_match", True, exact_matches > 0),
        compare("min_hamming_after_rearrangement", 0, min_hamming),
        compare("distinct_bitstrings_under_translation", 1, len(distinct)),
        compare("fixed_basis_min_hamming", 0, min(r["distance"] for r in fixed)),
        compare("fixed_basis_permutation_possible", True, bool(equal)),
        compare("cnot_gates", raw_hamming, len(gates), "Hamming lower bound"),
        compare("m_maps_syndrome_to_target", True, m_maps),
        compare("symplectic_after_cnot", True, symplectic_after),
        compare("stabilizers_after_cnot", True, stab_after),
        compare("flip_reads_as_target", True, reads_target),
    ]

    result = {
        "scope": (
            "Lahiri & Marquardt arXiv:2611.18504v2 表 I [[144,12,12]] "
            "gross 码：附录 30 位 flip 与 Bravyi arXiv:2308.07915v2 "
            "式(16)+表7 逻辑基的 GF(2) 诊断（纯标准库离线复算，非论文新指标）"
        ),
        "paper": "arXiv:2611.18504v2 表 I；逻辑基取自 arXiv:2308.07915v2 式(16)+表 7",
        "offline": True,
        "stim_used": False,
        "python_min": "3.9",
        "paper_reproduced": False,
        "reproduction_status": "diagnostic-only",
        "inputs": {
            "flip_source": str(SCRIPT.relative_to(QEC)),
            "flip_sha256": script_sha,
            "flip": list(flip_literal),
            "flip_qubit_count": len(flip_literal),
            "baseline_metrics": str(baseline.relative_to(QEC)),
            "baseline_bravyi_bits": baseline_bits,
            "archive_consistent": archive_consistent,
            "target": TARGET,
        },
        "gf2_verification": v_check,
        "fixed_basis": {
            "translations": fixed,
            "distinct_bitstrings": len({r["bitstring"] for r in fixed}),
            "exact_matches": sum(r["distance"] == 0 for r in fixed),
            "min_distance": min(r["distance"] for r in fixed),
            "matches_allowing_permutation": len(equal),
            "example": witness,
        },
        "translation_enumeration": {
            "mode": "joint_translation_of_flip_and_basis",
            "a_range": 12,
            "b_range": 6,
            "translations_tested": 12 * 6,
            "distinct_bitstrings": [{"bitstring": k, "count": c} for k, c in distinct_items],
            "exact_matches": exact_matches,
            "target_weight": target_weight,
            "observed_weight": observed_weight,
            "raw_hamming_identity": raw_hamming,
            "min_hamming_after_logical_permutation": min_hamming,
            "example_permutation_to_minimum": example_perm,
            "example_min_bitstring": example_min_string,
            "translated_codes_valid": all(r["valid_code"] for r in trans_records),
        },
        "logical_cnot_basis": {
            "length": len(gates),
            "lower_bound": bin(synd ^ target).count("1"),
            "gates": [{"control": c, "target": t} for c, t in gates],
            "M_rows": matrix_rows_dict(m),
            "M_inv_T_rows": matrix_rows_dict(m_inv_t),
            "M_maps_v_to_t": bool(m_maps),
            "new_flip_syndrome": bitstring_of(new_syndrome),
            "symplectic_dual_preserved": bool(symplectic_after),
            "stabilizers_preserved": bool(stab_after),
            "reads_as_target_label": bool(reads_target),
        },
        "comparisons": rows,
        "conclusion": "共同改变坐标保持读数。固定基平移物理支撑并事后重排可得到目标，但不能确定作者的逻辑基。",
    }
    return result, rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)

    result, rows = evaluate()
    out_dir = args.output.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    csv_path = out_dir / "comparison.csv"
    with open(csv_path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(
        json.dumps(
            {
                "output": str(args.output),
                "comparison_csv": str(csv_path),
                "logical_bitstring": result["gf2_verification"]["flip_syndrome"],
                "exact_matches": result["translation_enumeration"]["exact_matches"],
                "min_hamming_after_rearrangement": result["translation_enumeration"][
                    "min_hamming_after_logical_permutation"
                ],
                "cnot_length": result["logical_cnot_basis"]["length"],
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
