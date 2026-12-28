"""Run all five steps against a pinned upstream checkout from run_experiment.py."""
import argparse
import os
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--upstream', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--workers', default=5, type=int)
    args = parser.parse_args()
    out = args.output.parent
    if args.output.name != 'metrics.json':
        parser.error('Use a fresh directory with output name metrics.json')
    out.mkdir(exist_ok=True, parents=True)
    work = out/'jobs'
    work.mkdir()
    env = dict(os.environ, PYTHONPATH=str(args.upstream.resolve()), OMP_NUM_THREADS='1',
               MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1')
    for step, params in [
        ('train', ['--work', work, '--workers', str(args.workers)]),
        ('eval', ['--work', work, '--output', args.output]),
        ('budget', ['--work', work, '--results', out]),
        ('teacher', ['--work', work, '--upstream', args.upstream, '--metrics', args.output]),
        ('compare', ['--metrics', args.output, '--output', out/'comparison.csv']),
    ]:
        script = Path(__file__).with_name(f'gate_{step}.py')
        subprocess.run([sys.executable, '-B', script, *params], env=env, check=True)


if __name__ == '__main__':
    main()
