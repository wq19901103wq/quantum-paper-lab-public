"""Replay the compact example, comparing the planned states to Fig. 2a of arXiv:2210.10364v2."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

from PIL import Image

from tetris import load_core_file, replay_selected


def read_frames(figure):
    with tempfile.TemporaryDirectory() as temp:
        prefix = Path(temp, "figure")
        subprocess.run(["pdftoppm", "-scale-to", "2000", "-png", "-singlefile", str(figure),
                        str(prefix)], check=True)
        with Image.open(prefix.with_suffix(".png")) as image:
            rgb = image.convert("RGB")
    if rgb.size != (2000, 1661):
        raise ValueError(f"Unexpected figure dimensions: {rgb.size}")
    occupied_colors = {(0, 0, 0), (153, 153, 153), (0, 105, 236)}
    frames = []
    for panel in range(12):
        x, y = 244 + 267.8 * (panel % 6), 247 + 316 * (panel // 6)
        sites = set()
        for row in range(6):
            for col in range(6):
                color = rgb.getpixel((round(x + 34.6 * col), round(y - 34.6 * row)))
                if color in occupied_colors:
                    sites.add((row, col))
                elif color != (255, 255, 255):
                    raise ValueError(f"Unknown site color at panel {panel}, {(row,col)}: {color}")
        frames.append(sites)
    return frames


def replay(initial, target, core):
    plan = core.plan_tetris(initial, target, allow_extra_atoms=True, include_noop_moves=True)
    selected_final = replay_selected(plan)
    ignored = initial - set(plan.assigned_source_sites)
    target_cols = {col for _, col in target}
    state = initial.copy()
    states, moves, clashes = [], [], []
    for step, move in enumerate(plan.moves, 1):
        sources, destinations = set(move.source_sites), set(move.target_sites)
        if destinations & ignored:
            clashes.append(dict(step=step, sites=sorted(destinations & ignored)))
        if move.kind == "row":
            row = move.selected_rows[0]
            cols = sorted(col for r, col in state if r == row)
            required = set(move.new_cols)
            available = sorted(target_cols - required)
            fill = sorted(required | set(available[:len(cols) - len(required)]))
            # This example has a single out-of-band excess atom. Leave it in place.
            if cols[len(fill):] and min(cols[len(fill):]) <= max(fill):
                raise ValueError("Unspecified surplus ordering for the compact example")
            sources = {(row, col) for col in cols[:len(fill)]}
            destinations = {(row, col) for col in fill}
        if not sources <= state or len(sources) != len(destinations) or (state - sources) & destinations:
            raise ValueError(f"Invalid endpoints in move {step}")
        state = (state - sources) | destinations
        if len(state) != len(initial):
            raise ValueError(f"Atom count changed in move {step}")
        axis = 0 if move.kind == "row" else 1
        line = (move.selected_rows if axis == 0 else move.selected_cols)[0]
        moves.append((move.kind, axis, line))
        states.append(state)
    upstream = dict(selected=len(selected_final), target_filled=len(set(selected_final) & target),
                    ignored=sorted(ignored), endpoint_clashes_if_ignored_atoms_stay=clashes)
    return states, moves, upstream


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("core", "figure", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    hashes = {name: hashlib.sha256(path.read_bytes()).hexdigest()
              for name, path in (("core", args.core), ("figure", args.figure))}
    if hashes != dict(core="135c1706aa7e892c4f92819a7c4b66edfa145910d07e790206e2c58a0a432897",
                      figure="430caf67e308986dad26cf9ef12fd845469bd61c02ebc1a7094418ee8156837b"):
        raise ValueError("Expected the pinned third-party core and v2 fig2.pdf")
    frames = read_frames(args.figure)
    initial, target = frames[0], frames[-1]
    states, moves, upstream = replay(initial, target, load_core_file(args.core))
    rows = []
    if len(states) != len(frames) - 2:
        raise ValueError("The planned move count differs from the illustrated sequence")
    for step, (state, paper, move) in enumerate(zip(states, frames[1:-1], moves), 1):
        kind, axis, line = move
        difference = state ^ paper
        rows.append(dict(step=step, kind=kind, line=line, paper_sites=sorted(paper),
                         simulated_sites=sorted(state), missing=sorted(paper - state),
                         extra=sorted(state - paper), full_match=not difference,
                         active_line_match=all(site[axis] != line for site in difference)))
    output = dict(paper="arXiv:2210.10364v2 Fig. 2a", source="https://arxiv.org/src/2210.10364v2",
                  sha256=hashes, coordinates="(row from bottom, column from left), zero-based",
                  initial=sorted(initial), target=sorted(target), upstream_selected_only=upstream,
                  moves=rows, active_lines_matched=sum(row["active_line_match"] for row in rows),
                  full_states_matched=sum(row["full_match"] for row in rows),
                  target_filled=len(target & states[-1]), outside_target=sorted(states[-1] - target))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
