"""Check uniqueness of an X correction class for accepted Steane state preparations."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

import numpy as np

import zen_concatenation as z


def signature(x):
    """Pack flag bits above three auxiliary checks, 24 data checks and logical Z."""
    blocks = [(x >> (8*b)) & 127 for b in range(8)]
    flags = sum(((x >> (8*b+7)) & 1) << b for b in range(8))
    flags |= (blocks[7].bit_count() & 1) << 8
    inner = sum(z.syn(v) << (3*b) for b, v in enumerate(blocks[:7]))
    parities = sum((v.bit_count() & 1) << b for b, v in enumerate(blocks[:7]))
    data = (inner << 3) | z.syn(parities)
    return (flags << 28) | (z.syn(blocks[7]) << 25) | (data << 1) | (parities.bit_count() & 1)


def singles(gates):
    labels = {0}
    for i, (_, wires) in enumerate(gates):
        for m in range(1, 4**len(wires)):
            x = sum(((m >> (2*j)) & 1) << w for j, w in enumerate(wires))
            phase = sum(((m >> (2*j+1)) & 1) << w for j, w in enumerate(wires))
            for op, q in gates[i+1:]:
                x, phase = z.conj_err(x, phase, op, q)
            labels.add(signature(x))
    return labels


def summarize(labels):
    # XOR of two histories of <=2 faults covers <=4. Repeated gates reduce
    # to a single Pauli or identity, so deduplication preserves reachability.
    pairs = {a ^ b for a in labels for b in labels}
    groups = defaultdict(list)
    for p in pairs:
        groups[p >> 28].append(p & ((1 << 28)-1))
    # Matching flag bits is exactly the acceptance criterion. Generate the
    # unique sums in chunks, also including equal halves (the identity).
    reachable = np.zeros(1 << 28, dtype=bool)
    for group in groups.values():
        a = np.asarray(group, dtype=np.uint32)
        for j in range(0, len(a), 128):
            reachable[a[j:j+128, None] ^ a] = True
    def counts(a):
        even, odd = a[0::2], a[1::2]
        return dict(observations=int(np.count_nonzero(even | odd)),
                    ambiguous=int(np.count_nonzero(even & odd)))
    return dict(nonzero_single_patterns=len(labels)-1, up_to_two_patterns=len(pairs),
                accepted_patterns=int(reachable.sum()),
                data_only=counts(reachable.reshape(8, -1).any(axis=0)),
                with_alarm_checks=counts(reachable))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    out = p.parse_args().output
    out.parent.mkdir(exist_ok=True, parents=True)
    result = summarize(singles(z.build_gates()))
    out.write_text(json.dumps(result, indent=2)+'\n')
