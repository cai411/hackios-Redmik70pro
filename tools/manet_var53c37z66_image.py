"""Expose the z65 backend to Metal's own loader through the stock HakiosMetal slot."""
from pathlib import Path
import hashlib
import plistlib
import runpy
import stat
import types

tools = Path(__file__).resolve().parent
prev = runpy.run_path(str(tools/'manet_var53c37z65_image.py'))
base, root, mk, apfs, files, lib, size = (prev[k] for k in ('base','root','mk','apfs','files','lib','size'))
client = runpy.run_path(str(tools/'manet-z66-user.py'))
parts = client['stage']
source = prev['folder']/'system.apfs'
source_hash = 'b1cefbdbd05fc8d0e7fd4d4746901ec6bdc24dca62b6dd22416e7a5347c14dd0'
folder = root/'tmp/var53c37z66'
partial = folder/'building.apfs'
parent = 'System/Library/Extensions'
bundle = parent+'/HakiosMetal.bundle'
exe = bundle+'/HakiosMetal'
info = bundle+'/Info.plist'
plist = root/'hk/components/metal/plugin/plugin/HakiosMetal.plist'
pins = dict(prev['pins'])
pins[lib] = ('libhakios26.dylib',6,client['library_pin'])
pins[exe] = ('HakiosMetal',8,client['discovery_pin'])


def checked_inputs():
    expected = prev['checked_inputs']()
    check = base['layout']['checked_inputs']
    check.__globals__.update(PARTS=parts,PINS={k:pins[k] for k in (lib,exe)})
    expected.update(check())
    expected[info] = plist.read_bytes()
    values = plistlib.loads(expected[info])
    if (values['CFBundleExecutable'] != 'HakiosMetal' or values['NSPrincipalClass'] != 'HakiosMetalDevice'
            or values['CFBundlePackageType'] != 'BNDL' or values['CFBundleSupportedPlatforms'] != ['iPhoneOS']):
        raise ValueError('wrong plugin metadata')
    if b'_OBJC_CLASS_$_HakiosMetalDevice\0' not in expected[exe]:
        raise ValueError('wrong discovery class')
    if b'_MTLCreateSystemDefaultDevice\0' not in expected[lib]:
        raise ValueError('Metal framework call not linked')
    return expected


class SystemVolume(base['common']['Snapshot']):
    def collect(self):
        self.collect_existing()
        nodes = {n.oid:n for n,_ in self.items}
        app = nodes[self.src.lookup('/'+lib)[0]]
        if app.oid not in self.data or self.src.lookup('/'+bundle):
            raise ValueError('expected z65 layout')
        app.size = len(self.inputs[lib])
        self.data[app.oid] = ('file',str(client['library']),app.size)
        directory = mk.Node('HakiosMetal.bundle',stat.S_IFDIR | 0o755)
        directory.oid = self.new_oid()
        self.items.append((directory,self.src.lookup('/'+parent)[0]))
        for key, file, permissions in ((exe,parts/'HakiosMetal',0o755),(info,plist,0o644)):
            node = mk.Node(key.rsplit('/',1)[1],stat.S_IFREG | permissions)
            node.oid, node.size = self.new_oid(),len(self.inputs[key])
            self.items.append((node,directory.oid))
            self.data[node.oid] = ('file',str(file),node.size)


class Pack(prev['Pack']):
    def open(self,path,mode):
        if path == partial and mode == 'wb':
            return self
        if mode == 'rb' and Path(path) in (client['library'],parts/'HakiosMetal',plist):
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
    want[lib] = want[lib][:3]+(len(expected[lib]),)
    want[bundle] = (stat.S_IFDIR|0o755,0,0,0)
    want[exe] = (stat.S_IFREG|0o755,0,0,len(expected[exe]))
    want[info] = (stat.S_IFREG|0o644,0,0,len(expected[info]))
    folder.mkdir()
    archive = apfs.Container(str(source))
    try:
        with source.open('rb',buffering=16<<20) as src:
            spool,sink = prev['Sequential'](src),Pack()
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
        raise ValueError('z66 APFS readback failed')
    digest = sink.digest.hexdigest()
    partial.rename(folder/'system.apfs')
    with (folder/'verified.sha256').open('x') as f:
        f.write(digest+'\n')
    print('z66 readback',len(want),'entries, packed sha256',digest,flush=True)


if __name__ == '__main__':
    build()
