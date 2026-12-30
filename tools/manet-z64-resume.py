"""Replay z64's deterministic layout, verify the written prefix, then finish a zero tail."""
import hashlib
import os
import runpy
import stat
import types
from pathlib import Path

g = runpy.run_path(str(Path(__file__).with_name('manet_var53c37z64_image.py')))
mk, apfs, files, source, folder = (g[k] for k in ('mk', 'apfs', 'files', 'source', 'folder'))
size = g['base']['layout']['SIZE']
partial = folder / 'building.apfs'
final = folder / 'system.apfs'
record = folder / 'verified.sha256'
chunk = 16 << 20


class Sequential:
    """Consume the complete pinned source, hashing even skipped bytes."""
    def __init__(self, f):
        self.f = f
        self.digest = hashlib.sha256()

    def seek(self, offset):
        left = offset - self.f.tell()
        if left < 0:
            raise ValueError('nonmonotonic source extents')
        while left:
            left -= len(self.read(min(left, chunk)))

    def read(self, count):
        data = self.f.read(count)
        if len(data) != count:
            raise ValueError('short source')
        self.digest.update(data)
        return data


class Readback:
    """A file-like sink for mkapfs. Never open an output in truncate mode."""
    def __init__(self, f):
        self.f = f
        self.data = bytearray()
        self.at = 0
        self.digest = hashlib.sha256()
        self.resumed = None

    def open(self, path, mode):
        if path == partial and mode == 'wb':
            return self
        if mode == 'rb' and Path(path) == g['client']['library']:
            return open(path, mode)
        raise ValueError((path, mode))

    def __enter__(self):
        return self

    def __exit__(self, kind, *args):
        if not kind:
            self.seek(size)
            self.flush()

    def truncate(self, length):
        if length != size:
            raise ValueError('unexpected container size')

    def seek(self, offset):
        gap = offset - self.at - len(self.data)
        if gap < 0 or offset > size:
            raise ValueError('unexpected layout')
        self.write(bytes(gap))

    def write(self, data):
        view = memoryview(data)
        while view:
            n = min(len(view), chunk - len(self.data))
            self.data.extend(view[:n])
            view = view[n:]
            if len(self.data) == chunk:
                self.flush()
        return len(data)

    def flush(self):
        n = len(self.data)
        if not n:
            return
        old = self.f.read(n)
        if len(old) != n:
            raise ValueError('short read')
        if old != self.data:
            start = len(old.rstrip(b'\0'))
            if old[:start] != self.data[:start] or start == n:
                raise ValueError(f'nonzero mismatch at block group {self.at}')
            if self.resumed is None:
                self.resumed = self.at + start
                print('resuming zero tail at', self.resumed, flush=True)
            self.f.seek(self.at + start)
            self.f.write(self.data[start:])
            self.f.flush()
            os.fsync(self.f.fileno())
            self.f.seek(self.at)
            old = self.f.read(n)
            if old != self.data:
                raise ValueError('repaired extent failed readback')
        self.digest.update(old)
        self.at += n
        self.data.clear()
        if self.at % (512 << 20) == 0 or self.at == size:
            print('compared', self.at, '/', size, flush=True)


def finish():
    if (final.exists() or record.exists() or partial.is_symlink() or partial.stat().st_nlink != 1
            or partial.stat().st_size != size or source.stat().st_size != size):
        raise ValueError('need an isolated interrupted z64')
    expected = g['checked_inputs']()
    lib, skel, seed, user, qc = (g[k] for k in ('lib', 'skel', 'seed', 'user', 'qc'))
    before = files(source, [user, qc, *g['pins']])
    if (hashlib.sha256(before[qc]).hexdigest() != g['qc_hash']
            or any(before[k] != expected[k] for k in g['pins'] if k != lib)
            or hashlib.sha256(before[lib]).hexdigest() != g['prior']['pins'][lib][2]):
        raise ValueError('wrong z61 inputs')
    inventory = runpy.run_path(str(g['tools'] / 'check-var49y.py'))['inventory']
    want = inventory(source)
    for k in (lib, skel):
        want[k] = want[k][:3] + (len(expected[k]),)
    want[seed] = (stat.S_IFREG | 0o644, 0, 0, len(expected[seed]))
    archive = apfs.Container(str(source))
    try:
        with source.open('rb', buffering=chunk) as src, partial.open('r+b') as dst:
            spool, sink = Sequential(src), Readback(dst)
            volume = g['Volume'](0, 'system', mk.Node('', 0), True, 1794542400000000000, spool, ['hakios'])
            volume.src = apfs.pick_volume(archive, None)
            volume.inputs = expected
            image = mk.Container([volume], 0, 'system.apfs')
            volume.collect()
            image.block_count = size // mk.BS
            if image.block_count - image._layout(image.block_count) != 274:
                raise ValueError('unexpected z64 layout')
            # Use the unchanged packer's byte stream in isolation with a comparing output.
            write = mk.Container.write
            compare = types.FunctionType(write.__code__, dict(write.__globals__, open=sink.open))
            compare(image, partial)
            spool.seek(size)
            if spool.digest.hexdigest() != g['source_hash'] or sink.at != size:
                raise ValueError('unexpected source or incomplete replay')
    finally:
        archive.close()
    expected.update({user: before[user], qc: before[qc]})
    if inventory(partial) != want or files(partial, expected) != expected:
        raise ValueError('APFS inventory or data mismatch')
    digest = sink.digest.hexdigest()
    partial.rename(final)
    with record.open('x') as f:
        f.write(digest + '\n')
    print('z64 verified entries', len(want), 'sha256', digest, flush=True)


if __name__ == '__main__':
    finish()
