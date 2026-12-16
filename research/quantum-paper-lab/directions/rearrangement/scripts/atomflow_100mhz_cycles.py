"""Theoretical 100 MHz cycle interval for the AtomFlow 16x16 rearrangement kernel.

Source-visible loop bounds come from references/atomflow-hls/atomflow_controller.cpp
and references/atomflow-hls/paper-sec4.txt.  This is a transparent loop-count model,
not HLS synthesis, RTL simulation, or a board measurement.  Python 3 standard library
only; deterministic output (no timestamps or private paths).
"""

import argparse
import csv
import json
from pathlib import Path

CLOCK_MHZ = 100
CLOCK_NS = 10
CYCLES_PER_MS = 100_000

ROWS = 16
COLS = 16
ZONE_ROWS = 16
ZONE_COLS = 16
N_SITES = 256
ZONE_SITES = 256
DETECTED_ATOMS = 125
TARGET_SITES = 96
MOVES_PAPER = 22
MOVES_REPO = 26
BEATS_PER_MOVE = 5  # 320-byte packet / 64-byte (512-bit) beat

PAPER_REARR_MS = 22.3
PAPER_REARR_CYCLES = 2_230_000
PAPER_FIRST_MS = 4.0
PAPER_FIRST_CYCLES = 400_000
PAPER_IMAGE_MS = 2.4
PAPER_IMAGE_CYCLES = 240_000
PAPER_INTERFACE_MS = 0.6
PAPER_INTERFACE_CYCLES = 60_000
PAPER_TOTAL_MS = 25.3
PAPER_TOTAL_CYCLES = 2_530_000

S0_MASK_SERIAL_EXTRA = 24   # 25 sequential neighborhood reads minus base site cycle
S0_MASK_TWO_PORT_EXTRA = 12  # ceil(25/2)-1 if cyclic factor=2 only gives two ports
S1_SELECT_WIDTH = 16
S2_LIST_PASSES_UPPER = (1, 1, 2)  # discard A, scatter/park A, fill+compaction 2*(A+T)
ENCODER_MAX_STEPS = 4
ENCODER_SELECTIONS_PER_STEP = 32  # up to 16 row + 16 column selections
ENCODER_UNROLL = 2
ENCODER_PACK_CYCLES_UPPER = (
    ENCODER_MAX_STEPS * ENCODER_SELECTIONS_PER_STEP // ENCODER_UNROLL
)  # 64
S3_II = 2

FORMULAS = {
    "controller_prefix": "C_ctrl = C_val + C_state + C_target + C_score = Z+Z+Z+Z = 4Z",
    "S0": (
        "C_S0 = S + k_mask*A + k_append*(A+T); ideal k_mask=0, "
        "serial 25-neighbor k_mask=24 (two-port k_mask=12), k_append=1"
    ),
    "S1": "C_S1 = I1*Lc + M1*(16+16)",
    "S2": "C_S2 = A+T (fused lower) .. 4*A+2*T (discard+scatter/fill+compaction upper)",
    "encoder": "C_enc = M*(5 + C_pack), C_pack=0 lower .. 64 upper = 4*32/2 (UNROLL=2)",
    "S3": (
        "D=0 -> 0; invoked lower=2*(I_low+A+T+1); "
        "upper=2*(I_def_high*I_high + D*(A+T)) with D=T"
    ),
    "total_lower": "C_ctrl + C_S0_low + C_S1_low + C_S2_low + 0 + C_enc_low",
    "total_upper": "C_ctrl + C_S0_up + C_S1_up + C_S2_up + C_S3_up + C_enc_up",
}


def _ms(cycles):
    return cycles / CYCLES_PER_MS


def compute_case(rows, cols, zone_rows, zone_cols, atoms, targets, moves,
                 s1_moves_central=5):
    """Return source-visible loop-count bounds for one geometry/move count."""
    n_sites = rows * cols
    zone_sites = zone_rows * zone_cols
    sweep = n_sites
    # paper-sec4 says indices are processed sequentially but gives no count.
    # One axis is the low assumption; both specialized lanes is the high one.
    i_low = max(rows, cols)
    i_high = rows + cols
    corridor_length = max(rows, cols)

    ctrl_loops = {
        "atom_validation": {
            "cycles": zone_sites,
            "formula": "atomLocationsSize = Z (II=1, controller.cpp lines 176-196)",
            "source_pragma": "PIPELINE II=1",
        },
        "emissions_to_statearray": {
            "cycles": zone_sites,
            "formula": "Z iterations; runtime div/mod, no PIPELINE pragma (lines 25-32)",
            "source_pragma": "none; II synthesis-dependent",
        },
        "load_target_geometry": {
            "cycles": zone_sites,
            "formula": "Zr*Zc = Z; nested loops, scalar targetGeometry_mem read, no PIPELINE pragma (lines 47-54)",
            "source_pragma": "none; AXI-M read II synthesis-dependent",
        },
        "score_targets": {
            "cycles": zone_sites,
            "formula": "Zr*Zc = Z inner iterations at II=1; outer rows not pipelined (lines 292-302)",
            "source_pragma": "inner PIPELINE II=1",
        },
    }
    ctrl_lower = sum(x["cycles"] for x in ctrl_loops.values())
    ctrl_upper = ctrl_lower

    s0_lower = sweep
    s0_partition_upper = (
        sweep + S0_MASK_TWO_PORT_EXTRA * atoms + (atoms + targets)
    )
    s0_upper = sweep + S0_MASK_SERIAL_EXTRA * atoms + (atoms + targets)

    s1_lower = i_low * corridor_length
    s1_center_m1 = min(s1_moves_central, moves)
    s1_central = i_low * corridor_length + s1_center_m1 * 2 * S1_SELECT_WIDTH
    s1_upper = (
        i_high * corridor_length
        + min(i_high, moves) * 2 * S1_SELECT_WIDTH
    )

    s2_lower = atoms + targets
    s2_upper = (
        S2_LIST_PASSES_UPPER[0] * atoms
        + S2_LIST_PASSES_UPPER[1] * atoms
        + S2_LIST_PASSES_UPPER[2] * (atoms + targets)
    )  # A + A + 2*(A+T) = 4A + 2T

    enc_lower = BEATS_PER_MOVE * moves
    enc_upper = (BEATS_PER_MOVE + ENCODER_PACK_CYCLES_UPPER) * moves

    s3_skip = 0
    s3_invoked_lower = S3_II * (i_low + atoms + targets + 1)
    s3_invoked_upper = S3_II * (
        i_high * i_high + targets * (atoms + targets)
    )

    total_lower = ctrl_lower + s0_lower + s1_lower + s2_lower + s3_skip + enc_lower
    total_upper_skip = (
        ctrl_upper + s0_upper + s1_upper + s2_upper + s3_skip + enc_upper
    )
    total_upper_invoked = (
        ctrl_upper + s0_upper + s1_upper + s2_upper + s3_invoked_upper + enc_upper
    )
    total_upper_partition = (
        ctrl_upper
        + s0_partition_upper
        + s1_upper
        + s2_upper
        + s3_invoked_upper
        + enc_upper
    )

    first_before_s3_lower = ctrl_lower + s0_lower + s1_lower + BEATS_PER_MOVE
    first_before_s3_upper = (
        ctrl_upper + s0_upper + s1_upper + BEATS_PER_MOVE + ENCODER_PACK_CYCLES_UPPER
    )
    first_absolute_upper = (
        ctrl_upper
        + s0_upper
        + s1_upper
        + s2_upper
        + s3_invoked_upper
        + BEATS_PER_MOVE
        + ENCODER_PACK_CYCLES_UPPER
    )

    return {
        "parameters": {
            "rows": rows,
            "cols": cols,
            "zone_rows": zone_rows,
            "zone_cols": zone_cols,
            "N_sites": n_sites,
            "Z_zone_sites": zone_sites,
            "A_atoms": atoms,
            "T_targets": targets,
            "M_moves": moves,
            "I_low": i_low,
            "I_high": i_high,
            "corridor_length": corridor_length,
            "beats_per_move": BEATS_PER_MOVE,
            "total_beats": BEATS_PER_MOVE * moves,
        },
        "stages": {
            "controller_prefix": {
                "lower": ctrl_lower,
                "upper": ctrl_upper,
                "formula": FORMULAS["controller_prefix"],
                "loops": ctrl_loops,
            },
            "S0_classification": {
                "lower": s0_lower,
                "upper": s0_upper,
                "two_port_partition_upper": s0_partition_upper,
                "formula": FORMULAS["S0"],
            },
            "S1_corridor_clearing": {
                "lower": s1_lower,
                "upper": s1_upper,
                "central_m1": s1_center_m1,
                "central": s1_central,
                "formula": FORMULAS["S1"],
            },
            "S2_channel_sorting": {
                "lower": s2_lower,
                "upper": s2_upper,
                "formula": FORMULAS["S2"],
            },
            "S3_deficiency_resolution": {
                "skipped": s3_skip,
                "invoked_lower": s3_invoked_lower,
                "invoked_upper": s3_invoked_upper,
                "formula": FORMULAS["S3"],
            },
            "move_encoder_stream": {
                "lower": enc_lower,
                "upper": enc_upper,
                "pack_cycles_upper": ENCODER_PACK_CYCLES_UPPER,
                "formula": FORMULAS["encoder"],
            },
        },
        "total": {
            "lower": total_lower,
            "upper_s3_skipped": total_upper_skip,
            "upper_s3_invoked": total_upper_invoked,
            "upper_two_port_s0_s3_invoked": total_upper_partition,
            "lower_ms": _ms(total_lower),
            "upper_s3_skipped_ms": _ms(total_upper_skip),
            "upper_s3_invoked_ms": _ms(total_upper_invoked),
            "formula_lower": FORMULAS["total_lower"],
            "formula_upper": FORMULAS["total_upper"],
        },
        "first_packet": {
            "before_s3_lower": first_before_s3_lower,
            "before_s3_upper": first_before_s3_upper,
            "absolute_upper": first_absolute_upper,
            "before_s3_upper_ms": _ms(first_before_s3_upper),
            "absolute_upper_ms": _ms(first_absolute_upper),
        },
    }


def evaluate():
    base = compute_case(
        ROWS, COLS, ZONE_ROWS, ZONE_COLS,
        DETECTED_ATOMS, TARGET_SITES, MOVES_PAPER,
    )
    repo_26 = compute_case(
        ROWS, COLS, ZONE_ROWS, ZONE_COLS,
        DETECTED_ATOMS, TARGET_SITES, MOVES_REPO,
    )
    repo_grid_16x32 = compute_case(
        ROWS, 32, ZONE_ROWS, ZONE_COLS,
        DETECTED_ATOMS, TARGET_SITES, MOVES_REPO,
    )

    source_lower = base["total"]["lower"]
    source_upper_skip = base["total"]["upper_s3_skipped"]
    source_upper = base["total"]["upper_s3_invoked"]
    paper_gap_from_upper = PAPER_REARR_CYCLES - source_upper
    paper_gap_from_lower = PAPER_REARR_CYCLES - source_lower
    first_residual = (
        PAPER_FIRST_CYCLES - PAPER_IMAGE_CYCLES - PAPER_INTERFACE_CYCLES
    )
    first_gap = first_residual - base["first_packet"]["before_s3_upper"]

    moves = MOVES_PAPER
    atoms = DETECTED_ATOMS
    n_sites = N_SITES
    i_high = base["parameters"]["I_high"]
    gap = paper_gap_from_upper
    hypotheses = {
        "required_extra_cycles_above_source_upper": gap,
        "full_grid_rescan_every_move_cycles_per_site": gap / (moves * n_sites),
        "both_axis_index_grid_rescan_every_move_cycles_per_site": gap
        / (moves * i_high * n_sites),
        "fixed_256x256_capacity_scans": gap / (256 * 256),
        "single_target_load_cycles_per_access": gap / (ZONE_SITES),
        "scalar_target_load_each_move_cycles_per_access": gap
        / (moves * ZONE_SITES),
        "stream_cycles_per_beat_paper22": gap / (moves * BEATS_PER_MOVE),
        "stream_cycles_per_beat_repo26": gap
        / (MOVES_REPO * BEATS_PER_MOVE),
        "stream_cycles_per_packet_paper22": gap / moves,
        "stream_cycles_per_packet_repo26": gap / MOVES_REPO,
    }
    findings = [
        (
            "Source-visible loop trips give "
            f"{source_lower:,}–{source_upper:,} cycles "
            f"({_ms(source_lower):.5f}–{_ms(source_upper):.5f} ms); "
            f"with S3 skipped the upper bound is {source_upper_skip:,} cycles. "
            f"This is only {100.0 * source_upper / PAPER_REARR_CYCLES:.2f}% of "
            "the paper's 2,230,000 rearrangement cycles."
        ),
        (
            "The 5x5 neighborhood mask is one cycle per site only if the paper's "
            "'25 sites per cycle' claim survives synthesis; serializing the 25 "
            "reads still adds only 3,000 cycles for 125 atoms."
        ),
        (
            "Controller load_target_geometry performs 256 scalar reads without "
            "a PIPELINE pragma. At 100-300 cycles per scalar AXI-M read this is "
            "25,600-76,800 cycles once, not 2.15M; emissions_to_statearray also "
            "has no PIPELINE pragma but only 256 iterations."
        ),
        (
            "The paper explicitly states no intermediate DDR write-back and "
            "streams each 320-byte move as 5 beats of 512 bits; 22/26 moves are "
            "110/130 beats, or 110/130 cycles at one beat per cycle. Stream "
            "bandwidth or DDR write-back cannot explain the gap."
        ),
        (
            f"The remaining {gap:,} cycles is ~{gap / moves:,.0f} cycles per "
            f"move (22 moves) or ~{gap / MOVES_REPO:,.0f} per move (26 moves), "
            f"~{gap / (moves * n_sites):,.1f} cycles per grid site if every move "
            "rescanned all 256 sites, or ~"
            f"{gap / (256 * 256):,.1f} full 256x256 fixed-capacity passes. "
            "Candidates requiring HLS/upstream-sorter evidence are non-pipelined "
            "outer index loops, repeated full-list/full-grid scans or clears, "
            "fixed-capacity list scrubbing, and AXI-Stream FIFO/PS packet-drain "
            "or polling overhead (~0.99 ms per packet)."
        ),
        (
            "The provided references omit sortLatticeByRowParallel_HLS "
            "implementation details and the Vitis HLS csynth report, so the "
            "exact cause and any fitted constant cannot be determined here."
        ),
    ]

    return {
        "paper": "arXiv:2607.11490",
        "scope": (
            "100 MHz source-visible loop-count interval for AtomFlow 16x16 "
            "rearrangement; not HLS synthesis, RTL simulation, or board measurement"
        ),
        "clock": {
            "mhz": CLOCK_MHZ,
            "period_ns": CLOCK_NS,
            "cycles_per_ms": CYCLES_PER_MS,
        },
        "paper_table1_16x16": {
            "sites": N_SITES,
            "detected_atoms": DETECTED_ATOMS,
            "targets": TARGET_SITES,
            "paper_moves": MOVES_PAPER,
            "paper_packets_beats": MOVES_PAPER * BEATS_PER_MOVE,
            "repo_moves": MOVES_REPO,
            "repo_packets_beats": MOVES_REPO * BEATS_PER_MOVE,
            "total_ms": PAPER_TOTAL_MS,
            "total_cycles": PAPER_TOTAL_CYCLES,
            "image_ms": PAPER_IMAGE_MS,
            "image_cycles": PAPER_IMAGE_CYCLES,
            "interface_ms": PAPER_INTERFACE_MS,
            "interface_cycles": PAPER_INTERFACE_CYCLES,
            "rearrangement_ms": PAPER_REARR_MS,
            "rearrangement_cycles": PAPER_REARR_CYCLES,
            "first_packet_ms": PAPER_FIRST_MS,
            "first_packet_cycles": PAPER_FIRST_CYCLES,
        },
        "formulas": FORMULAS,
        "source_determinable": {
            "base_16x16_paper22": base,
            "sensitivities": {
                "repo_26_moves": repo_26,
                "repo_grid_16x32_26_moves": repo_grid_16x32,
            },
        },
        "comparison_to_paper": {
            "paper_rearrangement_cycles": PAPER_REARR_CYCLES,
            "paper_rearrangement_ms": PAPER_REARR_MS,
            "paper_first_packet_cycles": PAPER_FIRST_CYCLES,
            "paper_first_packet_ms": PAPER_FIRST_MS,
            "paper_image_cycles": PAPER_IMAGE_CYCLES,
            "paper_interface_cycles": PAPER_INTERFACE_CYCLES,
            "first_packet_residual_after_image_interface_cycles": first_residual,
            "first_packet_residual_ms": _ms(first_residual),
            "source_total_lower_cycles": source_lower,
            "source_total_lower_ms": _ms(source_lower),
            "source_total_upper_s3_skipped_cycles": source_upper_skip,
            "source_total_upper_s3_skipped_ms": _ms(source_upper_skip),
            "source_total_upper_s3_invoked_cycles": source_upper,
            "source_total_upper_s3_invoked_ms": _ms(source_upper),
            "paper_minus_source_lower_cycles": paper_gap_from_lower,
            "paper_minus_source_upper_cycles": paper_gap_from_upper,
            "paper_over_source_lower": PAPER_REARR_CYCLES / source_lower,
            "paper_over_source_upper": PAPER_REARR_CYCLES / source_upper,
            "source_upper_pct_of_paper_rearrangement": 100.0
            * source_upper
            / PAPER_REARR_CYCLES,
            "source_lower_pct_of_paper_rearrangement": 100.0
            * source_lower
            / PAPER_REARR_CYCLES,
            "first_packet_source_before_s3_lower_cycles": base["first_packet"][
                "before_s3_lower"
            ],
            "first_packet_source_before_s3_upper_cycles": base["first_packet"][
                "before_s3_upper"
            ],
            "first_packet_source_absolute_upper_cycles": base["first_packet"][
                "absolute_upper"
            ],
            "first_packet_gap_after_image_interface_cycles": first_gap,
            "first_packet_source_upper_below_residual": first_gap > 0,
            "repo_26_source_total_lower_cycles": repo_26["total"]["lower"],
            "repo_26_source_total_upper_s3_invoked_cycles": repo_26["total"][
                "upper_s3_invoked"
            ],
            "repo_grid_16x32_26_source_total_upper_s3_invoked_cycles": repo_grid_16x32[
                "total"
            ]["upper_s3_invoked"],
        },
        "diagnosis": {
            "gap_cycles": gap,
            "hypothesis_thresholds": hypotheses,
            "findings": findings,
            "blocked_checks": [
                "Vitis HLS csynth report (loop II, launch/drain, BRAM/AXI latency, resource/timing)",
                "upstream sortLatticeByRow.cpp/headers for S0-S3 loop bounds and list capacities",
                "AXI-Stream FIFO/PS drain timing on the ZCU216 measurement setup",
            ],
            "unsupported_explanations": [
                "intermediate DDR write-back (paper says moves are not written back to DDR)",
                "raw 320-byte AXI-Stream bandwidth (110/130 beats cannot take 2.23M cycles without huge backpressure)",
                "5x5 mask alone (even fully serialized, 24*125 = 3,000 extra cycles)",
            ],
            "verdict": (
                "source scan volume is tens of thousands of cycles or less, far below "
                "2,230,000 cycles; 2.23M must be dominated by synthesis/schedule "
                "constants, repeated non-pipelined outer/full-capacity scans, or "
                "PS/AXI-Stream drain overhead not visible in the provided source"
            ),
        },
    }


def comparison_rows(data):
    base = data["source_determinable"]["base_16x16_paper22"]
    stages = base["stages"]
    total = base["total"]
    first = base["first_packet"]
    rows = []

    def add(item, scenario, lower, upper, paper_cycles=None, formula=""):
        row = {
            "item": item,
            "scenario": scenario,
            "lower_cycles": lower,
            "upper_cycles": upper,
            "lower_ms": _ms(lower) if lower is not None else None,
            "upper_ms": _ms(upper) if upper is not None else None,
            "paper_cycles": paper_cycles,
            "paper_ms": _ms(paper_cycles) if paper_cycles is not None else None,
            "paper_minus_lower_cycles": (
                paper_cycles - lower
                if paper_cycles is not None and lower is not None
                else None
            ),
            "paper_minus_upper_cycles": (
                paper_cycles - upper
                if paper_cycles is not None and upper is not None
                else None
            ),
            "paper_over_lower": (
                paper_cycles / lower
                if paper_cycles is not None and lower
                else None
            ),
            "paper_over_upper": (
                paper_cycles / upper
                if paper_cycles is not None and upper
                else None
            ),
            "formula": formula,
        }
        rows.append(row)

    scenario = "paper_16x16_22moves"
    add(
        "controller_prefix", scenario,
        stages["controller_prefix"]["lower"],
        stages["controller_prefix"]["upper"],
        formula=stages["controller_prefix"]["formula"],
    )
    add(
        "S0_classification", scenario,
        stages["S0_classification"]["lower"],
        stages["S0_classification"]["upper"],
        formula=stages["S0_classification"]["formula"],
    )
    add(
        "S1_corridor_clearing", scenario,
        stages["S1_corridor_clearing"]["lower"],
        stages["S1_corridor_clearing"]["upper"],
        formula=stages["S1_corridor_clearing"]["formula"],
    )
    add(
        "S2_channel_sorting", scenario,
        stages["S2_channel_sorting"]["lower"],
        stages["S2_channel_sorting"]["upper"],
        formula=stages["S2_channel_sorting"]["formula"],
    )
    add(
        "S3_deficiency_skipped", scenario,
        stages["S3_deficiency_resolution"]["skipped"],
        stages["S3_deficiency_resolution"]["skipped"],
        formula="D=0 -> 0",
    )
    add(
        "S3_deficiency_invoked", scenario,
        stages["S3_deficiency_resolution"]["invoked_lower"],
        stages["S3_deficiency_resolution"]["invoked_upper"],
        formula=stages["S3_deficiency_resolution"]["formula"],
    )
    add(
        "move_encoder_stream", scenario,
        stages["move_encoder_stream"]["lower"],
        stages["move_encoder_stream"]["upper"],
        formula=stages["move_encoder_stream"]["formula"],
    )
    add(
        "total_source_s3_skipped", scenario,
        total["lower"], total["upper_s3_skipped"],
        paper_cycles=PAPER_REARR_CYCLES,
        formula=total["formula_lower"],
    )
    add(
        "total_source_s3_invoked", scenario,
        total["lower"], total["upper_s3_invoked"],
        paper_cycles=PAPER_REARR_CYCLES,
        formula=total["formula_upper"],
    )
    add(
        "first_packet_source_before_s3", scenario,
        first["before_s3_lower"], first["before_s3_upper"],
        paper_cycles=PAPER_FIRST_CYCLES,
        formula="C_ctrl + S0 + S1 + one packet",
    )
    add(
        "first_packet_source_absolute_upper", scenario,
        first["before_s3_lower"], first["absolute_upper"],
        paper_cycles=PAPER_FIRST_CYCLES,
        formula="C_ctrl + S0 + S1 + S2 + S3_upper + one packet",
    )
    add(
        "paper_rearrangement", "paper_reference",
        PAPER_REARR_CYCLES, PAPER_REARR_CYCLES,
        paper_cycles=PAPER_REARR_CYCLES,
        formula="22.3 ms * 100 MHz",
    )
    add(
        "paper_first_packet", "paper_reference",
        PAPER_FIRST_CYCLES, PAPER_FIRST_CYCLES,
        paper_cycles=PAPER_FIRST_CYCLES,
        formula="4.0 ms * 100 MHz",
    )
    add(
        "paper_image_analysis", "paper_reference",
        PAPER_IMAGE_CYCLES, PAPER_IMAGE_CYCLES,
        paper_cycles=PAPER_IMAGE_CYCLES,
        formula="2.4 ms * 100 MHz",
    )
    add(
        "paper_control_interface", "paper_reference",
        PAPER_INTERFACE_CYCLES, PAPER_INTERFACE_CYCLES,
        paper_cycles=PAPER_INTERFACE_CYCLES,
        formula="0.6 ms * 100 MHz",
    )
    residual = data["comparison_to_paper"][
        "first_packet_residual_after_image_interface_cycles"
    ]
    add(
        "first_packet_residual_after_image_interface", "paper_reference",
        residual, residual,
        paper_cycles=PAPER_FIRST_CYCLES,
        formula="400,000 - 240,000 - 60,000",
    )
    repo = data["source_determinable"]["sensitivities"]["repo_26_moves"]
    add(
        "total_source_repo26", "repo_26_moves",
        repo["total"]["lower"], repo["total"]["upper_s3_invoked"],
        paper_cycles=PAPER_REARR_CYCLES,
        formula=total["formula_upper"],
    )
    repo_grid = data["source_determinable"]["sensitivities"][
        "repo_grid_16x32_26_moves"
    ]
    add(
        "total_source_repo_grid16x32_26", "repo_grid_16x32_26moves",
        repo_grid["total"]["lower"], repo_grid["total"]["upper_s3_invoked"],
        paper_cycles=PAPER_REARR_CYCLES,
        formula=total["formula_upper"],
    )
    return rows


CSV_FIELDS = [
    "item",
    "scenario",
    "lower_cycles",
    "upper_cycles",
    "lower_ms",
    "upper_ms",
    "paper_cycles",
    "paper_ms",
    "paper_minus_lower_cycles",
    "paper_minus_upper_cycles",
    "paper_over_lower",
    "paper_over_upper",
    "formula",
]


def write(output, data=None):
    data = evaluate() if data is None else data
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    metrics_text = (
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )
    output.write_text(metrics_text, encoding="utf-8", newline="\n")
    with output.with_name("comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        writer = csv.DictWriter(
            handle, fieldnames=CSV_FIELDS, lineterminator="\n"
        )
        writer.writeheader()
        for row in comparison_rows(data):
            writer.writerow(row)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    write(args.output)


if __name__ == "__main__":
    main()
