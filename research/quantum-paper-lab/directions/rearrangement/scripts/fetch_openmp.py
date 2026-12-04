"""Fetch a checksum-pinned x86_64 macOS OpenMP runtime into this project only."""
import hashlib
import io
import json
from pathlib import Path
import platform
import sys
import tarfile
import urllib.request
import zipfile

import zstandard

ROOT = Path(__file__).resolve().parents[1]
URL = "https://api.anaconda.org/download/conda-forge/llvm-openmp/21.1.8/osx-64/llvm-openmp-21.1.8-h472b3d1_0.conda"
SHA256 = "2a41885f44cbc1546ff26369924b981efa37a29d20dc5445b64539ba240739e6"


def main():
    """下载固定 SHA256 的 macOS x86_64 OpenMP 包，仅提取指定普通文件。

    拒绝架构不符与已有目录，不提取任意路径或链接；不写系统依赖目录。"""
    if sys.platform != "darwin" or platform.machine() != "x86_64":
        raise SystemExit("This pinned package is for macOS x86_64 only; use matching system OpenMP on other architectures.")
    prefix = ROOT / ".deps/openmp"
    if prefix.exists():
        raise SystemExit("OpenMP directory already exists; keep it or choose a new build directory.")
    with urllib.request.urlopen(URL, timeout=60) as response:
        archive = response.read()
    if hashlib.sha256(archive).hexdigest() != SHA256:
        raise SystemExit("OpenMP package checksum mismatch")
    # Select regular files explicitly: never extract arbitrary archive paths or symlinks.
    selected = {}
    with zipfile.ZipFile(io.BytesIO(archive)) as package:
        for entry in package.namelist():
            if not entry.endswith(".tar.zst"):
                continue
            with zstandard.ZstdDecompressor().stream_reader(io.BytesIO(package.read(entry))) as stream:
                with tarfile.open(fileobj=stream, mode="r|") as tar:
                    for member in tar:
                        if member.isfile() and member.name in ("include/omp.h", "lib/libomp.dylib", "info/licenses/LICENSE.TXT"):
                            selected[member.name] = tar.extractfile(member).read()
    if "include/omp.h" not in selected or "lib/libomp.dylib" not in selected:
        raise SystemExit("Expected OpenMP headers/library missing from package")
    for relative, content in selected.items():
        path = prefix / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    (prefix / "package.json").write_text(json.dumps({"url": URL, "sha256": SHA256,
        "files": {name: hashlib.sha256(data).hexdigest() for name, data in selected.items()}}, indent=2) + "\n")
    print(prefix)


if __name__ == "__main__":
    main()
