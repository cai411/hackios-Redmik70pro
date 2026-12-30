"""Add an isolated, non-enumerated NativeMetal bundle to the pinned z8 snapshot."""
import hashlib
from pathlib import Path
import runpy
import stat
import struct
import tempfile

common = runpy.run_path(str(Path(__file__).with_name('restore-commcenter.py')))
builder, mk, apfs, ROOT = (common[k] for k in ('builder','mk','apfs','root'))
BASE = ROOT/'tmp/var53c37z8/system.apfs'
BASE_HASH = '2c7df74a299e0084dfdc5f103e6d1348a1aede1c2a63bfe7b80d0935d34602bc'
OUT = ROOT/'tmp/var53c37z9'
PARTS = ROOT/'out/z9-parts'
LIB = builder['LIB']
BACKUP = LIB+'.var46probe.bak'
BUNDLE = 'hakios/NativeAdrenoMetal.bundle'
PLUGIN = BUNDLE+'/NativeAdrenoMetal'
MARKER = 'hakios/NativeAdrenoMetal.publish'
SIZE = 4675903488
PINS = {
    LIB: ('libhakios26.dylib', 6, '3b4ec203acd09dbecdb7d3b0bb3ed5cdf23f58f2aa762dccff8d1d9940ce44dc'),
    PLUGIN: ('NativeAdrenoMetal-slim', 8, '5753f6c0ad30899e0eddcdaeaba3015225432e6d7d35581ae939ed1b46ba33b0')
}


def checked_inputs():
    result = {MARKER:b'z9\n'}
    check = runpy.run_path(str(ROOT/'tools/test_tramp_signature.py'))['checked_pages']
    for name,(file,kind,digest) in PINS.items():
        data = (PARTS/file).read_bytes()
        if (struct.unpack_from('<4I',data)!=(0xfeedfacf,0x100000c,0x80000002,kind)
                or hashlib.sha256(data).hexdigest()!=digest):
            raise ValueError('Unexpected arm64e binary '+file)
        print(name, len(data), check(data), 'signed pages', flush=True)
        result[name]=data
    return result


class DiscoveryVolume(common['Snapshot']):
    def collect(self):
        self.collect_existing()
        if self.src.lookup('/'+BUNDLE) or self.src.lookup('/'+MARKER):
            raise ValueError('Unexpected preinstalled plugin')
        nodes={n.oid:n for n,_ in self.items}
        def existing(key):
            node=nodes[self.src.lookup('/'+key)[0]]
            if node.oid not in self.data or not stat.S_ISREG(node.mode):
                raise ValueError('Expected a plain file '+key)
            return node
        def add(key,mode,parent):
            node=mk.Node(key.rsplit('/',1)[1],mode)
            node.oid=self.new_oid()
            self.items.append((node,parent))
            return node
        def store(node,key,compress=False):
            data=self.inputs[key]
            node.size=len(data)
            stream=node.oid
            if compress:
                self.data.pop(stream,None)
                stream=self.new_oid()
                self.decmpfs[node.oid]=(struct.pack('<IIQ',mk.DECMPFS_MAGIC,mk.DECMPFS_ZLIB_RSRC,node.size),stream)
                data=mk.zlib_rsrc(data)
            path=self.temp/str(stream)
            path.write_bytes(data)
            self.data[stream]=('file',str(path),len(data))
        store(existing(LIB),LIB)
        # Repack only the unused backup; loaded libraries retain their storage format.
        store(existing(BACKUP),BACKUP,True)
        parent=self.src.lookup('/hakios')[0]
        bundle=add(BUNDLE,stat.S_IFDIR|0o755,parent)
        store(add(PLUGIN,stat.S_IFREG|0o755,bundle.oid),PLUGIN,True)
        store(add(MARKER,stat.S_IFREG|0o644,parent),MARKER)


def build():
    inputs=checked_inputs()
    OUT.mkdir(exist_ok=True)
    partial=OUT/'building.apfs'
    target=OUT/'system.apfs'
    if any(p.exists() for p in (partial,target,OUT/'verified.sha256')):
        raise FileExistsError('Keep previous z9 build')
    with tempfile.TemporaryDirectory(dir=ROOT/'dist') as folder:
        temp=Path(folder)
        source=temp/'z8.apfs'
        sha=hashlib.sha256()
        with BASE.open('rb') as src,source.open('xb') as dst:
            while part:=src.read(4<<20):
                sha.update(part)
                dst.write(part)
        if sha.hexdigest()!=BASE_HASH or source.stat().st_size!=SIZE:
            raise ValueError('Wrong base')
        print('Pinned z8 snapshot OK',flush=True)
        files=builder['image_files']
        inputs.update(files(source,[BACKUP,common['program']]+[builder[k] for k in ('CACHE','TRAMP','SURF','SKEL','INFO')]))
        archive=apfs.Container(str(source))
        try:
            with source.open('rb') as spool:
                v=DiscoveryVolume(0,'system',mk.Node('',0),True,1794542400000000000,spool,['hakios'])
                v.src=apfs.pick_volume(archive,None)
                v.inputs,v.temp=inputs,temp
                c=mk.Container([v],0,target.name)
                v.collect()
                c.block_count=SIZE//mk.BS
                used=c._layout(c.block_count)
                print('RAM2c blocks', c.block_count, 'free',c.block_count-used,flush=True)
                if used>=c.block_count:
                    raise ValueError('APFS does not fit RAM2c')
                c.write(str(partial))
        finally:
            archive.close()
        if partial.stat().st_size!=SIZE or files(partial,inputs)!=inputs:
            raise ValueError('Image readback mismatch')
        inventory=runpy.run_path(str(ROOT/'tools/check-var49y.py'))['inventory']
        old=inventory(source)
        old[LIB]=old[LIB][:3]+(len(inputs[LIB]),)
        old[BUNDLE]=(stat.S_IFDIR|0o755,0,0,0)
        old[PLUGIN]=(stat.S_IFREG|0o755,0,0,len(inputs[PLUGIN]))
        old[MARKER]=(stat.S_IFREG|0o644,0,0,len(inputs[MARKER]))
        current=inventory(partial)
        if old!=current:
            raise ValueError([k for k in old.keys()|current.keys() if old.get(k)!=current.get(k)][:10])
        print('Inventory and readback verified',len(current),flush=True)
    with partial.open('rb') as data:
        digest=hashlib.file_digest(data,'sha256').hexdigest()
    partial.rename(target)
    with (OUT/'verified.sha256').open('x') as record:
        record.write(digest+'\n')
    print(target,digest,flush=True)


if __name__=='__main__':
    build()
