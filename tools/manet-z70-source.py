"""Build the typed over service against the same Rust roots used by z69."""
from pathlib import Path
import runpy
import shutil
import hashlib

tools=Path(__file__).resolve().parent
previous=runpy.run_path(str(tools/'manet-z67b-native.py'))
original=previous['src']
stage=original.parent.with_name('z70-native')
src=stage/'src'

def stage_rust(dest):
    if dest.resolve() not in [(tools.parent/'out'/name/'src').resolve()
                              for name in ('z70-native','z70-ffi-test')]:
        raise ValueError('expected isolated z70 tree')
    dest.mkdir(exist_ok=True,parents=True)
    for folder in ('rust','schema'):
        shutil.copytree(original/folder,dest/folder,dirs_exist_ok=True)
    for file in ('Cargo.lock','Cargo.toml'):
        shutil.copyfile(original/file,dest/file)
    def append(path,part):
        with path.open('ab') as f:f.write(b'\n'+(tools/part).read_bytes()+b'\n')
        print(path,hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)
    backend=dest/'rust/backend-xnu-adreno/src/lib.rs'
    append(backend,'manet-z70-over.rs')
    ffi=dest/previous['ffi']
    if ffi.read_bytes()!=previous['inputs']()[previous['ffi']]:
        raise ValueError('unexpected z67b device backend')
    s=ffi.read_text(encoding='utf8')
    for key,field in [('struct DeviceInner {','    manet_stream: backend_xnu_adreno::ManetOverStream,'),
                      ('        inner: Mutex::new(DeviceInner {','            manet_stream: Default::default(),')]:
        if s.count(key)!=1: raise ValueError(key)
        s=s.replace(key,key+'\n'+field)
    ffi.write_text(s,encoding='utf8',newline='\n')
    append(ffi,'manet-z70-ffi.rs')

if __name__=='__main__':
    if (stage/'NativeAdrenoMetal').exists():raise FileExistsError(stage)
    stage_rust(src)
    build=previous['parent']['build']
    build.__globals__.update(stage=stage,src=src)
    build()
