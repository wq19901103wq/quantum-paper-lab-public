"""QRM functional reconstruction, arXiv:2411.12401v1 §III–IV.

The unpublished s_en schedule is replaced by an explicit local policy: scan
target slots from the quadrant corner outward, shift a vacant slot's prefix
ONCE per pass, horizontal then vertical. This is not the author's HLS kernel.
Coordinates are (row, column); all atoms, including surplus atoms, are retained.
"""
import numpy as np


QUADRANTS = ('NW', 'NE', 'SW', 'SE')


def transform(array, quadrant):
    """Normalize a quadrant's center-facing corner to bottom right (Fig.4).

    Each reflection is its own inverse. §III-B instead says bottom left;
    choose Fig.4 explicitly, rather than interpreting it as author code.
    """
    if quadrant not in QUADRANTS:
        raise ValueError(quadrant)
    result = np.asarray(array)
    if quadrant in ('SW', 'SE'):
        result = result[::-1, :]
    if quadrant in ('NE', 'SE'):
        result = result[:, ::-1]
    return result.copy()


def global_site(site, quadrant, width):
    q = width // 2
    r, c = map(int, site)
    return [r if quadrant in ('NW', 'NE') else width - 1 - r,
            c if quadrant in ('NW', 'SW') else width - 1 - c]


def shift_prefix(row, slot, enabled=True):
    """Move all occupied sites strictly left of a vacancy one lattice step.

    Returns new row and (atom id, source index, destination index) records.
    Adjacent moving atoms translate together; no particle is deleted.
    """
    row = np.asarray(row)
    if row.ndim != 1 or not 0 <= slot < len(row):
        raise ValueError('expected 1D row and valid slot')
    result = row.copy()
    if not enabled or row[slot] >= 0:
        return result, []
    occupied = np.flatnonzero(row[:slot] >= 0)
    moves = [[int(row[i]), int(i), int(i + 1)] for i in occupied]
    result[1:slot + 1] = row[:slot]
    result[0] = -1
    return result, moves


def replay(initial, batches):
    """Execute physical unit-step batches independently of quadrant buffers.

    Fails on stale atom identities, collisions, repeated sources/destinations,
    non-unit or inconsistent motion. All positions update simultaneously.
    """
    state = np.asarray(initial).copy()
    for batch in batches:
        moves = batch['moves']
        if not moves:
            raise ValueError('empty command should have been removed')
        sources = {tuple(m[1]) for m in moves}
        destinations = {tuple(m[2]) for m in moves}
        if len(sources) != len(moves) or len(destinations) != len(moves):
            raise ValueError('duplicate source/destination')
        vectors = {(m[2][0]-m[1][0], m[2][1]-m[1][1]) for m in moves}
        if len(vectors) != 1 or sum(abs(v) for v in next(iter(vectors))) != 1:
            raise ValueError('batch must have a single unit displacement')
        for atom, source, destination in moves:
            if any(v < 0 or v >= state.shape[i] for i, v in enumerate(destination)):
                raise ValueError('destination outside array')
            if state[tuple(source)] != atom:
                raise ValueError('stale source atom')
            if state[tuple(destination)] >= 0 and tuple(destination) not in sources:
                raise ValueError('collision with stationary atom')
        for _, source, _ in moves:
            state[tuple(source)] = -1
        for atom, _, destination in moves:
            state[tuple(destination)] = atom
    return state


def plan(occupancy, target_side, iterations=4):
    occupancy = np.asarray(occupancy)
    if (occupancy.ndim != 2 or occupancy.shape[0] != occupancy.shape[1]
            or occupancy.shape[0] % 2 or target_side % 2
            or not 0 < target_side <= occupancy.shape[0] or iterations < 1
            or not np.isin(occupancy, [0, 1]).all()):
        raise ValueError('binary even square and even centered target required')
    width = occupancy.shape[0]
    q, t = width // 2, target_side // 2
    initial = np.where(occupancy, np.arange(width*width).reshape(width, width), -1)
    parts = {}
    for quadrant, (rs, cs) in zip(QUADRANTS, ((0, 0), (0, q), (q, 0), (q, q))):
        parts[quadrant] = transform(initial[rs:rs+q, cs:cs+q], quadrant)
    atoms_per_quadrant = {key: int((part >= 0).sum()) for key, part in parts.items()}
    batches, progress = [], []
    for iteration in range(iterations):
        for axis in (1, 0):
            # Opposite directions cannot share a physical command.
            groups = (('NW', 'SW'), ('NE', 'SE')) if axis == 1 else (('NW', 'NE'), ('SW', 'SE'))
            for slot in range(q - 1, q - t - 1, -1):
                commands = {}
                for quadrant, part in parts.items():
                    oriented = part if axis == 1 else part.T
                    moves = []
                    for line in range(q):
                        shifted, row_moves = shift_prefix(oriented[line], slot)
                        oriented[line] = shifted
                        for atom, source, destination in row_moves:
                            src = [line, source] if axis == 1 else [source, line]
                            dst = [line, destination] if axis == 1 else [destination, line]
                            moves.append([atom, global_site(src, quadrant, width),
                                         global_site(dst, quadrant, width)])
                    commands[quadrant] = moves
                for group in groups:
                    moves = commands[group[0]] + commands[group[1]]
                    if moves:
                        batches.append(dict(iteration=iteration+1, axis=axis,
                                            slot=slot, quadrants=list(group), moves=moves))
        filled = sum(int((part[-t:, -t:] >= 0).sum()) for part in parts.values())
        progress.append(dict(iteration=iteration+1, filled=filled, commands=len(batches)))
        if filled == target_side**2:
            break
    final = np.empty_like(initial)
    for quadrant, (rs, cs) in zip(QUADRANTS, ((0, 0), (0, q), (q, 0), (q, q))):
        final[rs:rs+q, cs:cs+q] = transform(parts[quadrant], quadrant)
    return dict(initial=initial, final=final, batches=batches, progress=progress,
                atoms_per_quadrant=atoms_per_quadrant,
                quadrant_count_capacity=sum(min(t*t, n) for n in atoms_per_quadrant.values()))
