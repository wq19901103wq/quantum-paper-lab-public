"""Run a pinned integration and preserve its command, environment, log and result.

Use --list to see entries. Each direction owns its Python environment and code.
Upstream repositories are kept outside the published source tree, never copied.
"""
import argparse
import datetime
import hashlib
import json
import os
import math
import signal
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]


def git(path, *args):
    """在指定仓库运行只读 Git 子命令，返回去掉首尾空白的文本；命令失败直接抛错。"""
    return subprocess.check_output(["git", "-C", str(path), *args], text=True).strip()


def main():
    """解析实验 ID 与新输出目录，校验上游版本并运行子进程。

    超时单位为秒；成功需退出码为 0 且 metrics.json 存在。写入命令、环境、
    日志和代码哈希到 run.json；passed 仅表示接入完成，不代表论文复现。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", nargs="?")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--upstream", type=Path)
    parser.add_argument("--output", type=Path, help="New directory; existing results are never replaced")
    parser.add_argument("--timeout", type=float, default=600, help="Maximum seconds per experiment")
    args = parser.parse_args()
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error('--timeout must be positive and finite')
    entries = json.loads((ROOT / "catalog/experiments.json").read_text())["experiments"]
    if args.list:
        for entry in entries:
            print(f"{entry['id']}: {entry['scope']}")
        return
    matches = [entry for entry in entries if entry["id"] == args.name]
    if len(matches) != 1 or args.output is None:
        parser.error("Choose an entry from --list and supply --output")
    entry = matches[0]
    direction = ROOT / "directions" / entry["direction"]
    python = direction / entry.get("environment", ".venv") / "bin/python"
    if not python.exists():
        parser.error(f"Create the direction environment first: {direction}")
    command = [str(python), str(direction / entry["script"])]
    source = None
    if entry.get("upstream"):
        if args.upstream is None:
            parser.error("--upstream is required (pinned author checkout)")
        checkout = args.upstream.resolve()
        source = entry["upstream"]
        if git(checkout, "rev-parse", "HEAD") != source["commit"]:
            parser.error("Upstream commit does not match catalog/experiments.json")
        if git(checkout, "status", "--porcelain", "--untracked-files=no"):
            parser.error("Upstream tracked files have local modifications")
        command += ["--upstream", str(checkout)]
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    command += ["--output", str(output / "metrics.json")]
    env = os.environ.copy()
    env.update(MPLBACKEND="Agg", MPLCONFIGDIR=str(output / "mpl-cache"),
               XDG_CONFIG_HOME=str(output / "config"), XDG_CACHE_HOME=str(output / "cache"),
               PYTHONHASHSEED="0", JAX_PLATFORMS="cpu")
    started = time.perf_counter()
    failure = None
    with (output / "run.log").open("w") as log:
        proc = subprocess.Popen(command, cwd=direction, env=env, stdout=log,
                                stderr=subprocess.STDOUT, start_new_session=True)
        try:
            exit_code = proc.wait(timeout=args.timeout)
        except (subprocess.TimeoutExpired, KeyboardInterrupt) as exc:
            # Author decoders may spawn workers: terminate the entire process group.
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
            exit_code = 124 if isinstance(exc, subprocess.TimeoutExpired) else 130
            failure = f"Exceeded {args.timeout} seconds" if exit_code == 124 else 'Interrupted by user'
    success = exit_code == 0 and (output / "metrics.json").is_file()
    if success:
        json.loads((output / "metrics.json").read_text())
    versions = subprocess.check_output([str(python), "-c",
        "import importlib.metadata as m,json,platform; print(json.dumps({'python':platform.python_version(),"
        "'machine':platform.machine(),'packages':{d.metadata['Name']:d.version for d in m.distributions()}}))"], text=True)
    record = dict(experiment=entry, status="passed" if success else "failed", exit_code=exit_code,
                  failure_reason=failure,
                  elapsed_seconds=time.perf_counter()-started, command=command,
                  timestamp_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  environment=json.loads(versions), paper_reproduced=False,
                  script_sha256=hashlib.sha256((direction / entry["script"]).read_bytes()).hexdigest(),
                  adapter_sha256={str(p.relative_to(direction)): hashlib.sha256(p.read_bytes()).hexdigest()
                                  for p in sorted((direction/'scripts').glob('*.py'))})
    (output / "run.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"status":record["status"], "output":str(output)}, ensure_ascii=False))
    if not success:
        print((output / "run.log").read_text()[-6000:], file=sys.stderr)
        raise SystemExit(exit_code or 1)


if __name__ == "__main__":
    main()
