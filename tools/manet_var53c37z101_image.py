"""z101 image changes only the native plugin and its client on z66."""
from pathlib import Path
import runpy,types,struct

tools=Path(__file__).resolve().parent
prev=runpy.run_path(str(tools/'manet_var53c37z66_image.py'))
base,root,mk,apfs,files,lib,size=(prev[k] for k in ('base','root','mk','apfs','files','lib','size'))
client=runpy.run_path(str(tools/'manet-z101-user.py'))
parts=client['stage']
source=prev['folder']/'system.apfs'
source_hash='ef806d36c1d5f426b499b690aa14dabc934f439410fcd3fdaef89f563fecfd84'
folder=root/'tmp/var53c37z101'
partial=folder/'building.apfs'
fork=parts/'NativeAdrenoMetal.rsrc'
plugin=prev['prev']['plugin']
pins=dict(prev['pins'])
pins[plugin]=('NativeAdrenoMetal',8,client['native_pin'])
pins[lib]=('libhakios26.dylib',6,client['library_pin'])

def checked_inputs():
    expected=prev['checked_inputs']()
    check=base['layout']['checked_inputs']
    check.__globals__.update(PARTS=parts,PINS={key:pins[key] for key in (lib,plugin,prev['exe'])})
    expected.update(check())
    if len(expected[plugin])!=client['native_bytes']:
        raise ValueError('prewarm length')
    return expected

class SystemVolume(base['common']['Snapshot']):
    def collect(self):
        self.collect_existing()
        nodes={n.oid:n for n,_ in self.items}
        app=nodes[self.src.lookup('/'+lib)[0]]
        native=nodes[self.src.lookup('/'+plugin)[0]]
        app.size=len(self.inputs[lib])
        self.data[app.oid]=('file',str(client['library']),app.size)
        native.size=len(self.inputs[plugin])
        stream=self.decmpfs[native.oid][1]
        header=struct.pack('<IIQ',mk.DECMPFS_MAGIC,mk.DECMPFS_ZLIB_RSRC,native.size)
        self.decmpfs[native.oid]=(header,stream)
        self.data[stream]=('file',str(fork),fork.stat().st_size)

class Pack(prev['Pack']):
    def open(self,path,mode):
        if path == partial and mode == 'wb':
            return self
        if mode == 'rb' and Path(path) in (client['library'],fork):
            return open(path, mode)
        raise ValueError(path)

    def __enter__(self):
        self.f = partial.open('xb',buffering=16<<20)
        return self


def build():
    if folder.exists() or source.stat().st_size != size:
        raise ValueError('keep previous image')
    expected = checked_inputs()
    inventory = runpy.run_path(str(tools/'check-var49y.py'))['inventory']
    want = inventory(source)
    for k in (lib,plugin):
        want[k]=want[k][:3]+(len(expected[k]),)
    compressed=mk.zlib_rsrc(expected[plugin])
    if not fork.exists():
        with fork.open('xb') as f:f.write(compressed)
    if fork.read_bytes()!=compressed:raise ValueError('unexpected fork')
    folder.mkdir()
    archive = apfs.Container(str(source))
    try:
        with source.open('rb',buffering=16<<20) as src:
            spool,sink = prev['prev']['Sequential'](src),Pack()
            v = SystemVolume(0,'system',mk.Node('',0),True,1794542400000000000,spool,['hakios'])
            v.src = apfs.pick_volume(archive,None)
            v.inputs = expected
            image = mk.Container([v],0,'system.apfs')
            v.collect()
            image.block_count = size//mk.BS
            free = image.block_count-image._layout(image.block_count)
            if free <= 0:
                raise ValueError('RAM2c overflow')
            print('free blocks',free,flush=True)
            write = mk.Container.write
            pack = types.FunctionType(write.__code__,dict(write.__globals__,open=sink.open))
            pack(image,partial)
            spool.seek(size)
            if spool.digest.hexdigest() != source_hash or sink.offset != size:
                raise ValueError('invalid source or incomplete build')
    finally:
        archive.close()
    if partial.stat().st_size != size or inventory(partial) != want or files(partial,expected) != expected:
        raise ValueError('z101 APFS readback failed')
    digest = sink.digest.hexdigest()
    partial.rename(folder/'system.apfs')
    with (folder/'verified.sha256').open('x') as f:
        f.write(digest+'\n')
    print('z101 readback',len(want),'entries, packed sha256',digest,flush=True)


if __name__ == '__main__':
    build()
