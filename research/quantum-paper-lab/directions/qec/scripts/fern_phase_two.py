"""Independent two-level Steane pure-phase calculation for Fern's Table IV."""
import itertools
import math

COLUMNS = tuple(range(1, 8))
TARGET_BITS = 0.5


def _entropy(q):
    return -math.fsum(x * math.log2(x) for x in (q, 1.0 - q) if x > 0.0)


def _first_level(p):
    """Return (mass, logical posterior) classes: zero and all nonzero syndromes."""
    masses = [[0.0, 0.0] for _ in range(8)]
    for errors in itertools.product((0, 1), repeat=7):
        syndrome = 0
        for bit, column in zip(errors, COLUMNS):
            if bit:
                syndrome ^= column
        probability = math.prod(p if bit else 1.0 - p for bit in errors)
        masses[syndrome][sum(errors) & 1] += probability

    zero = masses[0]
    nonzero = [math.fsum(masses[s][logical] for s in range(1, 8))
               for logical in (0, 1)]
    return tuple((a + b, b / (a + b)) for a, b in (zero, nonzero) if a + b)


def _top_level_entropy(p):
    classes = _first_level(p)
    total = 0.0
    # Each of 128 choices specifies which first-level posterior class is used
    # at each of the seven positions. Each choice is evaluated from all 128
    # possible outer error strings, retaining all eight syndromes and parity.
    for selected in itertools.product(classes, repeat=7):
        rows = [[0.0, 0.0] for _ in range(8)]
        for errors in itertools.product((0, 1), repeat=7):
            syndrome = 0
            probability = 1.0
            for bit, column, (weight, q) in zip(errors, COLUMNS, selected):
                syndrome ^= column if bit else 0
                probability *= weight * (q if bit else 1.0 - q)
            rows[syndrome][sum(errors) & 1] += probability
        for zero, one in rows:
            mass = zero + one
            if mass:
                total += mass * _entropy(one / mass)
    return total


def axis_entropy(p):
    """Steane pure-phase (0,0,p) two-level weighted conditional entropy in bits."""
    if not 0.0 <= p <= 1.0:
        raise ValueError("p must be a probability in [0, 1]")
    return _top_level_entropy(p)


def root():
    """Return the two-level H=0.5 diagnostic root as a probability."""
    lo, hi = 0.0, 0.25
    if not axis_entropy(lo) < TARGET_BITS < axis_entropy(hi):
        raise ArithmeticError("two-level root is not bracketed")
    for _ in range(55):
        mid = (lo + hi) / 2.0
        if mid == lo or mid == hi:
            break
        if axis_entropy(mid) < TARGET_BITS:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0
