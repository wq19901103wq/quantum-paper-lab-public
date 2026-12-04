"""Build the pinned upstream sources; only a standard-library portability patch is applied."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shlex
import shutil
import subprocess
import sys
import sysconfig

ROOT = Path(__file__).resolve().parents[1]


def run(args, **kwargs):
    """将 Path 等参数转为字符串后执行子进程；非零返回码立即抛错。"""
    return subprocess.run([str(x) for x in args], check=True, **kwargs)


def git_output(path, *args):
    """读取指定源码仓库的 Git 输出；用于校验提交和本地修改。"""
    return subprocess.check_output(["git", "-C", str(path), *args], text=True).strip()


def main():
    """按 upstream.lock.json 获取或核验源码，在构建副本内打可移植性补丁。

    校验 Python/OpenMP 架构，编译并安装本地扩展，导入成功后保存构建记录；
    不修改原作者 checkout，也不将平台二进制当作通用 wheel 发布。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="Use an existing clean, pinned HiPARS checkout")
    parser.add_argument("--omp-prefix", type=Path, help="macOS OpenMP prefix matching this Python's architecture")
    args = parser.parse_args()
    lock = json.loads((ROOT / "upstream.lock.json").read_text())
    source = (args.source or ROOT / ".deps/HiPARS").resolve()
    if not source.exists():
        source.parent.mkdir(parents=True, exist_ok=True)
        run(["git", "init", source])
        run(["git", "-C", source, "remote", "add", "origin", lock["url"]])
        run(["git", "-C", source, "fetch", "--depth", "1", "origin", lock["commit"]])
        run(["git", "-C", source, "checkout", "--detach", "FETCH_HEAD"])
    if git_output(source, "rev-parse", "HEAD") != lock["commit"]:
        raise SystemExit("Upstream revision differs from upstream.lock.json")
    # Do not reset, overwrite or switch an existing user's checkout.
    if git_output(source, "status", "--porcelain", "--untracked-files=all"):
        raise SystemExit("Upstream checkout must be clean; use a separate checkout")
    run(["git", "-C", source, "submodule", "update", "--init", "--depth", "1"])
    for relative, commit in lock["submodules"].items():
        if git_output(source / relative, "rev-parse", "HEAD") != commit:
            raise SystemExit(f"Dependency revision differs: {relative}")
        if git_output(source / relative, "status", "--porcelain", "--untracked-files=all"):
            raise SystemExit(f"Dependency has local changes: {relative}")

    # Never edit the upstream checkout. A previous build is kept as a backup.
    build = ROOT / ".build"
    build.mkdir(exist_ok=True)
    work = build / "HiPARS"
    if work.exists():
        import time
        work.rename(build / f"HiPARS.backup-{time.time_ns()}")
    work.mkdir()
    for name in ("resorting_cpp", "resorting_pip"):
        shutil.copytree(source / name, work / name)
    header = work / "resorting_cpp/include/sort.hpp"
    original = header.read_text()
    needle = "#define popcount_archspec std::__popcount"
    if original.count(needle) != 1:
        raise SystemExit("Portability patch no longer matches upstream; inspect the new version")
    header.write_text(original.replace("#pragma once", "#pragma once\n#include <bit>", 1)
                      .replace(needle, "#define popcount_archspec std::popcount"))
    patch = {
        "file": "resorting_cpp/include/sort.hpp",
        "reason": "Replace implementation-private std::__popcount with C++20 std::popcount; include <bit>.",
        "before_sha256": hashlib.sha256(original.encode()).hexdigest(),
        "after_sha256": hashlib.sha256(header.read_bytes()).hexdigest(),
    }
    compiler = shlex.split(os.environ.get("CXX", "c++"))
    common = ["-O3", "-std=c++20", "-fPIC"]
    for inc in (work / "resorting_cpp/include", source / "extern/pybind11/include",
                source / "extern/eigen", source / "extern/spdlog/include",
                Path(sysconfig.get_path("include"))):
        common += ["-I", str(inc)]
    link = ["-shared"]
    openmp = {"provider": "compiler runtime"}
    if sys.platform == "darwin":
        sdk = Path(subprocess.check_output(["xcrun", "--show-sdk-path"], text=True).strip())
        # spdlog's supported standard formatter avoids the pinned bundled fmt's
        # consteval incompatibility with Apple clang 21. No planner changes.
        common += ["-isysroot", str(sdk), "-DSPDLOG_USE_STD_FORMAT"]
        # Some CLT installs keep libc++ headers in the SDK rather than beside clang.
        if (sdk / "usr/include/c++/v1/cstddef").exists():
            common += ["-isystem", str(sdk / "usr/include/c++/v1")]
        link += ["-isysroot", str(sdk)]
        prefix = args.omp_prefix
        if prefix is None:
            raise SystemExit("On macOS pass --omp-prefix with an OpenMP installation matching Python's architecture")
        prefix = prefix.resolve()
        if not (prefix / "include/omp.h").exists() or not (prefix / "lib/libomp.dylib").exists():
            raise SystemExit("OpenMP headers/library not found under --omp-prefix")
        run(["lipo", prefix / "lib/libomp.dylib", "-verify_arch", platform.machine()])
        common += ["-arch", platform.machine(), "-Xpreprocessor", "-fopenmp", "-I", str(prefix / "include")]
        link += ["-arch", platform.machine(), "-undefined", "dynamic_lookup",
                 "-L", str(prefix / "lib"), f"-Wl,-rpath,{prefix / 'lib'}", "-lomp"]
        openmp = {"prefix": str(prefix), "library_sha256": hashlib.sha256((prefix / "lib/libomp.dylib").read_bytes()).hexdigest()}
        if (prefix / "package.json").exists():
            openmp["package"] = json.loads((prefix / "package.json").read_text())
    elif sys.platform.startswith("linux"):
        common += ["-fopenmp"]
        link += ["-fopenmp"]
    else:
        raise SystemExit("This adapter supports macOS/Linux. Use upstream Visual Studio instructions on Windows.")
    objects = []
    commands = []
    for cpp in sorted((work / "resorting_cpp/src").glob("*.cpp")):
        obj = work / f"{cpp.stem}.o"
        cmd = [*compiler, *common, "-c", str(cpp), "-o", str(obj)]
        print(f"Compiling {cpp.name}", flush=True)
        run(cmd)
        commands.append(cmd)
        objects.append(obj)
    extension = work / "resorting_pip/hipars" / ("resorting_cpp" + sysconfig.get_config_var("EXT_SUFFIX"))
    run([*compiler, *link, *objects, "-o", extension])
    # Local installation only: don't distribute platform-specific binaries as a pure-Python wheel.
    run([sys.executable, "-m", "pip", "install", "--no-build-isolation", "--no-deps", work / "resorting_pip"],
        env={**os.environ, "PIP_CACHE_DIR": str(ROOT / ".cache/pip"), "PIP_DISABLE_PIP_VERSION_CHECK": "1"})
    # A successful link is not sufficient: an older OpenMP runtime can lack
    # symbols emitted by this compiler. Check loading before declaring success.
    run([sys.executable, "-c", "from hipars.Sorting import Sorting; Sorting()"])
    manifest = {
        "upstream": lock, "patches": [patch], "python": sys.version,
        "numpy": __import__("numpy").__version__, "platform": platform.platform(),
        "machine": platform.machine(), "compiler": subprocess.check_output([*compiler, "--version"], text=True),
        "compile_flags": common, "link_flags": link,
        "openmp": openmp,
        "extension_sha256": hashlib.sha256(extension.read_bytes()).hexdigest(),
        "threads": "Upstream NUM_THREADS=8 (sortParallel sets this internally)",
    }
    (build / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    print("HiPARS installed; original checkout unchanged.")


if __name__ == "__main__":
    main()
