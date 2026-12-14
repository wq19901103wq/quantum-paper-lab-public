import argparse, csv, json, math, struct
from decimal import Decimal, localcontext
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "results/hls-projection-author-20261102/metrics.json"


def solve(e, f, a):
    if not all(math.isfinite(float(v)) for v in (e, f, a)):
        raise ValueError("nonfinite")
    with localcontext() as c:
        c.prec = 60
        e, f, a = map(lambda v: Decimal(str(v)), (e, f, a))
        t = a - 1
        if e <= 0 or f < 0 or a <= 0:
            raise ValueError("invalid norms/scale")
        if abs(t) <= Decimal("1e-12"):
            raise ValueError("a near 1: unidentifiable")
        g = a * f
        d = ((e - g) * (e + g) + t * t) / (2 * t)
        q2 = (e - abs(d)) * (e + abs(d))
        if q2 < 0:
            raise ValueError("infeasible rounded errors; no clamp")
        q = q2.sqrt()
        be = (d * d + q2).sqrt()
        bf = ((d - t) ** 2 + q2).sqrt() / a
        for v, b in ((e, be), (f, bf)):
            if abs(v - b) > max(v, Decimal("1e-300")) * Decimal("1e-12"):
                raise ValueError("back substitution failed")
        return {
            k: float(v)
            for k, v in dict(
                a=a,
                d=d,
                best_scale=1 + d,
                best_minus_archive=d - t,
                q=q,
                e=e,
                f=f,
                archive_common=g,
                archive_change=g - e,
                best_change=q - e,
                archive_removed=1 - g * g / (e * e),
                best_removed=d * d / (e * e),
                back_e=be,
                back_f=bf,
                back_e_delta=be - e,
                back_f_delta=bf - f,
            ).items()
        }


def analyze(data):
    groups = {}
    for r in data["records"]:
        key = tuple(
            r["input_sha256"][k] for k in ("restoutput.txt", "fullImage_output.txt")
        )
        signature = [
            r[k]
            for k in (
                "sites",
                "projector_sum_archive",
                "projector_sum_float64",
                "hls_vs_cpu",
                "hls_vs_cpu_archive_sum",
            )
        ]
        if key in groups:
            old, row = groups[key]
            if old != signature:
                raise ValueError("duplicate metrics disagree")
            row["aliases"] += "|" + r["case"]
            continue
        a = (
            struct.unpack("<f", struct.pack("<f", r["projector_sum_archive"]))[0]
            / r["projector_sum_float64"]
        )
        row = dict(
            case=r["case"],
            aliases=r["case"],
            sites=r["sites"],
            rest_sha256=key[0],
            image_sha256=key[1],
        )
        row.update(
            solve(
                r["hls_vs_cpu"]["relative_l2"],
                r["hls_vs_cpu_archive_sum"]["relative_l2"],
                a,
            )
        )
        groups[key] = (signature, row)
    rows = [v[1] for v in groups.values()]
    return dict(
        records=rows,
        input_records=len(data["records"]),
        unique_inputs=len(rows),
        unique_sites=sum(r["sites"] for r in rows),
        tolerance=data["tolerance"],
        paper_reproduced=False,
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    out = p.parse_args().output
    raw = SOURCE.read_bytes()
    data = analyze(json.loads(raw))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    with out.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, list(data["records"][0]), lineterminator="\n")
        w.writeheader()
        w.writerows(data["records"])


if __name__ == "__main__":
    main()
