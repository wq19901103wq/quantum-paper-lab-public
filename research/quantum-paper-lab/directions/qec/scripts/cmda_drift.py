"""Fixed nominal MWPM baselines for the five drift conditions of CMDA Table 1.

This is a drift extension of the stationary MWPM baseline in
results/adaptive-rl-stationary-20261102.  It reuses the *same* d=3, three
rounds, p0=0.004 circuit and decodes every drifted block with a *fixed*
nominal PyMatching matcher (no adaptation, no training, no seed selection).

Five drift conditions are generated against the local circuit:
  gradual_moderate  all noise rates * 2^(0.6  * sin(2*pi*(b-20)/150))
  gradual_severe    all noise rates * 2^(1.5  * sin(2*pi*(b-20)/150))
  sudden_moderate   segmented random modes, measurement+reset x2.5, gates x1.75,
                    hot qubit pairs x5
  sudden_severe     same segmented sequence, x6 / x3.5 / x12
  heterogeneous     per-qubit lognormal OU (sigma=0.5, correlation 2000
                    windows), initial log-mean 0

Noise is held constant inside 100-window blocks and sampled at the block
start.  Warmup is 20 blocks (2000 windows) and is discarded; 300 scored
blocks (30000 windows) are kept per seed.  Paper values (verified on paper
pdf pages 91-92, CMDA section VIII Table 1) are compared to the local mean
with the criterion |local - paper| <= paper_half + local_half + 0.005.

Stim / NumPy / PyMatching are imported lazily so the schedule generation,
circuit scaling, statistics and output writing are testable with only the
standard library.  This script only writes the requested metrics.json and
the comparison.csv beside it; it never commits, and paper_reproduced stays
false because the author circuit and CMDA training are not available.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CIRCUIT = ROOT / "results" / "adaptive-rl-stationary-20261102" / "circuit.stim"

WINDOWS_PER_BLOCK = 100
DEFAULT_WARMUP_BLOCKS = 20   # 2000 windows, discarded
DEFAULT_SCORED_BLOCKS = 300  # 30000 windows, scored
NOMINAL_P = 0.004
MAX_PROB = 0.5

# t(0.975, df=9); matches the stationary baseline and cmda_faults.py.
T97_DF9 = 2.2621571628540993
CRITERION_BUFFER_PP = 0.005
MASK64 = (1 << 64) - 1

PAPER = {
    "gradual_moderate": {"mean_percent": 1.31, "halfwidth_percent": 0.03,
                         "amplitude": 0.6},
    "gradual_severe": {"mean_percent": 2.37, "halfwidth_percent": 0.05,
                       "amplitude": 1.5},
    "sudden_moderate": {"mean_percent": 1.83, "halfwidth_percent": 0.09,
                        "meas_mult": 2.5, "gate_mult": 1.75, "hot_mult": 5.0},
    "sudden_severe": {"mean_percent": 3.44, "halfwidth_percent": 0.29,
                      "meas_mult": 6.0, "gate_mult": 3.5, "hot_mult": 12.0},
    "heterogeneous": {"mean_percent": 1.13, "halfwidth_percent": 0.09,
                      "sigma": 0.5, "corr_windows": 2000.0},
}
SUDDEN_CONDITIONS = ("sudden_moderate", "sudden_severe")
GRADUAL_CONDITIONS = ("gradual_moderate", "gradual_severe")
ALL_CONDITIONS = tuple(PAPER)

_GATE_RE = re.compile(r"^(DEPOLARIZE1|DEPOLARIZE2|X_ERROR)\(\s*([^)]+)\)\s+([0-9][0-9 ]*)\s*$")
_H_RE = re.compile(r"^H\s+([0-9][0-9 ]*)\s*$")
_TARGET_RE = re.compile(r"^(R|MR|M|H|CX|DEPOLARIZE1|DEPOLARIZE2|X_ERROR)\b(.*)$")


# ---------------------------------------------------------------------------
# Deterministic random streams (standard library only)
# ---------------------------------------------------------------------------

def drift_rng(seed: int, salt: int) -> random.Random:
    """Deterministic per-(seed, salt) stream, stable across Python versions."""
    return random.Random(seed * 1_000_003 + salt)


def splitmix64(x: int) -> int:
    """splitmix64 finalizer (bijective on 64-bit inputs)."""
    x = (x + 0x9E3779B97F4A7C15) & MASK64
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & MASK64
    return (x ^ (x >> 31)) & MASK64


def block_seed(run_seed: int, block_index: int) -> int:
    """Per-block detector-sampler seed derived from the run seed."""
    if run_seed < 0 or not (0 <= block_index < (1 << 32)):
        raise ValueError("run_seed and block_index out of supported range")
    return splitmix64(run_seed * (1 << 32) + block_index)


# ---------------------------------------------------------------------------
# Gradual drift
# ---------------------------------------------------------------------------

def gradual_period_blocks(scored_blocks: int) -> float:
    """Two full sine periods across the scored block window."""
    return scored_blocks / 2.0


def gradual_phase(block: int, warmup_blocks: int, period_blocks: float) -> float:
    """Phase sampled at the block start, zero on the first scored block."""
    return 2.0 * math.pi * (block - warmup_blocks) / period_blocks


def gradual_multiplier(block: int, amplitude: float,
                       warmup_blocks: int = DEFAULT_WARMUP_BLOCKS,
                       scored_blocks: int = DEFAULT_SCORED_BLOCKS) -> float:
    """Rate multiplier 2^(A sin(2*pi*(b-20)/150)) for one block."""
    if scored_blocks <= 0:
        raise ValueError("scored_blocks must be positive")
    return 2.0 ** (amplitude * math.sin(
        gradual_phase(block, warmup_blocks, gradual_period_blocks(scored_blocks))))


# ---------------------------------------------------------------------------
# Sudden segmented drift
# ---------------------------------------------------------------------------

def physical_qubits(text: str) -> tuple:
    """Sorted physical qubit ids referenced by the circuit instructions."""
    found = set()
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        m = _TARGET_RE.match(line)
        if m is not None:
            for tok in m.group(2).split():
                if tok.isdigit():
                    found.add(int(tok))
    return tuple(sorted(found))


def build_sudden_schedule(seed: int, total_blocks: int, qubits,
                          warmup_blocks: int = DEFAULT_WARMUP_BLOCKS,
                          rng_salt: int = 1):
    """Segment schedule: list of (mode, hot_qubits) per block.

    mode 0 = nominal, 1 = measurement+reset, 2 = gates, 3 = hot-zone pair.
    Warmup stays nominal; every segment length is uniform in [20, 40] blocks
    and switches to one of the other three modes with equal probability.
    Hot-zone segments draw two distinct physical qubits.  Moderate and severe
    share the exact same stream for the same seed.
    """
    rng = drift_rng(seed, rng_salt)
    out = [(0, ())] * warmup_blocks
    block = warmup_blocks
    prev = 0
    while block < total_blocks:
        length = rng.randint(20, 40)
        mode = rng.choice([m for m in (0, 1, 2, 3) if m != prev])
        hot = tuple(sorted(rng.sample(tuple(qubits), 2))) if mode == 3 else ()
        take = min(length, total_blocks - block)
        out.extend([(mode, hot)] * take)
        block += take
        prev = mode
    return out


def sudden_segments(schedule):
    """Condense a per-block schedule to segments (start, end, mode, hot)."""
    segs = []
    for i, entry in enumerate(schedule):
        if segs and segs[-1][2] == entry[0] and segs[-1][3] == entry[1]:
            segs[-1] = (segs[-1][0], i + 1, entry[0], entry[1])
        else:
            segs.append((i, i + 1, entry[0], entry[1]))
    return segs


# ---------------------------------------------------------------------------
# Heterogeneous lognormal OU drift
# ---------------------------------------------------------------------------

def ou_lag1_phi(corr_windows: float,
                windows_per_block: int = WINDOWS_PER_BLOCK) -> float:
    """AR(1) coefficient at block resolution for a correlation time."""
    if corr_windows <= 0:
        raise ValueError("corr_windows must be positive")
    return math.exp(-windows_per_block / corr_windows)


def build_hetero_schedule(seed: int, total_blocks: int, qubits,
                          sigma: float = 0.5, corr_windows: float = 2000.0,
                          rng_salt: int = 2):
    """Per-block per-qubit multipliers exp(X_q(b)) for a lognormal OU.

    X follows a stationary AR(1) in block steps with X_0 ~ N(0, sigma^2)
    (OU stationary, initial log-mean 0) and lag-1 autocorrelation
    exp(-100/2000).  Each physical qubit has an independent stream.
    """
    phi = ou_lag1_phi(corr_windows)
    rng = drift_rng(seed, rng_salt)
    qs = tuple(sorted(qubits))
    x = {q: rng.gauss(0.0, sigma) for q in qs}
    sched = []
    step = math.sqrt(max(0.0, 1.0 - phi * phi)) * sigma
    for _ in range(total_blocks):
        sched.append(tuple((q, math.exp(x[q])) for q in qs))
        for q in qs:
            x[q] = phi * x[q] + step * rng.gauss(0.0, 1.0)
    return sched


# ---------------------------------------------------------------------------
# Circuit scaling (keeps the multiply-by-1 case byte-identical)
# ---------------------------------------------------------------------------

def fmt_prob(p: float) -> str:
    return repr(p)


def nominal_modifier(gate, targets, after_h):
    return None


def gradual_modifier(mult: float):
    def modifier(gate, targets, after_h):
        return mult
    return modifier


def measurement_reset_modifier(mult: float):
    def modifier(gate, targets, after_h):
        return mult if gate == "X_ERROR" else None
    return modifier


def gate_modifier(mult: float):
    def modifier(gate, targets, after_h):
        if gate == "DEPOLARIZE2":
            return mult
        if gate == "DEPOLARIZE1" and after_h:
            return mult
        return None
    return modifier


def per_qubit_modifier(multmap):
    def modifier(gate, targets, after_h):
        if gate == "DEPOLARIZE2":
            pairs = tuple((targets[i], targets[i + 1])
                          for i in range(0, len(targets), 2))
            return [(multmap[a] + multmap[b]) / 2.0 for a, b in pairs]
        return [multmap[q] for q in targets]
    return modifier


def _rewrite_line(gate, p0, targets, targets_str, mults):
    """Return rewritten line(s), or None when the original line is kept."""
    if all(abs(m - 1.0) < 1e-12 for m in mults):
        return None
    if len(set(mults)) == 1:
        p = p0 * mults[0]
        if p >= MAX_PROB or p < 0.0:
            raise ValueError("scaled probability out of range: %r" % p)
        return "%s(%s) %s" % (gate, fmt_prob(p), targets_str)
    if gate == "DEPOLARIZE2":
        pairs = tuple((targets[i], targets[i + 1])
                      for i in range(0, len(targets), 2))
        if len(pairs) != len(mults):
            raise ValueError("DEPOLARIZE2 pair/multiplier mismatch")
        rows = []
        for (a, b), mm in zip(pairs, mults):
            p = p0 * mm
            if p >= MAX_PROB or p < 0.0:
                raise ValueError("scaled probability out of range: %r" % p)
            rows.append("%s(%s) %d %d" % (gate, fmt_prob(p), a, b))
        return "\n".join(rows)
    rows = []
    for q, mm in zip(targets, mults):
        p = p0 * mm
        if p >= MAX_PROB or p < 0.0:
            raise ValueError("scaled probability out of range: %r" % p)
        rows.append("%s(%s) %d" % (gate, fmt_prob(p), q))
    return "\n".join(rows)


def scale_circuit(text: str, modifier):
    """Return circuit text with noise probabilities scaled per modifier.

    modifier(gate, targets, after_h) -> None (leave the line alone), a float
    (same multiplier for every target / pair) or a per-target(-pair) list of
    floats.  A line whose multipliers are all 1.0 is emitted byte-identical,
    so the nominal case reproduces the archived circuit exactly.
    """
    out = []
    pending_h = None
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip() if "#" in raw else raw
        stripped = line.strip()
        if not stripped:
            out.append(raw)
            pending_h = None
            continue
        m = _GATE_RE.match(stripped)
        if m is None:
            out.append(raw)
            hm = _H_RE.match(stripped)
            pending_h = (tuple(int(t) for t in hm.group(1).split())
                         if hm is not None else None)
            continue
        gate, pstr, targets_str = m.group(1), m.group(2), m.group(3)
        p0 = float(pstr)
        targets = tuple(int(t) for t in targets_str.split())
        after_h = (gate == "DEPOLARIZE1" and pending_h == targets)
        if gate == "DEPOLARIZE2":
            pairs = tuple((targets[i], targets[i + 1])
                          for i in range(0, len(targets), 2))
            per = modifier(gate, targets, after_h)
            if per is None:
                out.append(raw)
            else:
                mults = (list(per) if not isinstance(per, (int, float))
                         else [float(per)] * len(pairs))
                if len(mults) != len(pairs):
                    raise ValueError("modifier count mismatch on DEPOLARIZE2")
                row = _rewrite_line(gate, p0, targets, targets_str, mults)
                out.append(row if row is not None else raw)
        else:
            per = modifier(gate, targets, after_h)
            if per is None:
                out.append(raw)
            else:
                mults = (list(per) if not isinstance(per, (int, float))
                         else [float(per)] * len(targets))
                if len(mults) != len(targets):
                    raise ValueError("modifier count mismatch on %s" % gate)
                row = _rewrite_line(gate, p0, targets, targets_str, mults)
                out.append(row if row is not None else raw)
        pending_h = None
    return "\n".join(out) + ("\n" if text.endswith("\n") else "")


def build_block_scalers(condition, seed, warmup_blocks, scored_blocks, qubits,
                        sudden_schedule=None):
    """List of modifier functions, one per block (warmup + scored)."""
    total = warmup_blocks + scored_blocks
    if condition in GRADUAL_CONDITIONS:
        amplitude = PAPER[condition]["amplitude"]
        return [gradual_modifier(gradual_multiplier(
            b, amplitude, warmup_blocks, scored_blocks)) for b in range(total)]
    if condition in SUDDEN_CONDITIONS:
        sched = sudden_schedule
        if sched is None or len(sched) != total:
            raise ValueError("sudden schedule missing or mis-sized")
        m1 = PAPER[condition]["meas_mult"]
        m2 = PAPER[condition]["gate_mult"]
        m3 = PAPER[condition]["hot_mult"]
        mods = []
        for mode, hot in sched:
            if mode == 0:
                mods.append(nominal_modifier)
            elif mode == 1:
                mods.append(measurement_reset_modifier(m1))
            elif mode == 2:
                mods.append(gate_modifier(m2))
            elif mode == 3:
                mods.append(per_qubit_modifier(
                    {q: (m3 if q in hot else 1.0) for q in qubits}))
            else:
                raise ValueError("unknown sudden mode: %r" % mode)
        return mods
    if condition == "heterogeneous":
        sigma = PAPER[condition]["sigma"]
        corr = PAPER[condition]["corr_windows"]
        sched = build_hetero_schedule(seed, total, qubits, sigma=sigma,
                                      corr_windows=corr)
        return [per_qubit_modifier(dict(block)) for block in sched]
    raise ValueError("unknown condition: %r" % condition)


# ---------------------------------------------------------------------------
# Statistics (standard library only)
# ---------------------------------------------------------------------------

def summarize_rates(rates_per_seed, paper_mean_percent, paper_half_percent,
                    scored_windows_per_seed=30000, errors_per_seed=None):
    """Per-condition summary over the seeds with a df=9 t interval."""
    n = len(rates_per_seed)
    if n == 0:
        raise ValueError("no seeds provided")
    mean = sum(rates_per_seed) / n
    sd = statistics.stdev(rates_per_seed) if n > 1 else 0.0
    half = T97_DF9 * sd / math.sqrt(n)
    diff = mean - paper_mean_percent
    threshold = paper_half_percent + half + CRITERION_BUFFER_PP
    if errors_per_seed is None:
        errors_per_seed = [int(round(r * scored_windows_per_seed / 100.0))
                           for r in rates_per_seed]
    return {
        "n_seeds": n,
        "total_errors": int(sum(errors_per_seed)),
        "scored_windows": n * scored_windows_per_seed,
        "mean_percent": mean,
        "sample_sd_percent": sd,
        "t95_halfwidth_percent": half,
        "t95_interval_percent": [mean - half, mean + half],
        "difference_pp": diff,
        "criterion_pp": threshold,
        "criterion_met": bool(abs(diff) <= threshold),
    }


def parse_seeds(spec: str):
    """Parse '0-9' or '0,1,2,4-7' style seed selections."""
    out = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    if not out:
        raise ValueError("no seeds parsed from %r" % spec)
    return sorted(set(out))


# ---------------------------------------------------------------------------
# Heavy path (Stim / NumPy / PyMatching imported lazily)
# ---------------------------------------------------------------------------

def _build_matcher(circuit_text):
    import stim
    import pymatching
    circuit = stim.Circuit(circuit_text)
    dem = circuit.detector_error_model(decompose_errors=True)
    matcher = pymatching.Matching.from_detector_error_model(dem)
    sampler = circuit.compile_detector_sampler(seed=0)
    det = sampler.sample(1, separate_observables=False)
    return matcher, det.shape[1]


def _sample_block(circuit_text, seed, windows):
    import stim
    circuit = stim.Circuit(circuit_text)
    sampler = circuit.compile_detector_sampler(seed=seed)
    det, obs = sampler.sample(windows, separate_observables=True)
    return det, obs


def _decode_block(matcher, det, obs):
    import numpy as np
    pred = matcher.decode_batch(det)[:, 0]
    return int(np.count_nonzero(pred != obs[:, 0]))


def _versions():
    import platform
    v = {"python": platform.python_version()}
    for name in ("stim", "pymatching", "numpy"):
        try:
            mod = __import__(name)
            v[name] = getattr(mod, "__version__", "unknown")
        except Exception:
            v[name] = "not installed"
    return v


def run_seed_condition(condition, seed, circuit_text, matcher, qubits,
                       expected_detectors, warmup_blocks, scored_blocks,
                       sudden_schedule=None):
    """Run one (condition, seed): sample 100-window blocks, decode fixed MWPM."""
    total = warmup_blocks + scored_blocks
    mods = build_block_scalers(condition, seed, warmup_blocks, scored_blocks,
                               qubits, sudden_schedule=sudden_schedule)
    scored_errors = []
    warm_errors = 0
    for b in range(total):
        scaled = scale_circuit(circuit_text, mods[b])
        det, obs = _sample_block(scaled, block_seed(seed, b),
                                 WINDOWS_PER_BLOCK)
        if det.shape[1] != expected_detectors:
            raise ValueError("detector count changed in block %d: %d != %d"
                             % (b, det.shape[1], expected_detectors))
        errs = _decode_block(matcher, det, obs)
        if b < warmup_blocks:
            warm_errors += errs
        else:
            scored_errors.append(errs)
    if len(scored_errors) != scored_blocks:
        raise ArithmeticError("scored block count mismatch")
    return scored_errors, warm_errors


def _sudden_schedule_record(sched):
    """Compact schedule audit: one segment entry per drawn run."""
    return [{"start": start, "end": end, "mode": mode, "hot": list(hot)}
            for start, end, mode, hot in sudden_segments(sched)]


def run_experiment(circuit_text, seeds, conditions, warmup_blocks,
                   scored_blocks, circuit_path=None):
    """Run all requested conditions and return the metrics document."""
    for cond in conditions:
        if cond not in PAPER:
            raise ValueError("unknown condition: %r" % cond)
    if not circuit_text.endswith("\n"):
        circuit_text += "\n"
    if scale_circuit(circuit_text, nominal_modifier) != circuit_text:
        raise AssertionError("nominal scaling is not identity on the circuit")
    qubits = physical_qubits(circuit_text)
    if len(qubits) < 2:
        raise ValueError("could not find physical qubits in the circuit")
    matcher, expected_detectors = _build_matcher(circuit_text)
    total = warmup_blocks + scored_blocks
    sudden_schedules = {
        seed: build_sudden_schedule(seed, total, qubits, warmup_blocks)
        for seed in seeds
    }
    cond_docs = {}
    for cond in conditions:
        records = []
        for seed in seeds:
            sched = sudden_schedules[seed] if cond in SUDDEN_CONDITIONS else None
            scored_errors, warm_errors = run_seed_condition(
                cond, seed, circuit_text, matcher, qubits, expected_detectors,
                warmup_blocks, scored_blocks, sudden_schedule=sched)
            total_scored = scored_blocks * WINDOWS_PER_BLOCK
            records.append({
                "seed": seed,
                "warmup_windows": warmup_blocks * WINDOWS_PER_BLOCK,
                "scored_windows": total_scored,
                "logical_errors": sum(scored_errors),
                "rate_percent": 100.0 * sum(scored_errors) / total_scored,
                "warmup_errors": warm_errors,
                "block_errors": scored_errors,
            })
        rates = [r["rate_percent"] for r in records]
        errs = [r["logical_errors"] for r in records]
        summary = summarize_rates(
            rates, PAPER[cond]["mean_percent"],
            PAPER[cond]["halfwidth_percent"],
            scored_windows_per_seed=scored_blocks * WINDOWS_PER_BLOCK,
            errors_per_seed=errs)
        doc = {
            "paper": {
                "mean_percent": PAPER[cond]["mean_percent"],
                "t95_halfwidth_percent": PAPER[cond]["halfwidth_percent"],
            },
            "parameters": dict(PAPER[cond]),
            "records": records,
            "summary": summary,
        }
        if cond in GRADUAL_CONDITIONS:
            doc["parameters"]["period_blocks"] = gradual_period_blocks(
                scored_blocks)
            doc["parameters"]["full_periods_in_scored"] = 2.0
            doc["parameters"]["scaling"] = ("all rates * 2^(A sin(2*pi*(b-20)/"
                                            "period)), sampled at block start")
        if cond in SUDDEN_CONDITIONS:
            doc["parameters"]["segment_length_blocks"] = "uniform [20, 40]"
            doc["parameters"]["warmup_mode"] = "nominal"
            doc["parameters"]["first_scored_mode"] = "uniform over non-nominal"
            doc["parameters"]["mode_scope"] = {
                0: "nominal",
                1: "X_ERROR (measure and reset channels)",
                2: "DEPOLARIZE1 after H and all DEPOLARIZE2",
                3: "two random hot physical qubits, two-body mean",
            }
        if cond in SUDDEN_CONDITIONS:
            doc["schedule_per_seed"] = {
                str(seed): _sudden_schedule_record(sudden_schedules[seed])
                for seed in seeds
            }
        cond_docs[cond] = doc
    criteria = {c: bool(d["summary"]["criterion_met"]) for c, d in
                cond_docs.items()}
    metrics = {
        "paper": "doi:10.34218/ijcet_17_05_007",
        "paper_reproduced": False,
        "scope": ("Fixed nominal MWPM baselines for the five CMDA Section VIII "
                  "Table 1 drift conditions (gradual moderate/severe, sudden "
                  "moderate/severe, heterogeneous) on the local d=3, three-"
                  "round, p0=0.004 circuit; no CMDA, no adaptation, no "
                  "training, no seed selection."),
        "protocol": {
            "distance": 3,
            "rounds_per_window": 3,
            "p0": NOMINAL_P,
            "decoder": "fixed nominal PyMatching at p0 decoded on every block",
            "windows_per_block": WINDOWS_PER_BLOCK,
            "warmup_blocks": warmup_blocks,
            "scored_blocks": scored_blocks,
            "warmup_windows": warmup_blocks * WINDOWS_PER_BLOCK,
            "scored_windows_per_seed": scored_blocks * WINDOWS_PER_BLOCK,
            "seeds": list(seeds),
            "selection_rule": "report all predefined seeds; no fitting to paper",
            "training_budget": 0,
            "sampling": "per-block detector sampler seeded by splitmix64(run_seed, block_index)",
            "block_schedule": "noise sampled at the start of every 100-window block",
            "conditions": {c: dict(PAPER[c]) for c in conditions},
        },
        "metric_definitions": {
            "logical_error_rate": "per three-round window, not per round",
            "mean_percent": "mean of per-seed scored rates in percent",
            "t95_halfwidth_percent": "t(0.975,9) * sample_sd / sqrt(10)",
            "difference_pp": "local_mean_percent - paper_mean_percent",
            "criterion_pp": "paper_halfwidth + local_halfwidth + 0.005",
        },
        "versions": _versions(),
        "circuit": {
            "path": (circuit_path or DEFAULT_CIRCUIT).name,
            "sha256": hashlib.sha256(circuit_text.encode()).hexdigest(),
            "physical_qubits": list(qubits),
        },
        "stationary_reference": {
            "mean_percent": 1.16,
            "t95_interval_percent": [1.113271959858684, 1.206728040141315],
        },
        "conditions": cond_docs,
        "summary": {
            "conditions": list(conditions),
            "criteria_met": criteria,
            "all_criteria_met": all(criteria.values()),
        },
        "limitations": [
            "Author circuit, per-seed files and CMDA training are not available; "
            "local circuit is a declared reconstruction that must equal the "
            "stationary baseline when every multiplier is 1.",
            "Block sampling uses per-block splitmix64-derived sampler seeds "
            "rather than one continuous Stim stream per run.",
            "Unspecified rules (block-start sampling, segment lengths, OU "
            "parameters, hot-qubit sampling, gate-mode scope) are fixed as "
            "documented and are not tuned to match the paper.",
            "These are fixed-MWPM baselines only; they cannot reproduce CMDA's "
            "adapted-decoder results.",
        ],
    }
    metrics = _assert_finite(metrics)
    return metrics


def _assert_finite(obj):
    """Recursively reject non-finite floats so JSON never contains NaN."""
    if isinstance(obj, float):
        if not math.isfinite(obj):
            raise ValueError("non-finite float produced: %r" % obj)
    elif isinstance(obj, list):
        for v in obj:
            _assert_finite(v)
    elif isinstance(obj, tuple):
        for v in obj:
            _assert_finite(v)
    elif isinstance(obj, dict):
        for v in obj.values():
            _assert_finite(v)
    return obj


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------

def write_output(metrics, output: Path):
    output.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(metrics, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    output.write_text(text, encoding="utf-8", newline="\n")
    csv_path = output.with_name("comparison.csv")
    header = ["condition", "paper_mean_percent", "paper_halfwidth_percent",
              "local_mean_percent", "local_halfwidth_percent",
              "local_t95_low_percent", "local_t95_high_percent",
              "total_errors", "scored_windows", "difference_pp",
              "criterion_pp", "criterion_met"]
    rows = []
    for cond, doc in metrics["conditions"].items():
        s = doc["summary"]
        rows.append([
            cond, doc["paper"]["mean_percent"],
            doc["paper"]["t95_halfwidth_percent"],
            s["mean_percent"], s["t95_halfwidth_percent"],
            s["t95_interval_percent"][0], s["t95_interval_percent"][1],
            s["total_errors"], s["scored_windows"], s["difference_pp"],
            s["criterion_pp"], s["criterion_met"],
        ])
    with open(csv_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True,
                        help="where to write metrics.json; comparison.csv is "
                             "written beside it")
    parser.add_argument("--circuit", type=Path, default=DEFAULT_CIRCUIT,
                        help="circuit.stim (default: archived stationary circuit)")
    parser.add_argument("--seeds", default="0-9",
                        help="seed list/range, e.g. 0-9 or 0,1,4-7")
    parser.add_argument("--conditions", default=None,
                        help="comma list or 'all' (default: all five drift "
                             "conditions)")
    parser.add_argument("--warmup-blocks", type=int,
                        default=DEFAULT_WARMUP_BLOCKS)
    parser.add_argument("--scored-blocks", type=int,
                        default=DEFAULT_SCORED_BLOCKS)
    args = parser.parse_args(argv)
    seeds = parse_seeds(args.seeds)
    if seeds != list(range(10)):
        parser.error("The reported t interval requires seeds 0-9")
    if args.conditions in (None, "", "all"):
        conditions = list(ALL_CONDITIONS)
    else:
        conditions = [c.strip() for c in args.conditions.split(",")]
    for cond in conditions:
        if cond not in PAPER:
            parser.error("unknown condition: %r" % cond)
    if args.warmup_blocks <= 0 or args.scored_blocks <= 0:
        parser.error("block counts must be positive")
    circuit = args.circuit
    if not circuit.is_absolute():
        circuit = ROOT / circuit
    if not circuit.exists():
        raise SystemExit("circuit input not found: %s" % circuit)
    circuit_text = circuit.read_text()
    metrics = run_experiment(circuit_text, seeds, conditions,
                             args.warmup_blocks, args.scored_blocks,
                             circuit_path=circuit)
    write_output(metrics, args.output)
    for cond in conditions:
        s = metrics["conditions"][cond]["summary"]
        print("%-20s mean=%7.4f%% half=%6.4f diff=%+.4f criterion_met=%s"
              % (cond, s["mean_percent"], s["t95_halfwidth_percent"],
                 s["difference_pp"], s["criterion_met"]), flush=True)


if __name__ == "__main__":
    main()
