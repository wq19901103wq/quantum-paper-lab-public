"""Run the Zenodo 17209638 solvers in directories containing no reference arrays."""
import argparse
import concurrent.futures
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
import zipfile

DRIVE = "wfnsteady_manybody_angular_2part_emission_pol.py"
MODE = "hex_mb_angular_outputlight_mode2.py"
STATIC = "hex_mb_angular_transform_orbbasis.py"
RING = "hex_mb_angular_transform_overlap_manystates3_1d.py"
DISK = "hex_mb_angular_transform_overlap_manystates2.py"


def jobs():
    for fig, d, v in [("12", .1, 3), ("17", .2, 10), ("18", .3, 10), ("17caption", .2, 3)]:
        for script in [DRIVE, MODE]:
            yield fig, "Figure" + fig.removesuffix("caption"), script, dict(d0=d, Vquad0=v)
    for d in [.1, .2, .3, .4]:
        yield "9_11", "Figures9and11", DRIVE, dict(d0=d)
    yield "10", "Figure10", MODE, {}
    for d in [.1, .2, .3, .4, .5]:
        yield "6", "Figure6", STATIC, dict(d0=d)
    for d, v in [(.1, 3), (.2, 10), (.3, 10), (.4, 10)]:
        yield "7", "Figure7", STATIC, dict(d0=d, Vquad0=v)
    for d in [.1, .2, .3, .4, .5, 1., 1.7]:
        for n in [1, 2, 3]:
            yield "15", "Figure15", RING, dict(d0=d, Npart=n, ComputeOverlaps=n != 1)
    yield "3ring", "Figure3", RING, {}
    yield "3disk2", "Figure3", DISK, dict(mmax=7)
    for fig in [1, 2, 4, 16]:
        yield str(fig), f"Figure{fig}", f"Figure{fig}.py", {}


def execute(work, archive, job):
    fig, folder, script, settings = job
    name = "-".join([fig, Path(script).stem, *(str(value) for value in settings.values())])
    out = work / name
    out.mkdir()
    with zipfile.ZipFile(archive) as z:
        source = z.read(f"clean/{folder}/{script}").decode()
        if fig == "1":
            for image in ["brillouin.png", "flake3.png"]:
                (out / image).write_bytes(z.read(f"clean/Figure1/{image}"))
    for key, value in settings.items():
        source, count = re.subn(rf"^{key}=.*$", f"{key}={value!r}", source, flags=re.M)
        if count != 1:
            raise ValueError((name, key, count))
    (out / script).write_text(source)
    env = dict(os.environ, PYTHONPATH=str(work), MPLBACKEND="Agg", OPENBLAS_NUM_THREADS="1",
               VECLIB_MAXIMUM_THREADS="1", OMP_NUM_THREADS="1", MPLCONFIGDIR=str(work / "mpl"))
    with (out / "run.log").open("w") as log:
        run = subprocess.run([sys.executable, script], cwd=out, env=env, stdout=log, stderr=subprocess.STDOUT)
    print(name, run.returncode, flush=True)
    return run.returncode


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("work", type=Path)
    p.add_argument("--workers", type=int, default=3)
    args = p.parse_args()
    if hashlib.md5(args.archive.read_bytes()).hexdigest() != "0a5dfe6bdb68e6e34d906abbcb8f7694":
        raise ValueError("Expected the authors' v1.1.0 archive")
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(args.archive) as z:
        for name in ["NonHermitianAngularMomentumED", "sympy_wavefunctions", "OrdinaryBosons"]:
            (work / f"{name}.py").write_bytes(z.read(f"clean/{name}.py"))
    with concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
        results = list(pool.map(lambda job: execute(work, args.archive, job), jobs()))
    sys.exit(int(any(results)))
