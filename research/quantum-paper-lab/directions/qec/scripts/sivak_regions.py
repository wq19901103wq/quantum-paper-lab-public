"""Exact translated detector neighbourhoods for static XZZX memory at d=13 and 15."""
import numpy as np

from sivak_stim import dependencies


def mapping():
    """Map physical noise channels by translating (x, y) to (x+2, y)."""
    circuit, noise, _ = dependencies()
    small, check, _ = circuit.surface_coordinates(13)
    large, other, _ = circuit.surface_coordinates(15)
    index = {q: i for i, q in enumerate(large + other)}
    qubits = [index.get((x+2, y, *kind), -1) for x, y, *kind in small + check]
    pairs = noise.order_qubit_pairs(13)
    target = noise.order_qubit_pairs(15)
    result = np.full(len(qubits) + len(pairs)//2, -1, dtype=int)
    result[:len(qubits)] = qubits
    for (i, j), gate in pairs.items():
        result[gate] = target.get((qubits[i], qubits[j]), -1)
    return result


def _layers(ideal, pairs, channels):
    """Scheduled noisy gates, keyed by qubit. Channel ID specifies both CZ endpoints."""
    layers = [{}]
    for op in ideal.flattened():
        if op.name == 'TICK':
            layers.append({})
        elif op.name in ('H', 'Y', 'CZ'):
            targets = [q.value for q in op.targets_copy()]
            stride = 2 if op.name == 'CZ' else 1
            for k in range(0, len(targets), stride):
                qs = tuple(targets[k:k+stride])
                gate = pairs[qs] if stride == 2 else qs[0]
                for q in qs:
                    if q in layers[-1]:
                        raise ValueError('Two noisy gates on the same qubit within one tick')
                    layers[-1][q] = (channels[gate], op.name)
    return layers


def _neighbourhoods(ideal, pairs, channels, dx):
    """Index rewards in Memory.group order, with all signatures in d=15 coordinates."""
    layers = _layers(ideal, pairs, channels)
    positions = ideal.get_detector_coordinates()
    groups, signatures, mask = {}, {}, {}
    for target, region in ideal.detecting_regions(targets=['D']).items():
        x, y, t = positions[target.val]
        xy = (x+dx, y)
        groups.setdefault(xy, len(groups))
        ticks = {}
        for tick, pauli in region.items():
            indices = pauli.pauli_indices()
            support = tuple(sorted((channels[i], pauli[i]) for i in indices))
            # A CZ belongs to this tick only once even when both ends are sensitive.
            # Its occurrences in other ticks and other detectors stay distinct.
            gates = {layers[tick][i] for i in indices if i in layers[tick]}
            ticks[tick] = (support, gates)
            for gate, _ in gates:
                mask.setdefault(gate, set()).add(xy)
        detectors = signatures.setdefault(xy, {})
        if t in detectors:
            raise ValueError('Repeated detector at one space-time coordinate')
        detectors[t] = ticks
    return groups, signatures, mask


def matched_region():
    """Count successive matched update neighbourhoods, starting at every d13 gate."""
    circuit, noise, _ = dependencies()
    channels = mapping()
    if min(channels) < 0 or len(set(channels)) != len(channels):
        raise ValueError('Incomplete or non-injective embedding')

    def neighbourhoods(d, ids, dx):
        ideal = circuit.surface_code_XZZX(d, 10, 'X')
        pairs = noise.order_qubit_pairs(d)
        if ids is None:
            ids = range(ideal.num_qubits + len(pairs)//2)
        return _neighbourhoods(ideal, pairs, ids, dx)

    left, a, mask_a = neighbourhoods(13, channels, 2)
    right, b, mask_b = neighbourhoods(15, None, 0)
    identical = {xy for xy in a.keys() & b.keys() if a[xy] == b[xy]}
    # Require full masks before selecting rewards. Intersecting both masks with
    # identical first would silently discard additional boundary dependencies.
    active = {j for j in channels if mask_a[j] == mask_b[j] and mask_a[j] <= identical}
    if not active:
        raise ValueError('No identical neighbourhoods')
    used = set().union(*(mask_a[j] for j in active))
    rewards = sorted((left[xy], right[xy]) for xy in used)
    # The matched signatures also identify every input channel of each reward.
    # Remove a gate if any input to its rewards failed the preceding depth.
    inputs = {xy: {j for j in channels if xy in mask_a[j]} for xy in used}
    depth = np.zeros(len(channels), dtype=int)
    while active:
        depth += np.isin(channels, list(active))
        smaller = {j for j in active if all(inputs[xy] <= active for xy in mask_a[j])}
        if smaller == active:
            raise ValueError('Unbounded matched component')
        active = smaller
    return depth, np.array(rewards), len(set().union(*inputs.values()))


def strict_pairs():
    """Return (channel pairs, unique reward pairs) in each circuit's native numbering."""
    depth, rewards, _ = matched_region()
    keep = np.flatnonzero(depth)
    return np.column_stack((keep, mapping()[keep])), rewards
