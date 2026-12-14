"""Run the author's particle search, journaling its eight-episode tasks between stage writes."""
import argparse
import fcntl
import hashlib
from importlib.metadata import version
import json
import math
from pathlib import Path
import sqlite3
import sys
from time import time


class CheckpointPool:
    def __init__(self, pool, connection, stage):
        self.pool = pool
        self.connection = connection
        self.stage = stage

    def map(self, run_chunk, tasks):
        saved = dict(self.connection.execute(
            "select position, payload from chunks where stage=?", (self.stage,)))
        pending = []
        keys = [json.dumps(task, sort_keys=True) for task in tasks]
        for i, key in enumerate(keys):
            if i not in saved:
                pending.append(i)
            elif json.loads(saved[i])[0] != key:
                raise ValueError(f"Candidate or seeds changed in {self.stage} at chunk {i}")

        computed = self.pool.map(run_chunk, (tasks[i] for i in pending))
        for i, task in enumerate(tasks):
            if i in saved:
                _, rewards = json.loads(saved[i])
            else:
                rewards = next(computed)
                if len(rewards) != len(task[-1]) or not all(map(math.isfinite, rewards)):
                    raise ValueError(f"Incomplete rewards in {self.stage} at chunk {i}")
                with self.connection:
                    self.connection.execute("insert into chunks values (?,?,?,?,?)", (
                        self.stage, i, json.dumps([keys[i], rewards]), len(rewards), time()))
            yield rewards


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--workers", type=int, default=10)
    args = parser.parse_args()
    source, output = args.source.resolve(), args.output.resolve()
    sys.path.insert(0, str(source))
    from scripts import tune_fig4

    output.mkdir(parents=True, exist_ok=True)
    with (output / "search.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with sqlite3.connect(output / "checkpoints.sqlite") as db:
            sources = [*sorted((source / "src").rglob("*.py")),
                       source / "scripts/tune_fig4.py", source / "scripts/evaluate_fig4.py"]
            fingerprint = {str(p.relative_to(source)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
            fingerprint.update({p: version(p) for p in ("numpy", "numba", "scipy", "gymnasium", "torch", "sdeint")})
            db.execute("create table if not exists provenance (fingerprint text primary key)")
            db.execute("""create table if not exists chunks (stage text, position integer, payload text,
                       episodes integer, finished real, primary key(stage,position))""")
            previous = db.execute("select fingerprint from provenance").fetchone()
            if previous and json.loads(previous[0]) != fingerprint:
                raise ValueError("The simulation source or environment changed since the search began")
            db.execute("insert or ignore into provenance values (?)", (json.dumps(fingerprint, sort_keys=True),))
            db.commit()
            stage = tune_fig4.stage

            def checkpoint_stage(pool, kind, scenario, units, seed_start, episodes, path):
                name = str(path.relative_to(output))
                results = stage(CheckpointPool(pool, db, name), kind, scenario, units, seed_start, episodes, path)
                print(f"{name}: {len(results) * episodes} episodes", flush=True)
                return results

            tune_fig4.stage = checkpoint_stage
            sys.argv = [str(source / "scripts/tune_fig4.py"), "--kinds", "particle", "--workers", str(args.workers),
                        "--scenarios", "nominal", "hot_delta12p5", "--replicates", "4", "--output-dir", str(output)]
            tune_fig4.main()


if __name__ == "__main__":
    main()
