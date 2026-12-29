"""Read curve vertices, not marker outlines. PyMuPDF 2.3, arXiv:2308.08208v2."""

import csv
import sys
import pymupdf


# Page, y-axis tick path, first x tick path if logarithmic, first curve path(s).
def extract(pdf):
    pages = pymupdf.open(pdf)
    for fig, axis, xtick, codes in [
        (6, 8, 6, {"A3": 10, "A4": 13}),
        (7, 81, 79, {"A2": 83, "A1": 86}),
    ]:
        paths = pages[7].get_drawings()
        X = [a[1].x for a in paths[xtick]["items"]]
        Y = [a[1].y for a in paths[axis]["items"]]
        for code, start in codes.items():
            for j, label in enumerate(["BP4", "MS-OSD" if fig == 6 else "MS", "OBP4"]):
                for x, y in vertices(paths[start + j]):
                    ep = round(10 ** (-1 + (x - X[8 - fig]) / (X[1] - X[0])), 3)
                    fer = 10 ** ((Y[6] - y) * 6 / (Y[0] - Y[6]))
                    if ep <= 0.1 and fer >= 1e-6:
                        yield fig, code, label, ep, fer
    for fig, axes, groups in [
        (
            8,
            [7, 57, 109, 161],
            [
                [10, 11, 12],
                [59, 60, 61, 62],
                [111, 112, 113, 114],
                [163, 164, 165, 166],
            ],
        ),
        (
            9,
            [7, 83, 147, 211],
            [
                [9, 10, 11, 12, 13, 14],
                [88, 86, 89, 87, 85, 90],
                [153, 149, 154, 150, 151, 152],
                [218, 213, 219, 214, 215, 217, 216],
            ],
        ),
        (10, [286], [[288, 289, 290]]),
    ]:
        paths = pages[8 if fig == 8 else 9].get_drawings()
        names = {
            8: ["BP2", "BP4", "OBP4", "opt"],
            9: ["BP2", "NBP2", "BP4", "NBP4", "NOBP4", "MWPM", "NOBP64"],
            10: ["BP4", "NBP4", "NOBP4"],
        }[fig]
        for code, axis, group in zip(
            ["d10"] if fig == 10 else ["d4", "d6", "d8", "d10"], axes, groups
        ):
            ticks = paths[axis]["items"]
            bottom, top = ticks[0][1].y, ticks[len(ticks) // 2 - 1][1].y
            for name, path in zip(names, group):
                points = vertices(paths[path])
                for x, y in points:
                    u = (x - points[0][0]) / (points[-1][0] - points[0][0])
                    if fig == 10:
                        yield (
                            fig,
                            code,
                            name,
                            round(1 + 29 * u),
                            (bottom - y) / (bottom - top),
                        )
                    else:
                        yield (
                            fig,
                            code,
                            name,
                            round(0.015 + 0.135 * u, 6),
                            10 ** ((top - y) * (len(ticks) // 2 - 1) / (bottom - top)),
                        )


def vertices(path):
    lines = path["items"]
    assert all(a[0] == "l" for a in lines)
    return sorted([tuple(segment[1]) for segment in lines] + [tuple(lines[-1][2])])


if __name__ == "__main__":
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["fig", "code", "method", "x", "paper"])
    for fig, code, name, x, y in extract(sys.argv[1]):
        out.writerow([fig, code, name, x, f"{y:.7g}"])
