"""Read the authors' alists. Rows 0..m/2-1 measure X checks."""

from pathlib import Path
import numpy as np

# (n, k, redundant rows, epsilon_0, epsilon_0 with normalization, w_r)
CODES = dict(
    A1=(254, 28, 254, 0.10, None, None),
    A2=(126, 28, 126, 0.10, None, None),
    A3=(48, 6, 2000, 0.30, None, None),
    A4=(46, 2, 800, 0.30, None, None),
    d4=(32, 2, 96, 0.45, 0.45, 1.0),
    d6=(72, 2, 216, 0.48, 0.35, 0.1),
    d8=(128, 2, 384, 0.49, 0.37, 0.1),
    d10=(200, 2, 600, 0.48, 0.45, 0.15),
)


def alist(path):
    rows = [list(map(int, line.split())) for line in path.read_text().splitlines()]
    n, m = rows[0]
    matrix = np.zeros((m, n), dtype=np.int32)
    for col, idx in enumerate(rows[4 : 4 + n]):
        for row in idx:
            if row:
                matrix[row - 1, col] = 1
    assert np.array_equal(matrix.sum(0), rows[2])
    assert np.array_equal(matrix.sum(1), rows[3])
    return matrix


def matrices(root, code, extra, training=False):
    n, k, m, *_ = CODES[code]
    name = ("toric" if code.startswith("d") else "GB") + f"_{n}_{k}"
    folder = Path(root) / "PCMs" / name
    suffix = "" if code == "A3" and not extra else f"_{m if extra else n - k}"
    h = alist(folder / f"{name}_H{suffix}.alist")
    if training:
        g = np.stack([alist(folder / f"{name}_G{axis}.alist") for axis in "xz"])
    else:
        dual = np.loadtxt(folder / f"{name}_G.txt", dtype=np.int32)
        assert dual.shape == (n + k, n)
        g = np.stack([dual[: (n + k) // 2] == 1, dual[(n + k) // 2 :] == 2]).astype(
            np.int32
        )
    assert h.shape == (m if extra else n - k, n)
    hx, hz = np.split(h, 2)
    assert not (hx @ g[1].T % 2).any() and not (hz @ g[0].T % 2).any()
    return h, g
