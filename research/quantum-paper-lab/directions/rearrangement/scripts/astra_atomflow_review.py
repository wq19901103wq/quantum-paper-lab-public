"""Offline AtomFlow timing sensitivity review. All costs are scenario cycles."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULT = Path("results/astra-atomflow-review-20261217")
REF = Path("references/atomflow-hls")
PRIOR = Path("results/atomflow-100mhz-cycles-20261217/metrics.json")
CPU = Path("results/atomflow-cpu-compatible-20261102/metrics.json")
INPUTS = [REF / name for name in ("atomflow_controller.cpp", "paper-sec4.txt",
                                  "hls_config_atomflow.cfg")] + [
    PRIOR, CPU, Path("ATOMFLOW_COMPARISON.md"), Path("scripts/atomflow_cpu/hls_stream.h"),
    Path("scripts/astra_atomflow_review.py"), Path("tests/test_astra_atomflow_review.py"),
    RESULT / "protocol.md"]
CLOCK = 100_000  # cycles/ms
Z, ATOMS, TARGETS = 16**2, 125, 96
CAPACITY = 256**2
BEATS = 320 * 8 // 512


def timing():
    total, first = 253 * CLOCK // 10, 4 * CLOCK
    common = (24 + 6) * CLOCK // 10
    tail = total - first
    return dict(total=total, first_ps=first, first_budget=first-common,
                rearrangement=total-common, uncertainty=2*CLOCK//10,
                tail=tail, mean_tail_interval=tail/21)


def costs(moves, cols):
    grid = 16 * cols
    active = grid * moves
    nested = active * (16 + cols)
    capacity = CAPACITY * moves
    beats = BEATS * moves
    # Each row stands alone. In particular, serial reads replace ideal reads.
    return {
        "target_ideal_to_serial": (Z, 300*Z),
        "target_serial_only": (100*Z, 300*Z),
        "divmod": (Z, 2*32*Z),
        "target_plus_divmod": (2*Z, (300+64)*Z),
        "resize_clear": (grid+Z, 2*CAPACITY),
        "score_after_sort": (Z, Z+16*32),
        "mask_extra": (0, 24*ATOMS),
        "encoder_including_wire": (beats, beats+64*moves),
        "wire_ready": (beats, beats),
        "move_ddr_writeback": (0, 0),
        "active_per_move": (active, 2*active),
        "nested_per_move": (nested, 2*nested),
        "nested_serial32": (32*nested, 32*nested),
        "capacity_per_move": (capacity, 2*capacity),
        "capacity_before_first_if_one_pass": (CAPACITY, 2*CAPACITY),
        "consumer_tail_wait": (0, (moves-1)*2*CLOCK),
    }


def review():
    if "clock=10ns" not in (ROOT/INPUTS[2]).read_text().splitlines():
        raise ValueError("Expected a 100 MHz reference clock")
    cpu = json.loads((ROOT/CPU).read_text())
    sample = next(x for x in cpu["datasets"] if x["zone"] == "16x16")
    if (sample["grid"], sample["moves"], sample["detected_atoms"],
            sample["targets"], sample["filled"]) != ("16x32", 26, ATOMS, TARGETS, TARGETS):
        raise ValueError("Unexpected revised workload")
    prior = json.loads((ROOT/PRIOR).read_text())["source_determinable"]
    cases = {}
    for name, moves, cols, source in [
        ("paper22", 22, 16, prior["base_16x16_paper22"]),
        ("fixed26", 26, 16, prior["sensitivities"]["repo_26_moves"]),
        ("revised26", 26, 32, prior["sensitivities"]["repo_grid_16x32_26_moves"]),
    ]:
        ranges = costs(moves, cols)
        t = source["total"]
        ranges["prior_loop_model"] = (t["lower"], t["upper_s3_invoked"])
        cases[name] = dict(moves=moves, grid=[16, cols], beats=moves*BEATS,
                           scenario_cycles=ranges)
    window = timing()
    upper = cases["paper22"]["scenario_cycles"]["prior_loop_model"][1]
    return dict(scope="conditional sensitivity only, no measured II or FIFO timing",
                cycles_per_ms=CLOCK, sites=Z, atoms=ATOMS, targets=TARGETS,
                table_I_cycles=window, gap_above_prior_upper=window["rearrangement"]-upper,
                cases=cases)


def dump(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(out):
    data = review()
    out.mkdir(parents=True, exist_ok=True)
    dump(out/"metrics.json", data)
    with (out/"comparison.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["case", "moves", "mechanism", "low_cycles", "high_cycles",
                         "can_reach_million"])
        for name, case in data["cases"].items():
            for key, (low, high) in case["scenario_cycles"].items():
                writer.writerow([name, case["moves"], key, low, high, int(high >= 10**6)])
    hashes = {str(p): digest(ROOT/p) for p in INPUTS}
    for file in ["metrics.json", "comparison.csv"]:
        hashes[str(RESULT/file)] = digest(out/file)
    dump(out/"run.json", dict(status="passed", exit_code=0,
                              command="python3 -B scripts/astra_atomflow_review.py",
                              sha256=hashes))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT/RESULT)
    main(parser.parse_args().output)
