"""Verify arXiv:1209.2426v1 Appendix B (B1) using arXiv:1012.4134v3 Thm 29."""

import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import re

DATABASE = "https://www.st.hirosaki-u.ac.jp/~betsumi/triply-even/"
SHA256 = "f83ef65256b519e0a00b5434b6ab2896f1829bbd9b2e59ae328ff88856f32593"
FULL = (1 << 48) - 1
# Betsumiya's "Maximal triply even codes" section gives (dimension, id).
# These hexadecimal rows are extracted from generatormatrices.txt, bit 0 first.
MAXIMAL = {
    (9, 1): (
        "f7500ef71c81 e106d4ff3c82 13a71a8a0804 164e14cac008 488bc56d010 9e9422e08a0 "
        "a563d880c40 f932f1fe6100 124519b9a200"
    ),
    (13, 1): (
        "38affec75001 49f00249f002 d4b004d4b004 6e30086e3008 9b30109b3010 "
        "b66020b66020 ecc040ecc040 1ed0801ed080 3da1003da100 7b42007b4200 "
        "b1d400b1d400 e3a800e3a800 ffffff000000"
    ),
    (13, 2): (
        "2ffc3ed003c1 d1a042d1a042 d1a084d1a084 d1a108d1a108 d1a210d1a210 "
        "1a3e001a3e0 e40000e400 1c80001c800 17000017000 720000720000 e40000e40000 "
        "b80000b80000 ffffff000000"
    ),
    (13, 3): (
        "8017fe7fe801 802802802802 804804804804 808808808808 810810810810 "
        "820820820820 840840840840 880880880880 900900900900 a00a00a00a00 "
        "c00c00c00c00 fff000fff000 ffffff000000"
    ),
    (13, 4): (
        "81f07e7e0f81 fc0082fc0082 fc0104fc0104 fc0208fc0208 fc0410fc0410 "
        "fc0820fc0820 820fc0820fc0 861000861000 8a20008a2000 924000924000 "
        "a28000a28000 c30000c30000 ffffff000000"
    ),
    (13, 5): (
        "339ff6cc6009 66a00a66a00a aac00caac00c c6c090c6c090 6a60a06a60a0 "
        "aca0c0aca0c0 6cc9006cc900 a66a00a66a00 caac00caac00 f00000f000 f00000f0000 "
        "f00000f00000 ffffff000000"
    ),
    (13, 6): (
        "1dbfcee24031 738012738012 738024738024 91c03891c038 938c40938c40 "
        "e1c480e1c480 e1c900e1c900 724e00724e00 2d00002d000 36000036000 b40000b40000 "
        "d80000d80000 ffffff000000"
    ),
    (13, 7): (
        "87ff1e7800e1 88f02288f022 88f04488f044 88f08888f088 f0f0f0f0f0f0 "
        "78e10078e100 78d20078d200 78b40078b400 787800787800 990000990000 "
        "aa0000aa0000 cc0000cc0000 ffffff000000"
    ),
    (14, 1): (
        "9669 aaaa cccc f0f0 ff00 817e7e810000 828282820000 848484840000 "
        "888888880000 909090900000 a0a0a0a00000 c0c0c0c00000 ff00ff000000 "
        "ffff00000000"
    ),
    (15, 1): (
        "9669 aaaa cccc f0f0 ff00 96690000 aaaa0000 cccc0000 f0f00000 ff000000 "
        "966900000000 aaaa00000000 cccc00000000 f0f000000000 ff0000000000"
    ),
}


def matrices(author_file=None):
    rows = {key: [int(x, 16) for x in line.split()] for key, line in MAXIMAL.items()}
    if author_file is not None:
        raw = author_file.read_bytes()
        if sha256(raw).hexdigest() != SHA256:
            raise ValueError("Unexpected author file SHA-256")
        text = raw.decode("ascii")
        for (k, i), cached in rows.items():
            match = re.search(rf"<{k}, {i}, \[([^\]]+)\]>", text)
            if not match or [int(x, 16) for x in match[1].split(",")] != cached:
                raise ValueError(f"Generator mismatch for {(k, i)}")
    return rows


def columns(rows, keep):
    return [sum(((row >> i) & 1) << j for j, row in enumerate(rows))
            for i in range(48) if keep >> i & 1]


def shortened_distance(rows, keep):
    """Restrict all omitted positions to zero, then drop them. Find B1 up to 3."""
    for i in range(48):
        if keep >> i & 1:
            continue
        pivot = next((r for r in rows if r >> i & 1), None)
        if pivot is not None:
            rows = [r ^ pivot if r >> i & 1 else r for r in rows if r != pivot]
    cols = columns(rows, keep)
    if 0 in cols:
        return 1
    if any(a ^ b ^ c == 0 for a, b, c in combinations(cols, 3)):
        return 3
    raise ValueError(f"No odd dual word of weight <= 3 for kept bits {keep:#x}")


def reduce_word(word, pivots):
    while word and word.bit_length() - 1 in pivots:
        word ^= pivots[word.bit_length() - 1]
    return word


def small_checks(rows):
    """GF(2) echelon basis for the span of dual words of weights 2 and 4."""
    cols = columns(rows, FULL)
    pivots = {}
    for size in (2, 4):
        for indices in combinations(range(48), size):
            syndrome = 0
            for i in indices:
                syndrome ^= cols[i]
            if syndrome == 0:
                word = reduce_word(sum(1 << i for i in indices), pivots)
                if word:
                    pivots[word.bit_length() - 1] = word
    return pivots


def residual_masks(pivots):
    # An odd overlap with any small check gives an odd shortened dual word
    # of weight 1 or 3. Solve the equations for masks with no such overlap.
    if reduce_word(FULL, pivots) == 0:
        return []
    masks = [0]
    for i in range(48):
        if i in pivots:
            masks = [m | (((m & pivots[i]).bit_count() % 2) << i) for m in masks]
        else:
            masks += [m | (1 << i) for m in masks]
    return [m for m in masks if m.bit_count() % 2]


def classify(author_file=None):
    results, signatures = [], set()
    total = Counter()
    for (k, code_id), rows in matrices(author_file).items():
        words = {0}
        for row in rows:
            words |= {w ^ row for w in words}
        if (len(rows) != k or len(words) != 2 ** k or FULL not in words
                or any(w > FULL or w.bit_count() % 8 for w in words)):
            raise ValueError(f"Invalid generator matrix {(k, code_id)}")
        w8 = sum(w.bit_count() == 8 for w in words)
        signatures.add((k, w8))
        distances = [shortened_distance(rows, FULL ^ (1 << i)) for i in range(48)]
        total.update(distances)
        pivots = small_checks(rows)
        residual = Counter((m.bit_count(), shortened_distance(rows, m))
                           for m in residual_masks(pivots))
        results.append({
            "dimension": k, "id": code_id, "weight_8_words": w8,
            "d1_deleted_bits_0_based": [i for i, d in enumerate(distances) if d == 1],
            "d3_count": distances.count(3),
            "dual_weight_2_4_span_rank": len(pivots),
            "all_ones_in_span": reduce_word(FULL, pivots) == 0,
            "residual_odd_masks": [
                {"n": n, "d": d, "count": count}
                for (n, d), count in sorted(residual.items())
            ],
        })
    if len(signatures) != 10:
        raise ValueError("Expected 10 distinct (dimension, weight-8 count) pairs")
    return {"source": DATABASE + "generatormatrices.txt", "sha256": SHA256,
            "classification": "arXiv:1012.4134v3 Theorem 29",
            "target": "arXiv:1209.2426v1 Appendix B (B1)",
            "n47_counts_by_distance": {str(d): total[d] for d in sorted(total)},
            "maximal_48": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--author-file", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    data = json.dumps(classify(args.author_file), indent=2) + "\n"
    if args.output:
        args.output.write_text(data, encoding="utf-8")
    else:
        print(data, end="")
