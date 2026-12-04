"""展开固定 Zenodo 作者归档并记录源码、数据和权重的 SHA-256。

先下载 DOI 10.5281/zenodo.15685795 的 Zenodo.zip，再传入本脚本。
只取 Python 源码、NPZ、checkpoint 和主 Notebook，不运行归档中的程序。
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_MD5 = "4c45c542b63a9bbcda7f2fbd85577eb8"


def main():
    """确认官方 ZIP 身份后展开需要的文件；默认存入忽略跟踪的上游目录。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    with args.archive.open("rb") as stream:
        actual = hashlib.file_digest(stream, "md5").hexdigest()
    if actual != ARCHIVE_MD5:
        raise ValueError(f"Unexpected archive MD5: {actual}")
    upstream = ROOT / ".upstream/surface-code-15685795/Zenodo/SurfaceCodeData"
    files = {}
    with zipfile.ZipFile(args.archive) as archive:
        for name in archive.namelist():
            path = PurePosixPath(name)
            if not name.startswith("Zenodo/SurfaceCodeData/"):
                continue
            relative = path.relative_to("Zenodo/SurfaceCodeData")
            if ".." in relative.parts or ".ipynb_checkpoints" in relative.parts:
                continue
            if relative.suffix not in (".py", ".npz", ".ckpt", ".ipynb"):
                continue
            content = archive.read(name)
            target = upstream / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
            files[str(relative)] = hashlib.sha256(content).hexdigest()
    manifest = ROOT / "references/zenodo-15685795-sha256.json"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(dict(archive_md5=actual, files=files), indent=2)+"\n")
    print(f"Prepared {len(files)} original files in {upstream}")


if __name__ == "__main__":
    main()
