"""Run unchanged author C++ tests using Xilinx AP types and functional FIFOs.

This is neither HLS synthesis nor a clock/DDR/AXI latency simulation.
Third-party source is supplied separately; no author code is redistributed.
"""
import argparse
import json
from pathlib import Path
import platform
import re
import subprocess
import time


def parse_results(content):
    """Keep functional counts, including the expected partial-fill case."""
    matched = re.search(r'RESULT: (\d+) passed, (\d+) failed', content)
    datasets = []
    for row in re.finditer(
            r'^\s+(\d+x\d+)\s+(\d+x\d+)\s+(\d+x\d+)\s+'
            r'(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(OK|INCOMPLETE)',
            content, re.MULTILINE):
        values = row.groups()
        datasets.append(dict(zip(
            ['dataset', 'zone', 'grid', 'detected_atoms', 'targets', 'filled',
             'moves', 'created_atoms', 'controller_status', 'verdict'],
            [*values[:3], *map(int, values[3:9]), values[9]])))
    partial = re.search(r'ERR_SORT\)\s+targets = (\d+)/(\d+)', content)
    return dict(passed=int(matched[1]) if matched else None,
                failed=int(matched[2]) if matched else None,
                no_parking=dict(filled=int(partial[1]), targets=int(partial[2])) if partial else None,
                datasets=datasets, paper_reproduced=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--ap-types', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    source, ap, output = (x.resolve() for x in (args.source, args.ap_types, args.output))
    output.mkdir(parents=True, exist_ok=False)
    wrappers = Path(__file__).resolve().parent / 'atomflow_cpu'
    commit = lambda path: subprocess.check_output(['git', '-C', str(path), 'rev-parse', 'HEAD'], text=True).strip()
    compiler = subprocess.check_output(['c++', '--version'], text=True).splitlines()[0]
    cmd = ['c++', '-std=c++14', '-O1', '-Wno-unknown-pragmas',
           '-I'+str(wrappers), '-I'+str(ap/'include')]
    # Recent standalone Apple toolchains keep libc++ inside the SDK.
    if platform.system() == 'Darwin':
        sdk = subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip()
        cmd += ['-isysroot', sdk, '-isystem', str(Path(sdk)/'usr/include/c++/v1')]
        # Xilinx's optional std::complex specializations assume libstdc++.
        # AtomFlow uses real floats / ap_uint only; omit those unused wrappers
        # on libc++, retaining the original arbitrary-precision arithmetic.
        cmd += ['-D__AP_INT_SPECIAL_H__', '-D__AP_FIXED_SPECIAL_H__']
    for directory in ['atomflow_controller/src', 'Image_analysis/src', 'sorting-organized-main/src']:
        cmd += ['-I'+str(source/directory)]
    cmd += [str(source/file) for file in ['atomflow_controller/atomflow_controller.cpp',
            'Image_analysis/src/image_analysis.cpp', 'sorting-organized-main/src/sortLatticeByRow.cpp',
            'atomflow_controller/src/tb_atomflow_controller.cpp']]
    cmd += ['-o', str(output/'testbench')]
    run = dict(source_commit=commit(source), ap_types_commit=commit(ap), compiler=compiler,
               platform=platform.platform(), command=cmd, paper_reproduced=False,
               scope='author functional C++ tests; local unbounded FIFO/word-address burst adapters; no cycle timing')
    (output/'run.json').write_text(json.dumps(run, indent=2)+'\n')
    start = time.perf_counter()
    with (output/'compile.log').open('w') as log:
        compiled = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT)
    run['compile_seconds'] = time.perf_counter()-start
    run['compile_returncode'] = compiled.returncode
    if compiled.returncode == 0:
        start = time.perf_counter()
        with (output/'testbench.log').open('w') as log:
            tested = subprocess.run([str(output/'testbench')], cwd=source, stdout=log, stderr=subprocess.STDOUT)
        run['functional_cpu_wall_seconds'] = time.perf_counter()-start
        run['test_returncode'] = tested.returncode
        content = (output/'testbench.log').read_text()
        metrics = parse_results(content)
        metrics['functional_cpu_wall_seconds'] = run['functional_cpu_wall_seconds']
        (output/'metrics.json').write_text(json.dumps(metrics, indent=2)+'\n')
    run['status'] = ('passed' if run.get('test_returncode') == 0
                     and metrics['passed'] and metrics['failed'] == 0 else 'failed')
    (output/'run.json').write_text(json.dumps(run, indent=2)+'\n')
    print(json.dumps(run, indent=2), flush=True)
    raise SystemExit(0 if run['status'] == 'passed' else 1)


if __name__ == '__main__':
    main()
