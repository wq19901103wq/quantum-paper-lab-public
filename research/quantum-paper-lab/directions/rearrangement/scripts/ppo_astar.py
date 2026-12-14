#!/usr/bin/env python3
"""Local lazy A* shortest paths, not the author's implementation; stdlib only."""
import argparse
import csv
import heapq
import itertools
import json
from pathlib import Path
import random
import statistics
from ppo_exact import plan_cost, PAPER_TABLE_3, PAPER_URL


def successors(state):
    n = len(state)
    for offset in range(n//2):
        for s in (n//2-1-offset, n//2+offset):
            d = s+1 if s < n//2 else s-1
            if state[s] == "1" and state[d] == "0":
                chars = list(state)
                chars[s], chars[d] = "0", "1"
                yield "".join(chars), s


def replay(initial, actions):
    chars = list(initial)
    n = len(chars)
    for s in actions:
        if not 0 <= s < n:
            raise ValueError("source outside array")
        d = s+1 if s < n//2 else s-1
        if chars[s] != "1" or chars[d] != "0":
            raise ValueError("illegal move")
        chars[s], chars[d] = "0", "1"
    if "0" in chars[3*n//10:7*n//10]:
        raise ValueError("incomplete target")
    return "".join(chars)


def astar(initial, max_expansions=100000):
    if len(initial)<10 or len(initial)%10 or set(initial)-set("01"):
        raise ValueError("binary length must be a positive multiple of ten")
    h0 = plan_cost(initial)
    if h0 is None:
        return dict(status="unreachable", actions=[], expanded=0, generated=0)
    serial = itertools.count()
    heap = [(h0, 0, next(serial), initial, None)]
    best, parents = {initial: 0}, {}
    expanded = generated = 0
    while heap:
        f, ng, _, state, iterator = heapq.heappop(heap)
        g = -ng
        if best.get(state) != g:
            continue
        if iterator is None:
            if "0" not in state[3*len(state)//10:7*len(state)//10]:
                actions, cur = [], state
                while cur != initial:
                    cur, action = parents[cur]
                    actions.append(action)
                actions.reverse()
                replay(initial, actions)
                assert len(actions) == h0
                return dict(status="success", actions=actions,
                            expanded=expanded, generated=generated)
            if expanded >= max_expansions:
                return dict(status="budget_exhausted", actions=[],
                            expanded=expanded, generated=generated)
            expanded += 1
            iterator = successors(state)
        try:
            child, action = next(iterator)
        except StopIteration:
            continue
        # Consistent exact h makes parent f a lower bound for deferred children.
        heapq.heappush(heap, (f, -g, next(serial), state, iterator))
        generated += 1
        if g+1 >= best.get(child, float("inf")):
            continue
        hc = plan_cost(child)
        if hc is None:
            continue
        best[child], parents[child] = g+1, (state, action)
        heapq.heappush(heap, (g+1+hc, -g-1, next(serial), child, None))
    raise AssertionError("finite h but exhausted frontier")


def stats(values):
    return dict(mean=statistics.mean(values) if values else None,
                std=statistics.stdev(values) if len(values)>1 else None)


def run(sizes, episodes, budget):
    rows = []
    for n, pm, ps, am, astar_std in PAPER_TABLE_3:
        if n not in sizes:
            continue
        records = []
        for episode in range(episodes):
            seed = 202612150000+n*10000+episode
            rng = random.Random(seed)
            initial = "".join("1" if rng.random()<.6 else "0" for _ in range(n))
            records.append(dict(seed=seed, initial=initial, **astar(initial, budget)))
        good = [len(r["actions"]) for r in records if r["status"]=="success"]
        all_stats = stats([len(r["actions"]) for r in records])
        row = dict(sites=n, episodes=episodes, success=len(good),
                   unreachable=sum(r["status"]=="unreachable" for r in records),
                   budget_exhausted=sum(r["status"]=="budget_exhausted" for r in records),
                   all=all_stats, successful=stats(good), paper_ppo=[pm, ps],
                   paper_astar=[am, astar_std], records=records)
        for label, mean, std in (("ppo",pm,ps), ("astar",am,astar_std)):
            row["delta_"+label+"_mean"] = all_stats["mean"]-mean
            row["delta_"+label+"_std"] = all_stats["std"]-std if all_stats["std"] is not None else None
        rows.append(row)
        print("completed N=%d: %d/%d" % (n,len(good),episodes), flush=True)
    return dict(paper_reproduced=False, paper=PAPER_URL, probability=.6, ddof=1,
                method="local lazy A*; exact h; f then deeper g; no training",
                seed_rule="202612150000 + sites*10000 + episode",
                max_expansions=budget, selection="all independent Bernoulli episodes",
                failure_convention="unreachable/budget failure count zero; separate statuses",
                sizes=rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", required=True)
    ap.add_argument("--include-paths", action="store_true", help="also store initial states and replayed actions")
    ap.add_argument("--sizes", nargs="+", type=int, default=[r[0] for r in PAPER_TABLE_3])
    ap.add_argument("--episodes", type=int, default=1000)
    ap.add_argument("--max-expansions", type=int, default=100000)
    args = ap.parse_args()
    if args.episodes<1 or args.max_expansions<1 or not set(args.sizes)<={r[0] for r in PAPER_TABLE_3}:
        ap.error("invalid sizes or budget")
    payload = run(args.sizes,args.episodes,args.max_expansions)
    for size in payload["sizes"]:
        for record in size["records"]:
            record["moves"] = len(record["actions"])
            if not args.include_paths:
                del record["actions"], record["initial"]
    output = Path(args.output)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(payload,indent=2,allow_nan=False)+"\n")
    with output.with_name("comparison.csv").open("w",newline="") as f:
        writer=csv.writer(f,lineterminator="\n")
        writer.writerow(["sites","success","unreachable","budget_exhausted","all_mean","all_std",
                         "success_mean","success_std","paper_ppo_mean","paper_ppo_std",
                         "paper_astar_mean","paper_astar_std","delta_ppo_mean","delta_astar_mean",
                         "delta_ppo_std","delta_astar_std"])
        for r in payload["sizes"]:
            writer.writerow([r["sites"],r["success"],r["unreachable"],r["budget_exhausted"],
                             r["all"]["mean"],r["all"]["std"],r["successful"]["mean"],
                             r["successful"]["std"],*r["paper_ppo"],*r["paper_astar"],
                             r["delta_ppo_mean"],r["delta_astar_mean"],
                             r["delta_ppo_std"],r["delta_astar_std"]])


if __name__=="__main__":
    main()
