#!/usr/bin/env python3
"""Replay Zhang Fig. 19 with explicit source and detector reference planes."""
import argparse
import csv
from dataclasses import replace
import json
import math
from pathlib import Path

from zhang_joint import DIGEST, TOL, load
import zhang_loss
from zhang_teleport import Optics, decibels, fidelity, linear, victor_variance

VICTOR = Optics()
BOB = replace(VICTOR, xi5=1, alpha_v=1)
TRANSMISSION = VICTOR.xi5**2 * VICTOR.alpha_v
OVERLAP = .985**2
MONITOR = .988 * .990**2
PROPAGATION = .943
SOURCES = {"square": ("observed_s", "observed_a"), "triangle": ("squeezed", "anti")}
MEASURED = OVERLAP / (.988 * .972**2)
MODEL = OVERLAP / MONITOR
READINGS = {
    "common-.972": (MEASURED, MEASURED),
    "common-.990": (MODEL, MODEL),
    "effective-theory": (MEASURED, 1.0),
    "undo-theory-monitor": (MEASURED, MODEL / PROPAGATION),
    "undo-theory-propagation": (MODEL, MODEL / PROPAGATION),
}


def transfer(variance, scale):
    return 1 + scale * (variance - 1)


def at_port(pair, optics, scale):
    s, a = (transfer(v, scale) for v in pair)
    return fidelity(*(victor_variance(s, a, optics, quadrature=axis) for axis in ("x", "p")))


def power_map(points):
    mapped = {round(x): linear(y) for x, y in points}
    if len(mapped) != len(points):
        raise ValueError("ambiguous rounded pump powers")
    return mapped


def compare(data):
    rows = []
    for branch_index, (branch, labels) in enumerate(SOURCES.items()):
        inputs = [power_map(data[10, label]) for label in labels]
        for power, paper in data[19, branch]:
            mw = round(power)
            pair = tuple(values[mw] for values in inputs) if mw else (1., 1.)
            for name, scales in READINGS.items():
                scale = scales[branch_index]
                for port, optics in (("Bob", BOB), ("Victor", VICTOR)):
                    rows.append(row(branch, power, paper, at_port(pair, optics, scale),
                                    name, port, scale))
    measured = power_map(data[18, "victor"])
    for power, paper in data[19, "circle"]:
        variance = measured[round(power)]
        rows.append(row("circle", power, paper, fidelity(variance, variance),
                        "offline", "Victor", 1.))
    return rows


def forward_triangles(data):
    """Replay the Fig. 8 loss inference without consuming Fig. 10 curve values."""
    gains = [(p, g) for p, g in data[8, "gain"] if g < 140 - 1e-8]
    for e in (.019, .021):
        losses = [(p, zhang_loss.loss_from_gain(p, g, e)) for p, g in gains]
        for power, paper in data[19, "triangle"]:
            mw = round(power)
            for mode in ("HWHM", "length"):
                pair = None
                if mw == 0:
                    pair = (1., 1.)
                elif gains[0][0] <= mw <= gains[-1][0]:
                    loss = zhang_loss.interp(losses, mw)
                    bandwidth = zhang_loss.B if mode == "HWHM" else (
                        4 * math.pi * 1.475e6 * .48 / (299792458 * (.10 + loss)))
                    pair = zhang_loss.spectrum(mw, loss, e, bandwidth)
                for port, optics in (("Bob", BOB), ("Victor", VICTOR)):
                    value = None if pair is None else at_port(pair, optics, 1.)
                    yield row("triangle", power, paper, value, f"forward-{e}/{mode}", port, 1.)


def row(branch, power, paper, model, reading, port, scale):
    delta = None if model is None else model - paper
    return dict(branch=branch, power_mw=power, paper=paper, model=model, delta=delta,
                reading=reading, port=port, excess_noise_scale=scale, tolerance=TOL,
                passed=delta is not None and abs(delta) <= TOL)


def port_audit():
    s, a = linear(-3.97), linear(7)
    bob = victor_variance(s, a, BOB)
    victor = victor_variance(s, a, VICTOR, math.sqrt(TRANSMISSION))
    return dict(bob_db_at_unit_gain=decibels(bob),
                victor_gain_with_bob_unit_gain=math.sqrt(TRANSMISSION),
                victor_db_fixed_electronics=decibels(victor),
                victor_db_retuned=decibels(victor_variance(s, a, VICTOR)),
                passive_loss_residual=victor - transfer(bob, TRANSMISSION),
                passive_inverse_of_3_54_db=decibels(transfer(linear(3.54), 1 / TRANSMISSION)),
                paper_corrected_noise_db=3.47)


def final_print(rows):
    """Post-run comparison to the printed Fig. 19, without changing any inputs."""
    # Pixel rows in the journal's 900 x 556 image. The two markers at 0 overlap.
    marks = {"square": [251, 212, 146, 128, 110, 102],
             "triangle": [192, 150, 103, 76, 49, 37]}
    selected = {(r["branch"], round(r["power_mw"])): r for r in rows
                if r["reading"] == "effective-theory" and r["port"] == "Victor"}
    check = []
    for branch, centers in marks.items():
        for mw, y in zip((7, 12, 20, 30, 45, 60), centers, strict=True):
            r = selected[branch, mw]
            value = .50 + (419 - y) * .20 / (419 - 38)
            check.append(dict(branch=branch, mw=mw, y_px=y, estimate=value,
                              v1_minus_print=r["paper"] - value, model_minus_print=r["model"] - value))
    return check


def metrics(rows):
    summary = {}
    for r in rows:
        key = "/".join(r[field] for field in ("reading", "port", "branch"))
        group = summary.setdefault(key, dict(passed=0, total=0, missing=0, worst=None))
        group["total"] += 1
        group["passed"] += r["passed"]
        if r["delta"] is None:
            group["missing"] += 1
        elif group["worst"] is None or abs(r["delta"]) > abs(group["worst"]["delta"]):
            group["worst"] = r
    return dict(source="quant-ph/0207076v1", vertices_sha256=DIGEST, tolerance=TOL,
                paper_reproduced=False, port_audit=port_audit(), summary=summary,
                final_print_nonzero=final_print(rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="path to metrics.json")
    output = parser.parse_args().output
    rows = compare(load()) + list(forward_triangles(zhang_loss.load()))
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    output.write_text(json.dumps(metrics(rows), indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
