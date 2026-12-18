"""MEK two-round partial sibling matching enumeration."""

import argparse, csv, itertools, json
from pathlib import Path
import mek_siblings as base
from mek_precision import pure_baselines

B_ONLY = [(name, float(e), float(c)) for name, e, c in pure_baselines(maxlen=2)]


def costs(k, a1, a2, target):
    name, _, ref = next(r for r in B_ONLY if r[1] <= target)

    def account(parents):
        cost = parents * 10 / (2 * a1 * a2)
        ratio = ref / cost
        return dict(
            parents=parents,
            cost=cost,
            delta_cost=cost - 27.9,
            improvement=ratio,
            delta_improvement=ratio - 9.4,
            cost_hit=27.85 <= cost < 27.95,
            improvement_hit=9.35 <= ratio < 9.45,
        )

    return dict(
        baseline=name, baseline_cost=ref, full_use=account(5), discard=account(10 - k)
    )


N = 10
TARGET = 7e-6


def partial_matchings(items, k):
    if k == 0:
        yield ()
        return
    a = items[0]
    # leave a unmatched
    if len(items) - 1 >= 2 * k:
        yield from partial_matchings(items[1:], k)
    for j in range(1, len(items)):
        b = items[j]
        for tail in partial_matchings(items[1:j] + items[j + 1 :], k - 1):
            yield ((a, b),) + tail


def block(pair_probs, pairs):
    paired = {i for edge in pairs for i in edge}
    singles = [i for i in range(N) if i not in paired]
    raw = [0.0] * 4
    factors = [[(s, pair_probs[s]) for s in range(4)] for _ in pairs]
    factors += [
        [(1, 1 - pair_probs[2] - pair_probs[3]), (2, pair_probs[2] + pair_probs[3])]
        for _ in singles
    ]
    for choices in itertools.product(*factors):
        mass = 1.0
        mask = 0
        for idx, (state, prob) in enumerate(choices):
            mass *= prob
            if idx < len(pairs):
                i, j = pairs[idx]
                if state & 2:
                    mask |= 1 << i
                if state & 1:
                    mask |= 1 << j
            elif state == 2:
                mask |= 1 << singles[idx - len(pairs)]
        if mass:
            for e, v in enumerate(base.responses()[mask]):
                raw[e] += mass * v
    acc = sum(raw)
    return [v / acc for v in raw], acc


def summarize(k, pair_probs, a1):
    cases = []
    for pairs in partial_matchings(tuple(range(N)), k):
        d, a = block(pair_probs, pairs)
        e1 = d[2] + d[3]
        e2 = d[1] + d[3]
        cases.append((pairs, d, a, e1, e2))
    means = [(x[3] + x[4]) / 2 for x in cases]

    def record(x):
        p, d, a, e1, e2 = x
        return dict(
            pairs=[list(q) for q in p],
            accept=a,
            output_00_01_10_11=d,
            output1_error=e1,
            output2_error=e2,
            mean_error=(e1 + e2) / 2,
            **costs(k, a1, a, max(e1, e2)),
        )

    accounting = [costs(k, a1, a, max(e1, e2)) for _, _, a, e1, e2 in cases]
    hits = [
        6.5e-6 <= e1 < 7.5e-6 and 6.5e-6 <= e2 < 7.5e-6 for _, _, a, e1, e2 in cases
    ]
    models = {}
    for mode in ("full_use", "discard"):
        vals = [item[mode] for item in accounting]
        models[mode] = dict(
            max_cost_on_error_hits=max(
                (v["cost"] for h, v in zip(hits, vals, strict=True) if h), default=None
            ),
            cost_min=min(v["cost"] for v in vals),
            cost_max=max(v["cost"] for v in vals),
            cost_hits=sum(v["cost_hit"] for v in vals),
            improvement_hits=sum(v["improvement_hit"] for v in vals),
            all_hits=sum(
                h and v["cost_hit"] and v["improvement_hit"]
                for h, v in zip(hits, vals, strict=True)
            ),
        )
    return dict(
        pair_count=k,
        matching_count=len(cases),
        cost_models=models,
        lemma_iv_1=(k == 0),
        first_in_rounding_window=sum(6.5e-6 <= x[3] < 7.5e-6 for x in cases),
        second_in_rounding_window=sum(6.5e-6 <= x[4] < 7.5e-6 for x in cases),
        mean_in_rounding_window=sum(6.5e-6 <= m < 7.5e-6 for m in means),
        both_in_rounding_window=sum(
            6.5e-6 <= x[3] < 7.5e-6 and 6.5e-6 <= x[4] < 7.5e-6 for x in cases
        ),
        min_first=record(min(cases, key=lambda x: x[3])),
        max_first=record(max(cases, key=lambda x: x[3])),
        min_second=record(min(cases, key=lambda x: x[4])),
        max_second=record(max(cases, key=lambda x: x[4])),
        min_mean=record(min(cases, key=lambda x: (x[3] + x[4]) / 2)),
        max_mean=record(max(cases, key=lambda x: (x[3] + x[4]) / 2)),
        closest_first=record(min(cases, key=lambda x: abs(x[3] - TARGET))),
        closest_second=record(min(cases, key=lambda x: abs(x[4] - TARGET))),
        closest_mean=record(min(cases, key=lambda x: abs((x[3] + x[4]) / 2 - TARGET))),
    )


def build():
    pp, a1 = base.first_pair_distribution(0.01)
    classes = [summarize(k, pp, a1) for k in range(6)]
    return dict(
        source="Meier, Eastin & Knill, arXiv:1204.4221v1 §§III–V, Lemma IV.1, Table I",
        p=0.01,
        input_positions=10,
        categories=classes,
        first_acceptance=a1,
        pure_B=B_ONLY,
        table_I_AA=dict(error=7e-6, cost=27.9, improvement=9.4),
        limits="Full reuse across blocks or discard all unmatched sibling outputs. Asymptotic costs include both rejection rates. Positive pair counts violate Lemma IV.1.",
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True, type=Path)
    a = ap.parse_args()
    r = build()
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(
        json.dumps(r, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    rows = []
    for c in r["categories"]:
        for key in (
            "min_first",
            "max_first",
            "min_second",
            "max_second",
            "min_mean",
            "max_mean",
            "closest_first",
            "closest_second",
            "closest_mean",
        ):
            x = c[key]
            rows.append(
                dict(
                    pair_count=c["pair_count"],
                    matching_count=c["matching_count"],
                    selection=key,
                    pairs=json.dumps(x["pairs"], separators=(",", ":")),
                    accept=x["accept"],
                    error1=x["output1_error"],
                    error2=x["output2_error"],
                    mean_error=x["mean_error"],
                    pure_B=x["baseline"],
                    full_cost=x["full_use"]["cost"],
                    discard_cost=x["discard"]["cost"],
                    full_ratio=x["full_use"]["improvement"],
                    discard_ratio=x["discard"]["improvement"],
                    all_hits_full=c["cost_models"]["full_use"]["all_hits"],
                    all_hits_discard=c["cost_models"]["discard"]["all_hits"],
                    delta_error1=x["output1_error"] - 7e-6,
                    delta_error2=x["output2_error"] - 7e-6,
                )
            )
    with a.output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
