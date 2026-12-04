"""Lossless episode storage for MOT replay; sampling remains in mot.Replay.

SQLite stores one zlib-compressed uint8 episode per row. This changes disk I/O,
not image quantization, replay capacity, or the random sequence. The migration
keeps a byte-identical gzip archive of the original NPY before reclaiming it.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import sqlite3
import zlib

import numpy as np


class CompressedFrames:
    def __init__(self, path, shape):
        self.shape = tuple(shape)
        self.connection = sqlite3.connect(path)
        self.connection.execute("CREATE TABLE IF NOT EXISTS frames (episode INTEGER PRIMARY KEY, data BLOB NOT NULL)")
        self.connection.execute("CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        stored = self.connection.execute("SELECT value FROM metadata WHERE key='shape'").fetchone()
        if stored is None:
            self.connection.execute("INSERT INTO metadata VALUES ('shape', ?)", (json.dumps(self.shape),))
            self.connection.commit()
        elif tuple(json.loads(stored[0])) != self.shape:
            raise ValueError("compressed replay shape changed")

    def __setitem__(self, episode, frames):
        frames = np.asarray(frames, dtype=np.uint8).reshape(self.shape[1:])
        self.connection.execute("INSERT OR REPLACE INTO frames VALUES (?, ?)",
                                (int(episode), zlib.compress(frames.tobytes(), 1)))

    def episodes(self, indices):
        unique, inverse = np.unique(indices, return_inverse=True)
        rows = []
        for episode in unique:
            row = self.connection.execute("SELECT data FROM frames WHERE episode=?", (int(episode),)).fetchone()
            if row is None:
                raise ValueError(f"missing replay episode {episode}")
            rows.append(np.frombuffer(zlib.decompress(row[0]), dtype=np.uint8).reshape(self.shape[1:]))
        return np.stack(rows)[inverse]

    def flush(self):
        self.connection.commit()

    def close(self):
        self.connection.close()


def migrate(path, completed):
    """Explicit, one-time conversion while the learner is stopped."""
    source, destination = path / 'frames.npy', path / 'frames.sqlite'
    archive = path / 'frames-before-compression.npy.gz'
    if destination.exists() or archive.exists():
        raise ValueError('migration outputs already exist; inspect before continuing')
    original = np.load(source, mmap_mode='r')
    store = CompressedFrames(destination, original.shape)
    for episode in range(completed):
        store[episode] = original[episode]
        # Check actual decompression, not just a digest of the input.
        np.testing.assert_array_equal(store.episodes([episode])[0], original[episode])
        if episode % 1000 == 0:
            store.flush()
            print(json.dumps({'converted_episodes': episode}), flush=True)
    store.flush()
    store.close()
    digest = hashlib.sha256()
    with source.open('rb') as inp, gzip.open(archive, 'wb', compresslevel=6) as out:
        while chunk := inp.read(8 * 1024 * 1024):
            digest.update(chunk)
            out.write(chunk)
    restored = hashlib.sha256()
    with gzip.open(archive, 'rb') as inp:
        while chunk := inp.read(8 * 1024 * 1024):
            restored.update(chunk)
    if digest.digest() != restored.digest():
        raise ValueError('archive differs from original; original retained')
    record = {'completed_episodes': completed, 'shape': list(original.shape),
              'dtype': str(original.dtype), 'sha256_original_and_restored': digest.hexdigest(),
              'original_bytes': source.stat().st_size, 'archive_bytes': archive.stat().st_size,
              'sqlite_bytes': destination.stat().st_size,
              'scope': 'Lossless storage conversion only; replay sampling and training budget unchanged.'}
    (path / 'compression.json').write_text(json.dumps(record, indent=2) + '\n')
    del original
    source.unlink()  # Original bytes remain recoverable from the verified gzip.
    print(json.dumps(record), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', type=Path)
    parser.add_argument('--completed', type=int, required=True)
    args = parser.parse_args()
    migrate(args.path, args.completed)
