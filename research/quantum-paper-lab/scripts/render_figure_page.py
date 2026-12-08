"""把回答引用的 PDF 图页渲染成整页 PNG，保留面板、图例与图注。"""
import argparse
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, urldefrag, urlsplit
from urllib.request import Request, urlopen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="所引论文版本的 HTTPS PDF 链接，含 #page=N")
    parser.add_argument("output", type=Path, help="输出 PNG 路径")
    parser.add_argument("--pdf", type=Path, help="已下载的同一版本 PDF；省略时从链接获取")
    args = parser.parse_args()
    url, fragment = urldefrag(args.url)
    pages = parse_qs(fragment).get("page", [])
    if urlsplit(url).scheme != "https" or len(pages) != 1 or not re.fullmatch(r"[1-9][0-9]*", pages[0]):
        parser.error("请提供带单一正整数 #page=N 的 HTTPS PDF 链接")
    if args.output.suffix.lower() != ".png":
        parser.error("输出文件应以 .png 结尾")
    if not shutil.which("pdftoppm"):
        parser.error("渲染图页需要 Poppler 的 pdftoppm 命令")

    try:
        with tempfile.TemporaryDirectory(dir=args.output.parent) as work:
            prefix = Path(work) / "figure"
            pdf = args.pdf
            if pdf is None:
                pdf = Path(work) / "paper.pdf"
                request = Request(url, headers={"User-Agent": "quantum-paper-lab/1.0"})
                with urlopen(request, timeout=45) as response, pdf.open("wb") as out:
                    shutil.copyfileobj(response, out)
            page = pages[0]
            subprocess.run(["pdftoppm", "-f", page, "-l", page, "-r", "180", "-singlefile",
                            "-png", str(pdf.resolve()), str(prefix)], check=True)
            prefix.with_suffix(".png").replace(args.output)
    except (OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"图页渲染失败：{exc}\n")


if __name__ == "__main__":
    main()
