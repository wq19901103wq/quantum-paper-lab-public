"""Complete one fixed-seed row of the Sanders v1 QKeras comparison."""
import argparse
import hashlib
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from snap_student import SEED
from snap_student_qat import run


def train(folder, seed, output):
    """Use the existing training routine, skipping the nine archived cells."""
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        source = folder / 'distilled.npz'
        shutil.copyfile(source, work / 'distilled.npz')
        print('distilled.npz', hashlib.sha256(source.read_bytes()).hexdigest(), flush=True)
        for bits in range(1, 9):
            if bits == 4 or seed == SEED + bits:
                continue
            name = f'seed-{seed}-bits-{bits}'
            paths = [output / (name + suffix) for suffix in ('.npz', '.json')]
            if any(p.exists() for p in paths):
                raise FileExistsError(name)
            # The older runner sets its seed to SEED + bits + repeat.
            offset = seed - SEED - bits
            run(work, bits, repeat=offset)
            for path in paths:
                shutil.copyfile(work / f'bits-{bits}-repeat{offset}{path.suffix}', path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', type=Path, required=True, help='folder with distilled.npz')
    parser.add_argument('--seed', type=int, required=True, choices=range(SEED+4, SEED+9))
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    train(args.folder, args.seed, args.output)
