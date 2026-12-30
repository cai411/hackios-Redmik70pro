"""Native-only diagnostic derived from z64. Keep its managed seed and original volume."""
from pathlib import Path
import hashlib
import runpy
import types

tools = Path(__file__).resolve().parent
prev = runpy.run_path(str(tools/'manet_var53c37z64_image.py'))
base, root, mk, apfs, files = (prev[k] for k in ('base','root','mk','apfs','files'))
source = prev['folder']/'system.apfs'
source_hash = '623d0ddce2b5ff7936ba22fe53a828e82a25bb62b06089011bf85f2c7a57b348'
client = runpy.run_path(str(tools/'manet-z65-user.py'))
parts = client['stage']
folder = root/'tmp/var53c37z65'
plugin, lib, bridge, turnip = base['layout']['PLUGIN'], base['lib'], base['bridge'], base['turnip']
pins = dict(prev['pins'])
del pins[bridge]
pins[lib] = ('libhakios26.dylib', 6, client['library_pin'])
pins[plugin] = ('NativeAdrenoMetal-air', 8, 'a8934b1a84d0a37a483d4f81703e5c50bbb98b18bf19e0b6d8cc706c8e31c294')
partial = folder/'building.apfs'
fork = parts/'NativeAdrenoMetal-air.rsrc'
size = base['layout']['SIZE']
Sequential = runpy.run_path(str(tools/'manet-z64-resume.py'))['Sequential']


def checked_inputs():
    check = base['layout']['checked_inputs']
    check.__globals__.update(PARTS=parts, PINS=pins)
    skel = prev['skel']
    return {**check(), **prev['seed_files'](files(prev['source'], [skel])[skel])}


class NativeVolume(base['common']['Snapshot']):
    def collect(self):
        self.collect_existing()
        nodes = {n.oid:n for n, _ in self.items}
        def node(key):
            return nodes[self.src.lookup('/' + key)[0]]
        # The old Vulkan smoke test is a separate optional executable.
        # Its caller was removed from this variant's post-gesture probe.
        unused = node(bridge)
        self.items = [(n,p) for n,p in self.items if n is not unused]
        del self.data[self.decmpfs.pop(unused.oid)[1]]
        app = node(lib)
        if app.oid not in self.data:
            raise ValueError('wrong library layout')
        app.size = len(self.inputs[lib])
        self.data[app.oid] = ('file', str(client['library']), app.size)
        native = node(plugin)
        native.size = len(self.inputs[plugin])
        if native.size != 13352082:
            raise ValueError('wrong prewarm length')
        stream = self.decmpfs[native.oid][1]
        import struct
        header = struct.pack('<IIQ',mk.DECMPFS_MAGIC,mk.DECMPFS_ZLIB_RSRC,native.size)
        self.decmpfs[native.oid] = (header,stream)
        self.data[stream] = ('file',str(fork),fork.stat().st_size)


class Pack:
    """mkapfs emits extents in order. Hash all bytes including block padding."""
    def __init__(self):
        self.digest = hashlib.sha256()
        self.offset = 0

    def open(self, path, mode):
        if path == partial and mode == 'wb':
            return self
        if mode == 'rb' and Path(path) in (client['library'],fork):
            return open(path, mode)
        raise ValueError('unexpected file')

    def __enter__(self):
        self.f = partial.open('xb', buffering=16<<20)
        return self

    def __exit__(self,kind,*args):
        try:
            if not kind:
                self.seek(size)
        finally:
            self.f.close()

    def truncate(self, length):
        if length != size:
            raise ValueError('unexpected volume size')

    def seek(self, offset):
        if not self.offset <= offset <= size:
            raise ValueError('nonmonotonic extent')
        self.write(bytes(offset - self.offset))

    def write(self, data):
        if self.f.write(data) != len(data):
            raise ValueError('short write')
        self.digest.update(data)
        old = self.offset
        self.offset += len(data)
        if old >> 29 != self.offset >> 29:
            print('packed',self.offset,'/',size,flush=True)
        return len(data)


def build():
    if folder.exists() or source.stat().st_size != size:
        raise ValueError('keep existing build or fix source')
    for key, directory in ((plugin,root/'out/z64-air-offline'),(turnip,prev['parts'])):
        name,_,digest = pins[key]
        data = client['base']['pinned'](directory/name,digest)
        if not (parts/name).exists():
            with (parts/name).open('xb') as f:
                f.write(data)
    expected = checked_inputs()
    old = files(source,[*prev['pins'],prev['user'],prev['qc']])
    for k in prev['pins']:
        if hashlib.sha256(old[k]).hexdigest() != prev['pins'][k][2]:
            raise ValueError('unexpected z64 component')
    compressed = mk.zlib_rsrc(expected[plugin])
    if not fork.exists():
        with fork.open('xb') as f:
            f.write(compressed)
    if fork.read_bytes() != compressed:
        raise ValueError('unexpected resource fork')
    inventory = runpy.run_path(str(tools/'check-var49y.py'))['inventory']
    want = inventory(source)
    del want[bridge]
    for k in (lib,plugin):
        want[k] = want[k][:3]+(len(expected[k]),)
    folder.mkdir()
    archive = apfs.Container(str(source))
    try:
        with source.open('rb', buffering=16<<20) as src:
            spool, sink = Sequential(src), Pack()
            v = NativeVolume(0,'system',mk.Node('',0),True,1794542400000000000,spool,['hakios'])
            v.src = apfs.pick_volume(archive,None)
            v.inputs = expected
            image = mk.Container([v],0,'system.apfs')
            v.collect()
            image.block_count = size//mk.BS
            free = image.block_count - image._layout(image.block_count)
            if free <= 0:
                raise ValueError('RAM2c overflow')
            print('free blocks',free,'native fork',len(compressed),flush=True)
            write = mk.Container.write
            pack = types.FunctionType(write.__code__,dict(write.__globals__,open=sink.open))
            pack(image,partial)
            spool.seek(size)
            if spool.digest.hexdigest() != source_hash or sink.offset != size:
                raise ValueError('invalid source or incomplete build')
    finally:
        archive.close()
    expected.update({k:old[k] for k in (prev['user'],prev['qc'])})
    if partial.stat().st_size != size or inventory(partial) != want or files(partial,expected) != expected:
        raise ValueError('z65 readback failed')
    # container-run independently rehashes the entire disk before accessing USB.
    digest = sink.digest.hexdigest()
    partial.rename(folder/'system.apfs')
    with (folder/'verified.sha256').open('x') as f:
        f.write(digest+'\n')
    print('z65 readback',len(want),'entries, packed sha256',digest,flush=True)


if __name__ == '__main__':
    build()
