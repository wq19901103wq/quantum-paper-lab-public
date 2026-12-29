"""Post-hoc seed sensitivity at the d=10, epsilon=.045 reversal."""

from pathlib import Path
from sim import trial, Decoder
import json
import sys
import subprocess


def repeat(root, folder, python, offset):
    other = folder / f"repeat{offset}"
    (other / "fits").mkdir(parents=True, exist_ok=True)
    lib = other / "decode.so"
    if lib.is_symlink():
        assert lib.resolve() == (folder / "decode.so").resolve()
    else:
        lib.symlink_to((folder / "decode.so").resolve())
    subprocess.run(
        [
            python,
            Path(__file__).with_name("train.py"),
            root,
            other / "fits",
            "d10",
            "18",
            "--offset",
            str(offset),
        ],
        check=True,
    )
    result = trial(Decoder(root, other, "d10", "NOBP4"), "d10", "NOBP4", 0.045, 1000000)
    result["training_seed"] = 291018 + offset
    tmp = other / "result.tmp"
    tmp.write_text(json.dumps(result))
    tmp.replace(other / "result.json")
    print(result)


if __name__ == "__main__":
    repeat(sys.argv[1], Path(sys.argv[2]), sys.argv[3], int(sys.argv[4]))
