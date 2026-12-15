"""Replay AtomFlow Fig. 8 from saved author outputs, without running notebook code."""
import argparse
import csv
import hashlib
import json
import re
from itertools import groupby
from pathlib import Path

ARCHIVE = Path(__file__).resolve().parents[1] / "results/atomflow-timeline-20261215"
NOTEBOOK = "6955d67c3a228bdb6975af020523f48d09e41e95614ca2f80d80bb51c101064a"
FIGURE = "92fbfd2ac042accbf1ef4e58030271ca960e447b086ac9b53d789b6ebdfcf096"
MODELS = {"slow": (800, .054), "fast": (120, .55)}  # us, um/us


def check(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Unexpected source version: {path.name}")


def distance(steps):
    """Each leg is axial. Parallel traps finish when the last one arrives."""
    total = 0
    for a, b in zip(steps, steps[1:]):
        shifts = []
        for src, dst in zip(a, b):
            if not src or len(src) != len(dst) or sorted(src) != src or sorted(dst) != dst:
                raise ValueError("Unpaired or unordered traps")
            shifts.append(max(abs(i-j) for i, j in zip(src, dst)))
        if all(shifts):
            raise ValueError("Non-axial leg")
        total += sum(shifts)
    return total * 4


def read_moves(path):
    check(path, NOTEBOOK)
    cell = json.loads(path.read_text(encoding="utf-8"))["cells"][28]
    saved = "".join("".join(x.get("text", [])) for x in cell["outputs"])
    if "After cleaning: 22 moves (was 29)" not in saved:
        raise ValueError("Missing historical output")
    moves = []
    for block in re.split(r"\n\s*Move\s+(?=\d+ @)", saved)[1:]:
        i, arrival, count = re.match(r"(\d+) @ ([\d.]+) ms\s+\((\d+) steps\)", block).groups()
        steps = []
        for j, nr, rows, nc, cols in re.findall(
                r"step (\d+): rows\((\d+)\)=(\[.*?\])\s+cols\((\d+)\)=(\[.*?\])", block):
            r, c = json.loads(rows), json.loads(cols)
            if (int(j), int(nr), int(nc)) != (len(steps), len(r), len(c)):
                raise ValueError("Malformed step")
            steps.append((r, c))
        if (int(i), int(count)) != (len(moves), len(steps)):
            raise ValueError("Malformed move")
        discard = any(v < 0 or v >= 16 for axis in steps[-1] for v in axis)
        moves.append([float(arrival), distance(steps), int(discard)])
    return moves


def read_chart(path):
    from PIL import Image
    check(path, FIGURE)
    with Image.open(path) as source:
        img = source.convert("RGB")
    palette = {(255, 0, 0): 1, (165, 42, 42): 1, (0, 128, 0): 0, (0, 255, 0): 0}
    xs = range(175, 655)
    ticks = [x for x in xs if img.getpixel((x, 404)) == (0, 0, 0)]
    chart = {"ticks": ticks}
    for name, y in (("generation", 85), ("slow", 206), ("fast", 330)):
        bars = []
        for color, group in groupby(xs, key=lambda x: img.getpixel((x, y))):
            pixels = list(group)
            if color in palette:
                bars.append([pixels[0], pixels[-1]+1, palette[color]])
        chart[name] = bars
    return chart


def replay(moves, overhead, speed):
    finish = 0
    result = []
    for t, d, _ in moves:
        start = max(t, finish)
        finish = start + (overhead + d/speed)/1000
        result.append((start, finish))
    return result


def compare(source):
    moves, chart = source["moves"], source["chart"]
    ticks = chart["ticks"]
    scale = (ticks[-1]-ticks[0])/35
    if len(ticks) != 8 or scale <= 0 or any(
            abs(px-ticks[0]-5*i*scale) > 1 for i, px in enumerate(ticks)):
        raise ValueError("Figure scale mismatch")
    if len(moves) != 22 or any(a[0] >= b[0] for a, b in zip(moves, moves[1:])):
        raise ValueError("Expected 22 ordered timestamps")
    rows = []
    metrics = dict(paper_reproduced=False, pixels_per_ms=scale, tolerance_px=1,
                   total_distance_um=sum(d for _, d, _ in moves), series={})
    for name in ("generation", *MODELS):
        bars = chart[name]
        if len(bars) != len(moves):
            raise ValueError("Bar count mismatch")
        if name == "generation":
            times = [(None, t) for t, _, _ in moves]
        else:
            times = replay(moves, *MODELS[name])
        diffs = []
        for i, ((start, end), (left, right, red)) in enumerate(zip(times, bars)):
            for edge, px, ms in (("start", left, start), ("end", right, end)):
                if ms is None:
                    continue
                paper_ms = (px-ticks[0])/scale
                delta = ms-paper_ms
                diffs.append(abs(delta*scale))
                rows.append(dict(series=name, move=i, edge=edge, pixel=px,
                                 paper_ms=round(paper_ms, 8), replay_ms=round(ms, 8),
                                 delta_ms=round(delta, 8), delta_px=round(delta*scale, 6),
                                 inside=int(abs(delta*scale) <= 1)))
        summary = dict(passed=sum(x <= 1 for x in diffs), edges=len(diffs),
                       max_error_px=round(max(diffs), 6), last_ms=round(times[-1][1], 8),
                       figure_last_ms=round((bars[-1][1]-ticks[0])/scale, 8),
                       color_matches=sum(a[2] == b[2] for a, b in zip(moves, bars)))
        if name in MODELS:
            gaps = [b[0]-a[1] for a, b in zip(times, times[1:])]
            observed = [b[0]-a[1] for a, b in zip(bars, bars[1:])]
            serial = moves[-1][0]+sum(end-start for start, end in times)
            summary.update(gaps=sum(g > 0 for g in gaps),
                           figure_gaps=sum(g > 0 for g in observed),
                           gap_pattern_matches=[g > 0 for g in gaps] == [g > 0 for g in observed],
                           idle_ms=round(sum(gaps), 8), serial_ms=round(serial, 8),
                           saved_ms=round(serial-times[-1][1], 8))
        metrics["series"][name] = summary
    return metrics, rows


def plot(rows, dest):
    import matplotlib.pyplot as plt
    fig, (top, ax) = plt.subplots(2, 1, figsize=(10.2, 5.4), layout="constrained",
                                   gridspec_kw={"height_ratios": [1, 1.15]})
    colors = {"generation": "#566279", "slow": "#007f73", "fast": "#bd531e"}
    for name, i in (("slow", 1), ("fast", 0)):
        data = [r for r in rows if r["series"] == name]
        for j, key in enumerate(("paper_ms", "replay_ms")):
            for a, b in zip(data[::2], data[1::2]):
                top.broken_barh([(a[key], b[key]-a[key])], (i+.45-.37*j,.31),
                                facecolors=colors[name], alpha=.55 if j==0 else 1,
                                edgecolors="white", linewidth=.35)
    top.set(xlabel="Time from start (ms)", xlim=(0, 35))
    top.set_yticks([1.61, 1.23, .61, .23], ["Slow   |   paper", "replay", "Fast   |   paper", "replay"])
    top.set_title("AtomFlow   /   Fig. 8      Waiting between moves", loc="left", fontweight="bold")
    ax.axhspan(-1, 1, color="#eff3f7")
    ax.axhline(0, color="#8997aa", lw=.8)
    # Each fast start coincides with packet arrival. Slow starts after
    # move zero duplicate the previous finish, so show finishes only.
    for name, color in colors.items():
        values = [r["delta_px"] for r in rows if r["series"] == name and r["edge"] == "end"]
        ax.plot(range(len(values)), values, ".-", color=color, label=name.title(), lw=1)
    ax.set(xlim=(-.4,21.4), ylim=(-1.07,1.07), xlabel="Move index", ylabel="Replay − paper (px)")
    ax.set_xticks(range(22))
    ax.legend(frameon=False, ncol=3, fontsize=9, loc="upper right")
    ax.set_title("Finish times   /   Shaded area marks the one-pixel tolerance", loc="left", fontsize=11)
    for panel in (top, ax):
        panel.spines[["top", "right"]].set_visible(False)
    fig.savefig(dest, dpi=140)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--notebook", type=Path)
    parser.add_argument("--plot", action="store_true")
    parser.add_argument("--figure", type=Path)
    parser.add_argument("--outdir", type=Path, required=True)
    args = parser.parse_args()
    if bool(args.notebook) != bool(args.figure):
        parser.error("Provide both sources or neither")
    if args.figure:
        source = dict(moves=read_moves(args.notebook), chart=read_chart(args.figure))
    else:
        source = json.loads((ARCHIVE/"inputs.json").read_text())
    metrics, rows = compare(source)
    args.outdir.mkdir(parents=True, exist_ok=True)
    for name, data, indent in (("inputs", source, None), ("metrics", metrics, 2)):
        (args.outdir/(name+".json")).write_text(json.dumps(data, indent=indent)+"\n")
    with (args.outdir/"comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    if args.plot:
        plot(rows, args.outdir/"timeline.png")


if __name__ == "__main__":
    main()
