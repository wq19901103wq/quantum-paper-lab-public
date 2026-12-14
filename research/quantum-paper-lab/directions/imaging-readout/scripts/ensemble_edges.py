import argparse, ast, csv, hashlib, io, json, math, struct, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "results/ensemble-two-parameter-20261210/paper-comparison.npz"


def npy(data):
    f = io.BytesIO(data)
    if f.read(6) != b"\x93NUMPY":
        raise ValueError("magic")
    v = tuple(f.read(2))
    if v not in ((1, 0), (2, 0), (3, 0)):
        raise ValueError("version")
    size = 2 if v == (1, 0) else 4
    length = struct.unpack("<H" if size == 2 else "<I", f.read(size))[0]
    h = ast.literal_eval(f.read(length).decode())
    if h["descr"] != "<f8":
        raise ValueError("dtype")
    s = h["shape"]
    a = list(struct.unpack("<%dd" % math.prod(s), f.read()))
    if not all(map(math.isfinite, a)):
        raise ValueError("nonfinite")
    if h["fortran_order"] and len(s) == 2:
        a = [a[i + s[0] * j] for i in range(s[0]) for j in range(s[1])]
    return s, a


def load(path):
    names = "labels paper_network paper_bayes local_network cached_bayes common_bayes".split()
    with zipfile.ZipFile(path) as z:
        a = {k: npy(z.read(k + ".npy")) for k in names}
    if a["labels"][0] != (1600, 2) or any(a[k][0] != (1600,) for k in names[1:]):
        raise ValueError("shape")
    l = a["labels"][1]
    d = sorted(set(l[::2]))
    w = sorted(set(l[1::2]))
    if len(d) != 40 or len(w) != 40 or list(zip(l[::2], l[1::2])) != [(x, y) for x in d for y in w]:
        raise ValueError("grid")
    return {k: v[1] for k, v in a.items()}


def masks():
    names = "delta_low delta_high omega_low omega_high ring corner_ll corner_lh corner_hl corner_hh".split()
    for r in range(9):
        for t in range(1, 21):
            for cumulative in (False, True):
                ids = []
                for i in range(40):
                    for j in range(40):
                        d = (
                            i,
                            39 - i,
                            j,
                            39 - j,
                            min(i, j, 39 - i, 39 - j),
                            max(i, j),
                            max(i, 39 - j),
                            max(39 - i, j),
                            max(39 - i, 39 - j),
                        )[r]
                        if d < t if cumulative else d == t - 1:
                            ids.append(40 * i + j)
                yield names[r], t, cumulative, ids


def component(x):
    return math.sqrt(x * x / 2 + 1e-8)


def compare(n, b, lo, hi, ids, h):
    mean = lambda v: math.fsum(v[i] for i in ids) / len(ids)
    x, y = mean(n), mean(b)
    low = mean([v - h - u for v, u in zip(n, hi)])
    high = mean([v + h - u for v, u in zip(n, lo)])
    nr = sum(n[i] + h < lo[i] for i in ids)
    br = sum(n[i] - h > hi[i] for i in ids)
    return dict(
        network=x,
        bayes=y,
        gap=x - y,
        low=low,
        high=high,
        winner="network" if high < 0 else "bayes" if low > 0 else "unresolved",
        network_lower=sum(n[i] < b[i] for i in ids),
        network_resolved=nr,
        bayes_resolved=br,
        unresolved=len(ids) - nr - br,
        flip_symmetric=abs(x - y) / (x + y),
        flip_network=abs(x - y) / x,
        flip_bayes=abs(x - y) / y,
    )


def analyze(a):
    rows = []
    b = list(map(component, a["paper_bayes"]))
    for r, t, c, ids in masks():
        for h in (0.0075, 0.0125):
            lo = [component(max(0, x - h)) for x in a["paper_bayes"]]
            hi = [component(x + h) for x in a["paper_bayes"]]
            s = compare(a["paper_network"], b, lo, hi, ids, h)
            local = compare(
                a["local_network"], a["common_bayes"], a["common_bayes"], a["common_bayes"], ids, 0
            )
            mean = lambda k: math.fsum(a[k][i] for i in ids) / len(ids)
            s.update(
                region=r,
                thickness=t,
                mode="cumulative" if c else "layer",
                half=h,
                points=len(ids),
                local_network=local["network"],
                common_cache=local["bayes"],
                local_gap=local["gap"],
                local_network_lower=local["network_lower"],
                network_difference=local["network"] - s["network"],
                bayes_difference=local["bayes"] - s["bayes"],
                gap_difference=local["gap"] - s["gap"],
                paper_vector=mean("paper_bayes"),
                cached_vector=mean("cached_bayes"),
            )
            rows.append(s)
    return rows


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    o = p.parse_args().output
    rows = analyze(load(SOURCE))
    o.parent.mkdir(parents=True, exist_ok=True)
    o.write_text(
        json.dumps(
            dict(
                input=str(SOURCE.relative_to(ROOT)),
                sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                rows=rows,
            ),
            indent=2,
            allow_nan=False,
        )
        + "\n",
        encoding="utf8",
    )
    with o.with_name("comparison.csv").open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
