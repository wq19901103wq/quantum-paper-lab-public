"""Extract paired stabilizer observations from public Pauli+ d=3 shard prefixes."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np


def extract(directory, output):
    with output.open('wb') as raw, gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as dst:
        for split, count in [('train', 4096), ('eval', 1024), ('test', 2048)]:
            path = directory/f'd3-{split}-{count}.npz'
            manifest = json.loads(path.with_suffix('.json').read_text())
            if (manifest['shard'] != 0 or manifest['split'] != split or
                    hashlib.sha256(path.read_bytes()).hexdigest() != manifest['npz_sha256']):
                raise ValueError(split)
            with np.load(path, allow_pickle=False) as data:
                a, b = (data['stabilizer_measurements'+suffix] for suffix in ('', '_leakage'))
            if a.shape != (count, 26, 8) or a.shape != b.shape:
                raise ValueError(a.shape)
            a, b = a[:, :25, :].reshape(-1), b[:, :25, :].reshape(-1)
            idx = np.flatnonzero((a >= .1) & (a <= .9))
            meta = dict(split=split, total=a.size, n=len(idx), source=manifest['source_url'],
                        payload_sha256=manifest['record_payloads_sha256'])
            dst.write((json.dumps(meta)+'\n').encode())
            pairs = np.empty(len(idx), dtype=[('index', '<u4'), ('post1', '<f4'), ('post2', '<f4')])
            pairs['index'], pairs['post1'], pairs['post2'] = idx, a[idx], b[idx]
            dst.write(pairs.tobytes())
            print(split, len(idx), int((b[idx] <= 0).sum()))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory', type=Path)
    p.add_argument('output', type=Path)
    args = p.parse_args()
    extract(args.directory, args.output)
