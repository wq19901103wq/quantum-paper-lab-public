"""Exact final-display constraints for the eight prefix edges of MEK Table I."""

from decimal import Decimal
from fractions import Fraction as F
import argparse, csv, json
from pathlib import Path
import mek_rounds as model

MODES = ("nearest", "truncate")
TABLE = model.DATA / "table1.csv"


def windows(row, cost_mode, err_mode):
    c = F(row["paper_cost"])
    e = row["paper_error"]
    cost = (
        (c - F("0.05"), c + F("0.05")) if cost_mode == "nearest" else (c, c + F("0.1"))
    )
    unit = F(10) ** Decimal(e).adjusted()
    err = model.error_bin(e) if err_mode == "nearest" else (F(e), F(e) + unit)
    return cost, err


def joint(letter, previous, following):
    (cl, cu), (lo, hi) = previous
    (dl, du), (el, eu) = following
    # f(x), cost multiplier and both mapped cost endpoints are increasing.
    for _ in range(160):
        flo, alo = model.step(letter, lo)
        fhi, ahi = model.step(letter, hi)
        scale = 5 if letter == "A" else 15
        if flo >= eu or fhi <= el or cl * scale >= du * alo or cu * scale <= dl * ahi:
            return None
        x = (lo + hi) / 2
        f, a = model.step(letter, x)
        left, right = max(cl, dl * a / scale), min(cu, du * a / scale)
        if el <= f < eu and left < right:
            return [str(x), str((left + right) / 2)]
        if f < el or cu * scale <= dl * a:
            lo = x
        else:
            hi = x
    raise ArithmeticError("unresolved intersection")


def evaluate(data):
    rows = []
    for key, after in data.items():
        if key[:-1] not in data:
            continue
        letter = key[-1]
        scale = 5 if letter == "A" else 15
        for cm in MODES:
            for em in MODES:
                prev = windows(data[key[:-1]], cm, em)
                post = windows(after, cm, em)
                (cl, cu), (lo, hi) = prev
                (dl, du), (el, eu) = post
                floor = model.step(letter, lo)[0]
                ceil = model.step(letter, hi)[0]
                # Cost alone permits the whole unobserved error range [0,1/2].
                cost_gap = max(
                    cl * scale - du, dl - cu * scale / model.step(letter, F(1, 2))[1]
                )
                error_gap = max(floor - eu, el - ceil)
                w = joint(letter, prev, post)
                rows.append(
                    dict(
                        parent=key[:-1],
                        child=key,
                        cost_display=cm,
                        error_display=em,
                        cost_only_possible=cost_gap < 0,
                        error_only_possible=error_gap < 0,
                        cost_separation=float(max(0, cost_gap)),
                        error_separation=float(max(0, error_gap)),
                        both_possible=w is not None,
                        parent_error=w[0] if w else "",
                        parent_cost=w[1] if w else "",
                    )
                )
    return rows


def rectangle(data):
    lo = F("0.000909"), F("5.5220")
    hi = F("0.000910"), F("5.5222")
    records = []
    for n in range(1, 5):
        key = "A" * n
        for em in MODES:
            (cl, cu), (el, eu) = windows(data[key], "nearest", em)
            if not (el < lo[0] <= hi[0] < eu and cl < lo[1] <= hi[1] < cu):
                raise ArithmeticError(key)
        records.append(
            dict(
                sequence=key,
                printed_error=data[key]["paper_error"],
                printed_cost=data[key]["paper_cost"],
                error=[float(lo[0]), float(hi[0])],
                cost=[float(lo[1]), float(hi[1])],
            )
        )
        if n != 4:
            lo, hi = model.advance("A", lo), model.advance("A", hi)
    return records


def read():
    with TABLE.open() as f:
        data = {r["sequence"]: r for r in csv.DictReader(f)}
    if len(data) != 10:
        raise ValueError("expected ten Table I entries")
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True, type=Path)
    f = ap.parse_args().output
    data = read()
    rows = evaluate(data)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(
        json.dumps(
            dict(
                free_prefix=True,
                original_passed_rows=sum(r["passed"] == "True" for r in data.values()),
                rounded_cost_rectangle=rectangle(data),
                edges=rows,
            ),
            indent=2,
        )
        + "\n"
    )
    with f.with_name("comparison.csv").open("w", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
