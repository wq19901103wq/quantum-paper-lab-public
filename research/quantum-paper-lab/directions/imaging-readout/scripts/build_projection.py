"""Compile the pinned CAPS projection kernel unchanged; retain build provenance."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shlex
import subprocess
import sys
import sysconfig

ROOT = Path(__file__).resolve().parents[1]
COMMIT = '149c7965b3ce81610ecca57af681e80b834c0df6'
SUBMODULES = {'extern/eigen': 'c29c800126982c561e8d0b9255dc65474cd98de3',
              'extern/pybind11': '50acb81b0a0f769dedd265727ade44e03778a977'}


def git(path, *args):
    """读取指定上游仓库的 Git 输出；用于锁定主仓库与两个 C++ 子模块。"""
    return subprocess.check_output(['git', '-C', str(path), *args], text=True).strip()


def main():
    """构建固定提交的 CAPS C++17 扩展，检查 OpenMP 架构、导入和产物哈希。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--omp-prefix', type=Path)
    args = parser.parse_args()
    source = args.source.resolve()
    for path, commit in {'.': COMMIT, **SUBMODULES}.items():
        if git(source / path, 'rev-parse', 'HEAD') != commit:
            parser.error(f'Unexpected revision: {path}')
        if git(source / path, 'status', '--porcelain', '--untracked-files=no'):
            parser.error(f'Modified upstream: {path}')
    build = ROOT / '.build/projection'
    build.mkdir(parents=True, exist_ok=False)
    compiler = shlex.split(os.environ.get('CXX', 'c++'))
    flags = ['-O3', '-std=c++17', '-shared', '-fPIC']
    for inc in [source / 'neutral_atom_image_analysis_cpp/include', source / 'extern/eigen',
                source / 'extern/pybind11/include', Path(sysconfig.get_path('include'))]:
        flags += ['-I', str(inc)]
    if sys.platform == 'darwin':
        if args.omp_prefix is None:
            parser.error('macOS needs --omp-prefix matching the Python architecture')
        prefix = args.omp_prefix.resolve()
        subprocess.run(['lipo', str(prefix / 'lib/libomp.dylib'), '-verify_arch', platform.machine()], check=True)
        sdk = subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip()
        flags += ['-arch', platform.machine(), '-isysroot', sdk, '-isystem', sdk+'/usr/include/c++/v1',
                  '-Xpreprocessor', '-fopenmp', '-I', str(prefix / 'include'),
                  '-undefined', 'dynamic_lookup', '-L', str(prefix / 'lib'),
                  '-Wl,-rpath,'+str(prefix / 'lib'), '-lomp']
    elif sys.platform.startswith('linux'):
        flags += ['-fopenmp']
    else:
        parser.error('This build adapter supports macOS/Linux')
    extension = build / ('neutral_atom_image_analysis_cpp'+sysconfig.get_config_var('EXT_SUFFIX'))
    sources = sorted((source / 'neutral_atom_image_analysis_cpp/src').glob('*.cpp'))
    command = [*compiler, *flags, *map(str, sources), '-o', str(extension)]
    subprocess.run(command, check=True)
    subprocess.run([sys.executable, '-c', 'import neutral_atom_image_analysis_cpp'],
                   cwd=build, check=True)
    (build / 'manifest.json').write_text(json.dumps(dict(commit=COMMIT, submodules=SUBMODULES,
        command=command, python=sys.version, platform=platform.platform(), patches=[],
        compiler=subprocess.check_output([*compiler, '--version'], text=True),
        extension_sha256=hashlib.sha256(extension.read_bytes()).hexdigest()), indent=2)+'\n')
    print('Unmodified projection kernel built and loaded.')


if __name__ == '__main__':
    main()
