"""Compare related author HLS and CPU-opt code on the archived author inputs.

The HLS source identifies DAC 2026 / arXiv:2604.00816, not the earlier
catalog paper arXiv:2603.03149. This is functional C++ simulation only.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time

os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_case(directory):
    fields = {}
    for line in (directory/'restoutput.txt').read_text().splitlines():
        if ':' in line:
            key, value = line.split(':', 1)
            if key in fields:
                raise ValueError(f'duplicate field: {key}')
            fields[key] = value.strip()
    if [int(fields[k]) for k in ['projShape0', 'projShape1', 'psfSupersample', 'imageProjectSize']] != [31,31,1,1]:
        raise ValueError('source supports one 31 by 31 projector only')
    positions = np.array([[float(v) for v in pair.split('|')] for pair in fields['atomLocations'].strip('|').split('||')])
    projector = np.fromstring(fields['imageProjs_local'].strip('|'), sep='|').reshape(31,31)
    sums = np.fromstring(fields['imageProjs'].strip('|'), sep='|')
    if sums.size != 1:
        raise ValueError('expected one projector sum')
    lines = (directory/'fullImage_output.txt').read_text().splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith('fullImage:'))
    image = np.array([np.fromstring(line.strip().strip('|'),sep='|') for line in lines[start+1:] if line.strip()])
    if image.shape != (int(fields['fullImage_row']),int(fields['fullImage_col'])) or positions.shape != (int(fields['atomLocationSize']),2):
        raise ValueError('archive dimensions do not match data')
    if not all(np.isfinite(x).all() for x in (image,positions,projector,sums)):
        raise ValueError('nonfinite input')
    return image, positions, projector, sums[0]


def rounded(positions):
    # C++ std::round ties away from zero (np.rint uses ties-to-even).
    return np.copysign(np.floor(np.abs(positions)+.5),positions).astype(int)


def write_input(path, image, positions, projector, fullsum):
    if image.ndim!=2 or min(image.shape)<31 or max(image.shape)>1024 or not 1<=len(positions)<=2000:
        raise ValueError('unsupported shape')
    pos32 = positions.astype(np.float32)
    if not np.array_equal(rounded(positions),rounded(pos32)):
        raise ValueError('float32 changes the selected pixel')
    if np.any(rounded(pos32)<15) or np.any(rounded(pos32)+15 >= np.asarray(image.shape)):
        raise ValueError('window extends past image')
    with path.open('wb') as out:
        np.asarray([len(positions),*image.shape],dtype='<i4').tofile(out)
        for data in (pos32,projector,np.array([fullsum]),image):
            np.asarray(data,dtype='<f4').tofile(out)


def cpu_scores(core,image,positions,projector):
    model = core.ImageAnalysisProjection(np.ascontiguousarray(projector),positions.tolist())
    if model.setProjectorsFromArray(np.ascontiguousarray(projector)) != 0:
        raise ValueError('CPU projector rejected')
    return np.array(model.reconstruct(np.ascontiguousarray(image)))


def difference(actual, expected):
    delta = actual-expected
    return dict(max_abs=float(np.max(np.abs(delta))),rmse=float(np.sqrt(np.mean(delta**2))),
                relative_l2=float(np.linalg.norm(delta)/max(np.linalg.norm(expected),1e-300)))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--ap-types',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    source,ap,out=(x.resolve() for x in (args.source,args.ap_types,args.output))
    build=ROOT/'.build/projection'
    manifest=json.loads((build/'manifest.json').read_text())
    extension=next(build.glob('neutral_atom_image_analysis_cpp*.so'))
    if sha(extension)!=manifest['extension_sha256']:
        raise ValueError('CPU extension changed since build')
    sys.path.insert(0,str(build))
    import neutral_atom_image_analysis_cpp as core
    out.mkdir(parents=True,exist_ok=False)
    git=lambda path:subprocess.check_output(['git','-C',str(path),'rev-parse','HEAD'],text=True).strip()
    wrappers=ROOT.parent/'rearrangement/scripts/atomflow_cpu'
    host=Path(__file__).with_name('hls_projection_host.cpp')
    cmd=['c++','-std=c++14','-O1','-ffp-contract=off','-Wno-unknown-pragmas',
         '-I'+str(wrappers),'-I'+str(ap/'include'),'-I'+str(source/'Image_analysis/src')]
    if platform.system()=='Darwin':
        sdk=subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip()
        cmd+=['-isysroot',sdk,'-isystem',str(Path(sdk)/'usr/include/c++/v1'),
              '-D__AP_INT_SPECIAL_H__','-D__AP_FIXED_SPECIAL_H__']
    cmd += [str(host),str(source/'Image_analysis/src/image_analysis.cpp'),'-o',str(out/'host')]
    run=dict(command=[sys.executable,*sys.argv],compile_command=cmd,status='running',
             scope='related author HLS functional simulation vs author CPU-opt, same archived inputs',
             source_commit=git(source),ap_types_commit=git(ap),cpu_build=manifest,
             host_sha256=sha(host),runner_sha256=sha(Path(__file__)),
             source_sha256={f:sha(source/'Image_analysis/src'/f) for f in ['image_analysis.cpp','image_analysis.hpp']},
             platform=platform.platform(),paper_reproduced=False)
    (out/'run.json').write_text(json.dumps(run,indent=2)+'\n')
    start=time.perf_counter()
    with (out/'compile.log').open('w') as log:
        subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
    run['compile_seconds']=time.perf_counter()-start
    records=[]
    for rest in sorted((source/'Image_analysis/test_cases').glob('**/restoutput.txt')):
        case=rest.parent
        label=str(case.relative_to(source/'Image_analysis/test_cases')).replace('/','-')
        dest=out/label;dest.mkdir()
        image,positions,proj,total=read_case(case)
        write_input(dest/'input.bin',image,positions,proj,total)
        start=time.perf_counter()
        subprocess.run([str(out/'host'),str(dest/'input.bin'),str(dest/'hls.bin')],check=True)
        elapsed=time.perf_counter()-start
        hls=np.fromfile(dest/'hls.bin',dtype='<f4').astype(float)
        cpu=cpu_scores(core,image,positions,proj)
        # CPU recomputes the sum, while the HLS archive also supplies a rounded sum.
        # Keep the unaltered CPU result, then separately isolate this input effect.
        cpu_rescaled=cpu*float(np.float32(total))/proj.sum()
        np.savez_compressed(dest/'scores.npz',hls=hls,cpu=cpu,cpu_archive_sum=cpu_rescaled,positions=positions)
        if hls.shape!=cpu.shape or not np.isfinite(hls).all():
            raise ValueError('invalid emission output')
        rec=dict(case=label,sites=len(positions),image_shape=list(image.shape),
                 input_sha256={f.name:sha(f) for f in [rest,case/'fullImage_output.txt']},
                 projector_sum_archive=float(total),projector_sum_float64=float(proj.sum()),
                 hls_vs_cpu=difference(hls,cpu),hls_vs_cpu_archive_sum=difference(hls,cpu_rescaled),
                 functional_host_seconds=elapsed)
        # Loose enough for float32 reduction, strict enough to catch a wrong image stride.
        rec['numerical_agreement']=bool(np.allclose(hls,cpu,rtol=1e-5,atol=1e-4))
        records.append(rec)
        print(json.dumps(rec),flush=True)
    metrics=dict(records=records,total_sites=sum(x['sites'] for x in records),
                 all_agree=all(x['numerical_agreement'] for x in records),
                 tolerance=dict(rtol=1e-5,atol=1e-4),paper_reproduced=False,
                 limitations=['related DAC 2026 source, exact DATE 2026 source not established',
                  'archived projector/image/positions; no occupancy truth or calibrated threshold',
                  'functional CPU wall time includes packing/IO and is not FPGA latency',
                  'one archived frame per case, not the paper 50 timing trials',
                  'fixed 31x31 projector and one phase, interior sites only'])
    (out/'metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')
    run.update(status='passed' if metrics['all_agree'] else 'failed',exit_code=0 if metrics['all_agree'] else 1)
    (out/'run.json').write_text(json.dumps(run,indent=2)+'\n')
    raise SystemExit(run['exit_code'])


if __name__=='__main__':
    main()
