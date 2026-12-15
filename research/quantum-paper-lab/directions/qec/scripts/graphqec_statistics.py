"""GraphQEC v3 event statistics from fixed archived BB72 histograms (stdlib)."""
import argparse
import csv
import json
import hashlib
import importlib.util
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "results"
COMMIT = "121405599013db25a669f3c9b7f48da10484ddff"
Z = 1.959963984540054
K = 12
R = 6


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def event(p, rounds=R):
    if not 0 <= p <= 1 or rounds <= 0:
        raise ValueError("invalid probability or rounds")
    return 1 - (1 - p) ** (1 / rounds)


def wilson(successes, trials):
    if trials <= 0 or not 0 <= successes <= trials:
        raise ValueError("invalid Wilson counts")
    p = successes / trials
    z2 = Z * Z
    denominator = 1 + z2 / trials
    center = (p + z2 / (2 * trials)) / denominator
    half = Z * math.sqrt(p * (1 - p) / trials + z2 / (4 * trials * trials)) / denominator
    return [0.0 if successes == 0 else max(0.0, center - half),
            1.0 if successes == trials else min(1.0, center + half)]


def square_bounds(b, l):
    if not 0 <= b <= l <= K * b:
        raise ValueError("inconsistent block/bit counts")
    if not b:
        return [0, 0]
    a, t = divmod(l, b)
    low = (b - t) * a * a + t * (a + 1) ** 2
    full, rest = divmod(l - b, K - 1)
    high = full * K * K + ((1 + rest) ** 2 if rest else 0) + b - full - bool(rest)
    return [low, high]


def validate_hist(hist):
    if len(hist) != K + 1 or any(type(x) is not int or x < 0 for x in hist) or sum(hist) <= 0:
        raise ValueError("invalid histogram")
    return sum(hist), sum(hist[1:]), sum(i * x for i, x in enumerate(hist))


def statistics(n, b, l, hist=None):
    if type(n) is not int or n <= 0 or not 0 <= b <= n:
        raise ValueError("invalid shot/block counts")
    ss_bounds = square_bounds(b, l)
    if hist is not None and validate_hist(hist) != (n, b, l):
        raise ValueError("histogram/count mismatch")
    pb, pm = b / n, l / (n * K)
    mu = l / n
    variance_bounds = [s / n - mu * mu for s in ss_bounds]
    d_bounds = [v / mu for v in variance_bounds] if mu else None
    ne_bounds = ([n * K * (1 - pm) / d_bounds[1],
                  n * K * (1 - pm) / d_bounds[0]]
                 if d_bounds and d_bounds[0] > 0 else None)
    ss = sum(i * i * x for i, x in enumerate(hist)) if hist is not None else None
    variance = ss / n - mu * mu if ss is not None else None
    d = variance / mu if variance is not None and mu else None
    ne = n * K * (1 - pm) / d if d and d > 0 else None
    successes = pm * ne if ne is not None else None
    ci = wilson(successes, ne) if ne is not None else None
    bc = wilson(b, n)
    return dict(N=n, B=b, L=l, k=K, r=R, histogram=hist,
                sum_x2=ss, mean_x=mu, variance_x=variance, D=d,
                n_eff=ne, effective_successes=successes,
                sum_x2_bounds=ss_bounds, variance_x_bounds=variance_bounds,
                D_bounds=d_bounds, n_eff_bounds=ne_bounds,
                block=pb, marginal=pm, block_per_round_event=event(pb),
                marginal_per_round_event=event(pm), block_wilson95=bc,
                block_per_round_event_wilson95=list(map(event, bc)),
                marginal_wilson95=ci,
                marginal_per_round_event_wilson95=list(map(event, ci)) if ci else None)


def histograms(root, records):
    chunks = read(root / "graphqec-multichunk-20261215/chunks.json")["chunks"]
    out = {}
    for row in records:
        p = row["p"]
        hist = [0] * 13
        if row["kind"] == "multichunk":
            q, extra = divmod(row["shots"] // 10000, 8)
            selected = [c for c in chunks if c["p"] == p and
                        c["index"] < q + (c["rank"] < extra)]
            keys = [(c["rank"], c["index"]) for c in selected]
            expected = [(rank, index) for rank in range(8)
                        for index in range(q + (rank < extra))]
            if sorted(keys) != sorted(expected):
                raise ValueError("missing or duplicate selected chunks")
            if any(c["seed"] != 424242 + c["rank"] for c in selected):
                raise ValueError("chunk seed mismatch")
            hs = [c["wrong_bits_histogram"] for c in selected]
        else:
            raw = read(root / row["source"] / "metrics.json")["records"]
            match = [v for v in raw if v["p"] == p]
            if len(match) != 1:
                raise ValueError("missing or duplicate raw point")
            ranks = match[0]["ranks"]
            if sorted(v["seed"] for v in ranks) != list(range(424242, 424250)):
                raise ValueError("rank seed mismatch")
            hs = [v["wrong_bits_histogram"] for v in ranks]
        for h in hs:
            validate_hist(h)
            hist = [a + b for a, b in zip(hist, h, strict=True)]
        if validate_hist(hist) != (row["shots"], row["failed_shots"], row["failed_qubits"]):
            raise ValueError("archive totals differ")
        out[p] = hist
    return out


def simulation_cells():
    """Table 1 of arXiv v2 only. The supplement reports a different statistic."""
    data = []
    with (ROOT.parent / "references/graphqec-table1.csv").open() as f:
        for row in csv.DictReader(f):
            rate = int(row["errors"]) / (int(row["shots"]) * int(row["k"]))
            parity = -math.expm1(math.log1p(-2*rate)/(1+int(row["rmax"])))/2
            dy = parity - float(row["mean"])
            ds = float(row["csv_std"]) - float(row["std"])
            tol = float(row["tolerance"])
            data.append(dict(**row, parity=parity, delta_mean=dy, delta_std=ds,
                             mean_pass=abs(dy) <= tol, std_pass=abs(ds) <= tol))
    if len({(r["decoder"], r["profile"]) for r in data}) != 19 or len(data) != 19:
        raise ValueError("Incomplete simulation table")
    return data


def calculate(root=ROOT):
    archive = read(root / "graphqec-multichunk-20261215/metrics.json")
    old = archive["records"]
    if len(old) != 14 or [v["p"] for v in old] != [0.001 + i * 0.0005 for i in range(14)]:
        # Compare decimal representations without binary addition artifacts.
        if len(old) != 14 or [round(v["p"], 7) for v in old] != [round(0.001 + i * 0.0005, 7) for i in range(14)]:
            raise ValueError("expected fourteen fixed points")
    hist = histograms(root, old)
    rows = []
    for v in old:
        n = v["shots"]
        author = statistics(n, v["author_failed_shots"], v["author_failed_qubits"])
        local = statistics(n, v["failed_shots"], v["failed_qubits"], hist[v["p"]])
        delta = {key: local[key] - author[key] for key in
                 ("block", "marginal", "block_per_round_event", "marginal_per_round_event")}
        rows.append(dict(p=v["p"], source=v["source"], author_csv_line=v["author_csv_line"],
                         author=author, local=local, difference=delta,
                         legacy=dict(author_parity=v["author_per_round"],
                                     local_parity=v["local_per_round"],
                                     difference=v["difference"], verdict=v["verdict"],
                                     narrow_3se=v["narrow_3se"], wide_3se=v["wide_3se"])))
    table = next(v for v in rows if v["p"] == 0.005)
    return dict(schema_version=2, v2_table1=simulation_cells(), author_v3_commit=COMMIT, z=Z,
                scope="v2 simulation table and BB72 BP+OSD archived statistics; no new sampling",
                author_counts_version="initial_submission; v3 raw data unverified",
                source_csv_sha256=archive.get("source_csv_sha256"),
                paper_reproduced=False, records=rows,
                table1_p005=dict(legacy_printed=0.00665,
                                legacy_local_minus_printed=table["legacy"]["local_parity"] - 0.00665,
                                v3_printed=None, author_recomputed=table["author"],
                                local=table["local"], difference=table["difference"]))


def write(result, output):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                      encoding="utf-8", newline="\n")
    with output.with_name("table1.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(result["v2_table1"][0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["v2_table1"])
    flat = []
    for row in result["records"]:
        v = {key: row[key] for key in ("p", "source", "author_csv_line")}
        for group in ("author", "local", "difference", "legacy"):
            for key, value in row[group].items():
                v[group + "_" + key] = (json.dumps(value, separators=(",", ":"), allow_nan=False)
                                        if isinstance(value, (list, dict)) else value)
        flat.append(v)
    with output.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(flat[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(flat)


def check_author(m, path):
    """Optional check against the unmodified, pinned source module (NumPy)."""
    if hashlib.sha256(path.read_bytes()).hexdigest() != "a234b2f6790124537e3271e2c4d9b25a0d15e4fb572b7f19974b88ffce44aa71":
        raise ValueError("Expected paper_stats.py from " + COMMIT)
    spec = importlib.util.spec_from_file_location("paper_stats", path)
    p = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(p)
    out = []
    for row in m['records']:
        for label in ('author','local'):
            a = row[label]
            d = p.table1_metrics(a['N'],a['B'],a['L'],a['k'],a['r'],a['variance_x'])
            for k,v in [('block','block_per_shot'),('marginal','marginal_per_shot'),('D','deff'),('n_eff','n_eff')]:
                if a[k] is not None:out.append(abs(a[k]-d[v]))
            for k in ['block','marginal']:
                v=k+'_round_event'
                out.append(abs(a[k+'_per_round_event']-d[v]))
                if a[k+'_per_round_event_wilson95'] is not None:
                    out.extend(abs(x-d[v+'_'+s]) for x,s in zip(a[k+'_per_round_event_wilson95'],['lo','hi']))
    for r in m['v2_table1']:
        out.append(abs(p.per_round_parity(int(r['errors'])/(int(r['shots'])*int(r['k'])),1+int(r['rmax']))-r['parity']))
    if len(out) != 243 or not all(x <= 1e-12 for x in out):
        raise ValueError("Mismatch against author's statistics")
    print(len(out), max(out))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--author-stats", type=Path)
    args = parser.parse_args()
    result = calculate()
    if args.author_stats:
        check_author(result, args.author_stats)
    write(result, args.output)


if __name__ == "__main__":
    main()
