"""Recompute the author's QV6 optimality-gap table from released data.

Runs the original entry point unchanged. The local seed makes its randomized
ordering repeatable; these are archived compiler outcomes, not new policy runs.
"""
import argparse
import contextlib
import hashlib
import io
import json
import os
import platform
import runpy
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--upstream', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--seed', type=int, default=20261102)
    args = parser.parse_args()
    upstream, output = args.upstream.resolve(), args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    start = time.perf_counter()
    source = upstream / 'eval_table_qv_sat_opt.py'
    csv = upstream / 'Data/qv6_long/rlions/long-qv6-qvls_x_50_b_fd_l4.csv'
    np.random.seed(args.seed)
    tables = []
    original = pd.DataFrame.to_latex

    def capture(frame, *a, **kw):
        tables.append(frame.to_dict(orient='records'))
        return original(frame, *a, **kw)

    pd.DataFrame.to_latex = capture
    command = sys.argv.copy()
    sys.argv = [str(source), '--csv', str(csv)]
    log = io.StringIO()
    os.chdir(upstream)
    try:
        with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            runpy.run_path(str(source), run_name='__main__')
    finally:
        pd.DataFrame.to_latex = original
        (output / 'run.log').write_text(log.getvalue())
    (output / 'metrics.json').write_text(json.dumps({'tables': tables}, indent=2))
    metadata = dict(command=command, status='passed', seed=args.seed,
                    scope='author archived simulation data reanalysis; no policy training or compilation',
                    upstream_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
                    source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                    data_sha256=hashlib.sha256(csv.read_bytes()).hexdigest(),
                    problems=100, resamples_per_problem_per_budget=50,
                    budgets_seconds=[.1, 1, 10, 100],
                    time_semantics='author recorded compile times; not local benchmark',
                    local_seed_differs_from_unspecified_author_seed=True,
                    data_license='CC-BY-4.0', code_license='AGPL-3.0-or-later',
                    numpy=np.__version__, pandas=pd.__version__, platform=platform.platform(),
                    wall_seconds=time.perf_counter()-start, paper_reproduced=False)
    (output / 'run.json').write_text(json.dumps(metadata, indent=2))
    print(log.getvalue())


if __name__ == '__main__':
    main()
