"""Extract Figs. 5-11 data and validate plot selections from arXiv:2409.16856v1."""

import argparse
import csv
import hashlib
import re
import tarfile
from pathlib import Path

VAR_COLUMNS = (
    "roi5 roi2 wiener wiener35 wiener10 wiener3 rl2 rl3 rl4 er erNP gns".split()
)
FILES = {
    "chapters/cramerRaoBound.tex": "d68be11efb1302a4f458ec548b0e4c0927251a745260265ce1bc1e3e05a2ad8d",
    "data/varianceBound.dat": "30597126873ccb1977f64735b25cca61e87cefd67fcadf86dd032ca5cf54c7ef",
    "chapters/detectionMethods.tex": "51e5901f4c8a6486c2075c3547369957c89fd06aca5b2c88723460b4330174cc",
    "chapters/evaluation.tex": "72246af20b7e1089240a954355d1f67c9c43d1f6a011058661dd5166c1b879c3",
    "data/falsePositiveRateByAlg.dat": "56dc1e14f00045fa8b80aeec9f7543b6ea0b73839d00b77774705d22969231cf",
    "data/falseNegativeRateByAlg.dat": "04ae1ea802ff0ae3220c5de010438dbcdf1c6ccb62e85aa78b9d1fdef2900a3a",
    "data/varByAlgorithmEmpty.dat": "88de11c91532a9dbdc4a5b8a054740dc1a53d2acd09aeb971eaa9c91685aa829",
    "data/varByAlgorithmOccupied.dat": "7e6b8db9e2f11c5212766a844c436d9837205ac5672a6dc791b71a7a23ac46d2",
}
PLOTTED = ("gns", "roi5", "rl2", "erNP", "wiener10")
COLUMNS = "rl2 rl3 rl4 rl5 rl6 gns roi2 roi5 er erNP wiener wiener3 wiener5 wiener10 wiener15 wiener35 wiener60".split()
TIMES = (5, 10, 15, 20, 25, 30, 35, 40, 50, 60, 70, 80)


def extract(src, dest):
    chapters = {}
    with tarfile.open(src) as t:
        for name, sha in FILES.items():
            member = t.getmember(name)
            if not member.isfile() or member.size > 100000:
                raise ValueError(name)
            raw = t.extractfile(member).read()
            if hashlib.sha256(raw).hexdigest() != sha:
                raise ValueError(name)
            chapters[name] = raw.decode()
    cr = chapters.pop("chapters/cramerRaoBound.tex")
    header, *body = [
        line.split() for line in chapters.pop("data/varianceBound.dat").splitlines()
    ]
    if re.findall(r"y=(\w+)\] \{data/varianceBound.dat\}", cr) != [
        k + s for s in ("E", "Occ", "Fp", "Fn") for k in ("empty", "fifty", "full")
    ]:
        raise ValueError("unexpected Fig. 5 table")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.with_name("bounds.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            ["ms", "group", "photons", "empty_var", "occupied_var", "fp", "fn"]
        )
        for ms, row in zip(TIMES, body, strict=True):
            if len(row) != (13 if ms <= 50 else 7):
                raise ValueError(ms)
            d = dict(zip(header, row))
            for g, key in zip(("NN", "SN", "AN"), ("empty", "fifty", "full")):
                writer.writerow(
                    [
                        ms,
                        g,
                        d["photons"],
                        d[key + "E"],
                        d[key + "Occ"],
                        d.get(key + "Fp", ""),
                        d.get(key + "Fn", ""),
                    ]
                )
    tex = chapters.pop("chapters/evaluation.tex")
    if tex.count("legend entries={CR NN,CR SN,CR AN,GNS,ROI,RL,SR,Wiener}") != 2:
        raise ValueError("legend order")
    methods = chapters.pop("chapters/detectionMethods.tex")
    tables = []
    for name, data in chapters.items():
        rates = name.startswith("data/false")
        plotted = re.findall(
            r"table \[x=photons,y=(\w+)\] \{" + re.escape(name) + r"\}",
            tex if rates else methods,
        )
        if plotted != (list(PLOTTED) if rates else VAR_COLUMNS):
            raise ValueError(plotted)
        names, *body = [line.split() for line in data.splitlines()]
        if names != ["exposure", "photons", *COLUMNS]:
            raise ValueError(names)
        tables.append([dict(zip(names, row, strict=True)) for row in body])
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            ["ms", "photons", "column", "fp", "fn", "empty_var", "occupied_var"]
        )
        for ms, *rows in zip(TIMES, *tables, strict=True):
            if any(
                float(row["photons"]) != float(rows[0]["photons"])
                or int(row["exposure"]) != ms
                for row in rows
            ):
                raise ValueError(ms)
            for col in COLUMNS:
                writer.writerow(
                    [ms, rows[0]["photons"], col, *(row[col] for row in rows)]
                )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("source", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    extract(args.source, args.output)
