"""Read the six vertical-axis ticks per panel in the original page-3 bitmap."""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import median


def ticks(buf, x):
    runs = []
    for y in range(45, 1280):
        if buf[3*(1898*y+x)] < 100:
            if not runs or y > runs[-1][-1]+1:
                runs.append([])
            runs[-1].append(y)
    if len(runs) != 6 or not all(3 <= len(run) <= 9 for run in runs):
        raise ValueError("unexpected tick marks")
    return [median(run) for run in runs]


def read(path):
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != '9da3bb13079307ca6bc55aaafb0a223a7e565bc2fd0199fab9f089a13b142e76':
        raise ValueError("expected 600 dpi RGB PPM from BK98 p. 871")
    buf = data.split(b'\n', 3)[3]
    panels = {}
    for name, start in (("input", 110), ("quantum", 1131)):
        columns = [ticks(buf, x) for x in range(start, start+5)]
        centers = [median(a) for a in zip(*columns)]
        panels[name] = dict(first_column=start, tick_centers=centers,
                            scale=(centers[-1]-centers[0])/(.4+.6))
    return dict(ppm_sha256=digest, tick_labels=[.4, .2, 0, -.2, -.4, -.6], panels=panels)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ppm", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(read(args.ppm), indent=2)+"\n", encoding="utf-8")
