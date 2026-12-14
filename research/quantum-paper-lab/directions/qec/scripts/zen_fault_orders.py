"""Fault-order decomposition of the Zen et al. Fig. 9b Surface-17 comparison.

Independent pure-Python 3.9 replay of scripts/zen_surface17.py (no Stim, no
NumPy).  For each of the two published circuits (Fig. 8e flag-assisted and
Fig. 9a stabilizer-measurement) it propagates every gate-fault Pauli through
the remaining gates and decomposes, by the total number of faulty gates k,
the acceptance mass and the accepted-and-logically-failed mass:

    Q(p) = sum_k p^k (1-p)^(N-k) * Fail_k / sum_k p^k (1-p)^(N-k) * Acc_k

where Acc_k counts accepted events with exactly k faulty gates and Fail_k the
accepted ones that also flip the logical value under the minimum-weight Z
recovery.  The scaled integer counters follow scripts/zen_steane_ordering.py;
the model (gate order, per-gate depolarization, four-all-zero flag
acceptance, minimum-weight recovery) reproduces scripts/zen_surface17.py.

Output: the directory of --output receives metrics.json and comparison.csv.
The old exact solution (results/zen-surface17-20261211/metrics.json) is
checked point by point.  For the seven flag points that miss the figure
tolerance the script reports how much single-, double- and higher-order
(k>=3) failures contribute, and whether removing *all* third-order-and-above
failures while keeping every originally accepted event would bring the paper
reading back inside the original tolerance band.
"""
import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "references" / "zen-fig9.json"
TABLE = ROOT / "references" / "zen-table1.json"
SAVED = ROOT / "results" / "zen-surface17-20261211" / "metrics.json"
SHOTS = 10_000_000
AUX = (9, 10, 11, 12)
LOGICAL = 16  # syndrome (0..15) followed by the logical-Z bit.


def popcount(x):
    """Python 3.9 compatible bit count (int.bit_count needs 3.10+)."""
    return bin(x).count("1")


def gate_faults(kind, sites):
    """Equiprobable non-trivial Pauli labels on a gate: (xbits, zbits)."""
    if kind == "H":
        b = 1 << sites[0]
        return ((b, 0), (b, b), (0, b))  # X, Y, Z
    c, t = sites
    bc, bt = 1 << c, 1 << t
    faults = []
    for a in range(4):  # 0=I 1=X 2=Z 3=Y on the control
        xc = bc if a in (1, 3) else 0
        zc = bc if a in (2, 3) else 0
        for d in range(4):  # on the target
            if a == 0 and d == 0:
                continue
            xt = bt if d in (1, 3) else 0
            zt = bt if d in (2, 3) else 0
            faults.append((xc | xt, zc | zt))
    return faults


def hadamard(x, z, q):
    b = 1 << q
    xb, zb = x & b, z & b
    return x ^ xb ^ zb, z ^ xb ^ zb  # swap the X and Z components


def cnot(x, z, c, t):
    bc, bt = 1 << c, 1 << t
    if x & bc:
        x ^= bt  # X on the control acquires X on the target
    if z & bt:
        z ^= bc  # Z on the target acquires Z on the control
    return x, z


def propagate(x, z, gates):
    for kind, sites in gates:
        if kind == "H":
            x, z = hadamard(x, z, sites[0])
        else:
            x, z = cnot(x, z, sites[0], sites[1])
    return x, z


def anticommutes(x, z, cx, cz):
    return (popcount(x & cz) ^ popcount(z & cx)) & 1


def build_checks(mode, zs):
    checks = []
    for w in zs:
        cz = 0
        for q, c in enumerate(w):
            if c == "Z":
                cz |= 1 << q
        checks.append((0, cz))
    checks.append((0, (1 << 9) - 1))  # logical Z on all nine data qubits
    if mode == "flag":
        for q in AUX:  # one flag bit per ancilla
            checks.append((0, 1 << q))
    return checks


def decoder_lut(zs):
    """Minimum-weight X recovery on the published Z checks (reproduces the
    decision table used by scripts/zen_surface17.py for both circuits)."""
    masks = [sum(1 << q for q, c in enumerate(w) if c == "Z") for w in zs]
    syndrome = [
        sum(((popcount(b & masks[j]) & 1) << j) for j in range(len(masks)))
        for b in range(512)
    ]
    logical = [popcount(b) & 1 for b in range(512)]
    recovery = {}
    for b in sorted(range(512), key=popcount):
        recovery.setdefault(syndrome[b], logical[b])
    return [recovery[s] for s in range(1 << len(masks))]


def build_circuit(row):
    gates = [("H", (q,)) for q in row["h_start"]]
    gates += [("CX", (c, t)) for c, t in row["cx"]]
    gates += [("H", (q,)) for q in row["h_end"]]
    return gates


def fault_offsets(gates, checks):
    """For each gate, Counter of signature offsets produced by its labels."""
    counts_per_gate = []
    suffix = []
    for kind, sites in reversed(gates):
        counts = Counter()
        for x, z in gate_faults(kind, sites):
            px, pz = propagate(x, z, suffix)
            off = 0
            for i, (cx, cz) in enumerate(checks):
                if anticommutes(px, pz, cx, cz):
                    off |= 1 << i
            counts[off] += 1
        counts_per_gate.append(counts)
        suffix.insert(0, (kind, sites))
    counts_per_gate.reverse()
    return counts_per_gate


def decompose(gates, mode, zs):
    """Integer path counts split by faulty-gate order k and final signature."""
    n_bits = 9 if mode == "flag" else 5
    n_states = 1 << n_bits
    N = len(gates)
    checks = build_checks(mode, zs)
    offs = fault_offsets(gates, checks)
    m_list = [3 if kind == "H" else 15 for kind, _ in gates]
    total_labels = 1
    for m in m_list:
        total_labels *= m
    lut = decoder_lut(zs)

    mass = [[0] * n_states for _ in range(N + 1)]
    mass[0][0] = 1
    for j, counts in enumerate(offs):
        m = m_list[j]
        updated = [[0] * n_states for _ in range(N + 1)]
        for k in range(j + 1):
            row = mass[k]
            for sig, v in enumerate(row):
                if not v:
                    continue
                updated[k][sig] += v * m  # no fault at gate j
                nxt = updated[k + 1]
                for off, cnt in counts.items():
                    nxt[sig ^ off] += v * cnt
        mass = updated

    total = [sum(row) for row in mass]
    acc = [0] * (N + 1)
    fail = [0] * (N + 1)
    for k in range(N + 1):
        for sig, v in enumerate(mass[k]):
            if not v:
                continue
            if mode == "flag" and ((sig >> 5) & 15):  # a flag ancilla fired
                continue
            syndrome = sig & 15
            logical = (sig >> 4) & 1
            acc[k] += v
            if logical != lut[syndrome]:
                fail[k] += v

    assert all(t == total_labels * math.comb(N, k) and 0 <= fail[k] <= acc[k] <= t
               for k, t in enumerate(total))
    return dict(
        labels_per_gate=m_list,
        total_labels=total_labels,
        total_k=total,
        accepted_k=acc,
        accepted_failed_k=fail,
    )


def weights(p, N):
    return [p ** k * (1 - p) ** (N - k) for k in range(N + 1)]


def normalised(decomp):
    N = len(decomp["accepted_k"]) - 1
    total = decomp["total_k"]
    acc = decomp["accepted_k"]
    fail = decomp["accepted_failed_k"]
    out = {"positive_failure_orders": [k for k in range(N + 1) if fail[k] > 0]}
    out["accept_given_k"] = [_div(acc[k], total[k]) for k in range(N + 1)]
    out["fail_given_accepted_k"] = [_div(fail[k], acc[k]) for k in range(N + 1)]
    out["joint_accept_fail_given_k"] = [_div(fail[k], total[k]) for k in range(N + 1)]
    return out


def _div(num, den):
    return None if not den else num / den


def tolerance_band(q, acceptance):
    """Same 10^0.06 reading band and 4 sigma sampling tolerance as the run."""
    se = (q * (1 - q) / (SHOTS * acceptance)) ** 0.5
    return q / 10 ** 0.06 - 4 * se, q * 10 ** 0.06 + 4 * se, se


def point_analysis(p, N, decomp):
    G = decomp["total_labels"]
    acc = decomp["accepted_k"]
    fail = decomp["accepted_failed_k"]
    w = weights(p, N)
    A = sum(w[k] * acc[k] / G for k in range(N + 1))
    F = sum(w[k] * fail[k] / G for k in range(N + 1))
    q = F / A
    accepted_shares = [w[k] * acc[k] / G / A for k in range(N + 1)]
    failed_shares = [w[k] * fail[k] / G / F for k in range(N + 1)]
    no_high_fail = sum(w[k] * fail[k] / G for k in (0, 1, 2))
    q_no_high = no_high_fail / A  # keep every accepted event, drop k>=3 failures

    def buckets(shares):
        s1 = shares[1] if len(shares) > 1 else 0.0
        s2 = shares[2] if len(shares) > 2 else 0.0
        return dict(single=float(s1), double=float(s2),
                    higher=float(sum(shares[3:])))

    return dict(
        acceptance=float(A),
        exact=float(q),
        accept_shares_by_order=accepted_shares,
        fail_shares_by_order=failed_shares,
        accept_buckets=buckets(accepted_shares),
        fail_buckets=buckets(failed_shares),
        q_no_high=float(q_no_high),
    )


def retained_interval(q_min, q_max, acceptance, target):
    """Allowed fraction of high-order failures retained, with acceptance fixed."""
    if not (0 < target < 10**(-.06) and 0 <= q_min <= q_max <= 1):
        raise ValueError("outside the Figure 9b domain")
    if q_min == q_max:
        lo, hi, _ = tolerance_band(q_min, acceptance)
        return [0., 1.] if lo <= target <= hi else []
    h = 16 / (SHOTS * acceptance)

    def roots(a):
        # (a*q-target)^2 = h*q*(1-q). The sign before squaring selects the root.
        b = 2*a*target + h
        r = b + math.sqrt(h*(4*target*(a-target)+h))
        return 2*target**2/r, r/(2*(a*a+h))

    lower = roots(10**.06)[0]     # upper band crosses target
    upper = roots(10**(-.06))[1]  # lower band crosses target
    lo = max(0., (lower-q_min)/(q_max-q_min))
    hi = min(1., (upper-q_min)/(q_max-q_min))
    return [lo, hi] if lo <= hi else []


def shared_interval(points, indices):
    if any(not points[i]["retained_interval"] for i in indices):
        return []
    low = max(points[i]["retained_interval"][0] for i in indices)
    high = min(points[i]["retained_interval"][1] for i in indices)
    return [low, high] if low <= high else []


def run():
    fig = json.loads(FIG.read_text())
    words = json.loads(TABLE.read_text())["code_generators"]["Surface-17"]
    zs = [w for w in words if "Z" in w]
    saved = json.loads(SAVED.read_text())
    probes = [1e-6, 1e-5]
    details = {}
    summary = {}
    for mode in ("flag", "msmt"):
        gates = build_circuit(fig[mode])
        decomp = decompose(gates, mode, zs)
        N = len(gates)
        orders = normalised(decomp)
        points = []
        for row in saved[mode]["points"]:
            p, paper = row["p"], row["paper"]
            pa = point_analysis(p, N, decomp)
            saved_q, saved_a = row["exact"], row["acceptance"]
            lo, hi, se = tolerance_band(pa["exact"], pa["acceptance"])
            saved_lo, saved_hi, _ = tolerance_band(saved_q, saved_a)
            rel = max(abs(pa["exact"] - saved_q) / saved_q,
                      abs(pa["acceptance"] - saved_a) / saved_a)
            no_lo, no_hi, _ = tolerance_band(pa["q_no_high"], pa["acceptance"])
            points.append(dict(
                p=p, paper=paper, saved_exact=saved_q, saved_acceptance=saved_a,
                exact=pa["exact"], acceptance=pa["acceptance"],
                delta=pa["exact"] - paper,
                max_relative_difference_to_saved=float(rel),
                within_tolerance=bool(lo <= paper <= hi),
                saved_within_tolerance=bool(saved_lo <= paper <= saved_hi),
                bounds=[lo, hi], se=se,
                single_fail_share=pa["fail_buckets"]["single"],
                double_fail_share=pa["fail_buckets"]["double"],
                higher_fail_share=pa["fail_buckets"]["higher"],
                single_accept_share=pa["accept_buckets"]["single"],
                double_accept_share=pa["accept_buckets"]["double"],
                higher_accept_share=pa["accept_buckets"]["higher"],
                fail_shares_by_order=pa["fail_shares_by_order"],
                accept_shares_by_order=pa["accept_shares_by_order"],
                retained_interval=retained_interval(pa["q_no_high"], pa["exact"],
                                                    pa["acceptance"], paper),
                q_no_high=pa["q_no_high"],
                no_high_bounds=[no_lo, no_hi],
                no_high_within_tolerance=bool(no_lo <= paper <= no_hi),
            ))
        probe_q = {}
        for p in probes:
            pa = point_analysis(p, N, decomp)
            probe_q[p] = pa["exact"]
        order = float(math.log10(probe_q[probes[1]] / probe_q[probes[0]]))
        details[mode] = dict(
            cx=len(fig[mode]["cx"]), gates=N,
            labels_per_gate=decomp["labels_per_gate"],
            total_labels=decomp["total_labels"],
            total_k=decomp["total_k"], accepted_k=decomp["accepted_k"],
            accepted_failed_k=decomp["accepted_failed_k"], orders=orders,
            probes=dict((str(p), {"exact": probe_q[p],
                                  "saved_exact": row["exact"]})
                        for p, row in zip(probes, saved[mode]["low_p"])),
            low_p=[{"p": p, "exact": probe_q[p]} for p in probes],
            order=float(order),
            delta_order=float(order - 2),
            coefficient_at_1e_minus_6=probe_q[1e-6] / 1e-12,
            points=points,
        )
    ratio = details["msmt"]["low_p"][0]["exact"] / details["flag"]["low_p"][0]["exact"]
    flag_bad = [i for i, pt in enumerate(details["flag"]["points"])
                if not pt["within_tolerance"]]
    summary = dict(
        flag_common_retained_bad=shared_interval(details["flag"]["points"], flag_bad),
        flag_common_retained_all=shared_interval(details["flag"]["points"], range(20)),
        stabilizer_to_flag_ratio=float(ratio),
        delta_from_approx_five=float(ratio - 5),
        flag_out_of_tolerance_indices=flag_bad,
        flag_out_of_tolerance_p=[details["flag"]["points"][i]["p"] for i in flag_bad],
        no_high_enters_tolerance=[
            i for i in flag_bad if details["flag"]["points"][i]["no_high_within_tolerance"]
        ],
    )
    return dict(
        model=dict(
            physical="Uniform non-trivial Pauli after every H/CX gate; "
                     "measurement and last syndrome extraction ideal",
            acceptance=("flag: all four ancilla readouts zero; "
                        "stabilizer-measurement: all shots"),
            decoder="Minimum-weight X recovery on the published Z checks "
                    "(same table as scripts/zen_surface17.py)",
            independent="Pure Python 3.9 standard library replay; no Stim/NumPy",
            reused=("Gate order, checks, acceptance rule and recovery from "
                    "scripts/zen_surface17.py; order-counting pattern from "
                    "scripts/zen_steane_ordering.py"),
            sources=[str(p.relative_to(ROOT)) for p in (FIG, TABLE, SAVED)],
        ),
        circuits={mode: {"gates": details[mode]["gates"], "cx": details[mode]["cx"]}
                  for mode in details},
        orders={mode: {"total_k": details[mode]["total_k"],
                       "accepted_k": details[mode]["accepted_k"],
                       "accepted_failed_k": details[mode]["accepted_failed_k"],
                       "accept_given_k": details[mode]["orders"]["accept_given_k"],
                       "fail_given_accepted_k": details[mode]["orders"]["fail_given_accepted_k"],
                       "joint_accept_fail_given_k": details[mode]["orders"]["joint_accept_fail_given_k"],
                       "leading_coefficient": details[mode]["accepted_failed_k"][2] / details[mode]["total_labels"],
                       "positive_failure_orders": details[mode]["orders"]["positive_failure_orders"]}
                for mode in details},
        points={mode: details[mode]["points"] for mode in details},
        low_p={mode: details[mode]["low_p"] for mode in details},
        summary=summary,
    )


def write_output(result, output):
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    csv_path = output.with_name("comparison.csv")
    header = ["mode", "p", "paper", "saved_exact", "saved_acceptance", "exact",
              "acceptance", "delta_paper", "rel_to_saved", "within_tolerance",
              "saved_within_tolerance", "single_fail_share", "double_fail_share",
              "higher_fail_share", "single_accept_share", "double_accept_share",
              "higher_accept_share", "q_no_high", "no_high_within_tolerance", "retained_interval"]
    with open(csv_path, "w", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(header)
        for mode in ("flag", "msmt"):
            for pt in result["points"][mode]:
                writer.writerow([
                    mode, pt["p"], pt["paper"], pt["saved_exact"],
                    pt["saved_acceptance"], pt["exact"], pt["acceptance"],
                    pt["delta"], pt["max_relative_difference_to_saved"],
                    pt["within_tolerance"], pt["saved_within_tolerance"],
                    pt["single_fail_share"], pt["double_fail_share"],
                    pt["higher_fail_share"], pt["single_accept_share"],
                    pt["double_accept_share"], pt["higher_accept_share"],
                    pt["q_no_high"], pt["no_high_within_tolerance"], json.dumps(pt["retained_interval"]),
                ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True,
                        help="where to write metrics.json (comparison.csv beside it)")
    args = parser.parse_args()
    result = run()
    write_output(result, args.output)
    flag_bad = result["summary"]["flag_out_of_tolerance_p"]
    print("points per mode:", {m: len(result["points"][m]) for m in ("flag", "msmt")})
    print("flag out-of-tolerance:", len(flag_bad))
    print("no-high enters tolerance for", result["summary"]["no_high_enters_tolerance"])
    print("ratio msmt/flag at 1e-6: %.6f" % result["summary"]["stabilizer_to_flag_ratio"])


if __name__ == "__main__":
    main()
