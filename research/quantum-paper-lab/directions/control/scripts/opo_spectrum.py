"""Below-threshold OPO spectrum and comparisons with digitized vector plots."""
import csv
import hashlib
import json


def quadratures(x, efficiency, bandwidth_ratio):
    """Takeno Eq. (2), with total power efficiency and bandwidth_ratio = 2 Omega."""
    if not (0 <= x <= 1 and 0 < efficiency <= 1 and bandwidth_ratio > 0):
        raise ValueError("invalid normalized pump, efficiency or frequency")
    return (1 - efficiency*4*x / ((1+x)**2 + bandwidth_ratio**2),
            1 + efficiency*4*x / ((1-x)**2 + bandwidth_ratio**2))


def checked(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"unexpected version of {path.name}")
    return data.decode("latin1").split("\n")


def write_table(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def comparison(series, model, x, paper, value, tolerance, **extra):
    return dict(series=series, model=model, x=x, paper=paper, calculated=value,
                delta=value-paper, tolerance=tolerance, within=abs(value-paper) <= tolerance,
                **extra)


def save(output, rows, **metadata):
    groups = {}
    for row in rows:
        groups.setdefault(row["series"] + "/" + row["model"], []).append(row)
    summary = {}
    for key, values in groups.items():
        peak = max(values, key=lambda r: abs(r["delta"]))
        summary[key] = dict(count=len(values), within=sum(v["within"] for v in values),
                            max_abs=abs(peak["delta"]), worst=peak)
    write_table(output.with_name("comparison.csv"), rows)
    output.write_text(json.dumps(dict(**metadata, training_steps=0, paper_reproduced=False,
                                      comparisons=summary), indent=2, allow_nan=False) + "\n")
