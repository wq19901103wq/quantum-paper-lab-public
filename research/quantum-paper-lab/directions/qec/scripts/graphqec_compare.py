"""Recompute released BB72 results without rerunning or overwriting raw counts.

The author's per-round rate uses parity fidelity, not probability of no errors.
Only block-rate intervals are estimated: the 12 bits within a shot correlate.
"""
import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path


def lfr(rate, cycles):
    return (1 - (1 - 2 * rate) ** (1 / (cycles + 1))) / 2


def wilson(errors, shots):
    z = 1.959963984540054
    p = errors / shots
    center = (p + z*z/(2*shots)) / (1 + z*z/shots)
    half = z * math.sqrt(p*(1-p)/shots + z*z/(4*shots*shots)) / (1 + z*z/shots)
    return [center-half, center+half]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--nn', type=Path, required=True)
    parser.add_argument('--bposd', type=Path, required=True)
    parser.add_argument('--author-csv', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    with args.author_csv.open() as f:
        author = [x for x in csv.DictReader(f) if x['profile'] == '[[72,12,6]]'
                  and x['decoder'] in ('GraphQEC', 'BPOSD')]
    # This also prevents a future formula change silently departing from the release.
    assert all(math.isclose(lfr(float(x['Error rate']), int(x['rmax'])),
                            float(x['Logical Failure Rate']), abs_tol=1e-14) for x in author)
    rows, inputs = [], {}
    for method, directory in [('GraphQEC', args.nn), ('BPOSD', args.bposd)]:
        source = directory / 'metrics.json'
        inputs[method] = dict(path=str(source), sha256=hashlib.sha256(source.read_bytes()).hexdigest())
        for local in json.loads(source.read_text())['records']:
            match, = [x for x in author if x['decoder'] == method and float(x['p']) == local['p']]
            rate = local['failed_qubits'] / (12 * local['shots'])
            corrected = lfr(rate, 5)
            rows.append(dict(method=method, p=local['p'], shots=local['shots'],
                failed_qubits=local['failed_qubits'], failed_shots=local['failed_shots'],
                logical_bit_error_rate=rate, logical_failure_rate_per_round=corrected,
                superseded_local_per_round=local['logical_failure_rate_per_round'],
                logical_block_error_rate=local['failed_shots']/local['shots'],
                block_wilson95=wilson(local['failed_shots'], local['shots']),
                author_shots=int(match['sampled shots']),
                author_logical_failure_rate_per_round=float(match['Logical Failure Rate']),
                local_over_author=corrected/float(match['Logical Failure Rate']),
                decode_seconds=local['decode_seconds']))
    output = dict(records=rows, inputs=inputs,
        author_csv_sha256=hashlib.sha256(args.author_csv.read_bytes()).hexdigest(),
        formula='(1-(1-2*failed_qubits/(shots*12))**(1/(cycles+1)))/2; cycles=5',
        scope='reanalysis of existing counts; no new shots',
        bit_interval=None, bit_interval_reason='Per-shot bit-error counts were not saved; logical bits correlate.',
        paper_reproduced=False)
    (args.output/'metrics.json').write_text(json.dumps(output, indent=2))
    (args.output/'run.json').write_text(json.dumps(dict(status='passed', analysis_only=True,
        command=[sys.executable, *sys.argv], scope=output['scope'],
        author_formula_matches_all_bb72_csv_rows=True, paper_reproduced=False), indent=2))
    for x in rows:
        print(f"{x['method']:8} p={x['p']:.4f} local={x['logical_failure_rate_per_round']:.8f} author={x['author_logical_failure_rate_per_round']:.8f} ratio={x['local_over_author']:.3f}")


if __name__ == '__main__':
    main()
