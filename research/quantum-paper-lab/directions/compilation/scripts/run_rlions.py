"""Run the pinned RLIonS author's environment and compiler component tests."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET


def main():
    """执行锁定 RLIonS 的五个作者测试文件，从 JUnit XML 统计结果并写指标。

    非零测试返回码原样退出；平台为离子阱，不是中性原子编译或训练复现。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--upstream', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    tests = ['test_q_env.py', 'test_translate_action.py', 'test_gate_depth.py',
             'test_encoder_basic.py', 'test_encoder_b.py']
    report = args.output.parent / 'pytest.xml'
    command = [sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider',
               *['test/'+name for name in tests], '--junitxml', str(report)]
    result = subprocess.run(command, cwd=args.upstream)
    if result.returncode:
        raise SystemExit(result.returncode)
    root = ET.parse(report).getroot()
    suites = list(root.iter('testsuite'))
    totals = {key: sum(int(s.get(key, '0')) for s in suites)
              for key in ('tests', 'failures', 'errors', 'skipped')}
    assert totals['tests'] > 0 and totals['failures'] == totals['errors'] == 0
    args.output.write_text(json.dumps(dict(
        scope='author ion-trap environment/action/encoder/gate-depth checks; trained compiler policy not evaluated',
        upstream_tests=tests, result=totals, platform='ion trap, CPU JAX'), indent=2)+'\n')


if __name__ == '__main__':
    main()
