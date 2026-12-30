"""Offline QuartzCore coverage under the translator's runtime-floor profile."""
from pathlib import Path
import os,runpy,subprocess as sp,hashlib,struct,sys
root=Path(__file__).resolve().parents[1]
work=root/'out/z19-qc'
base=root/'out/z18-bridge'
rust=root/'out/z9-parts/rust-gnu/bin'
work.mkdir(exist_ok=True)
def put(p,data):
    if not p.exists():
        with p.open('xb') as f:f.write(data)
    if p.read_bytes()!=data:raise ValueError(p)
key='System/Library/Frameworks/QuartzCore.framework/default.metallib'
files=runpy.run_path(str(root/'tools/container-image.py'))['image_files']
blob=files(root/'tmp/var53c37z18/system.apfs',[key])[key]
if hashlib.sha256(blob).hexdigest()!='342e3ee16a83e7b04837dcdadf4a786020711e3179afcf0ca50a461e7331218b':
    raise ValueError('QuartzCore version')
cpu,sub,off,size=struct.unpack_from('>4I',blob,8)
if (cpu,sub,off,size)!=(0x1000017,13,48,2711492) or blob[off:off+4]!=b'MTLB':raise ValueError('AIR64')
put(work/'QuartzCore.air64.metallib',blob[off:off+size])
put(work/'Cargo.toml',b'''[package]
name="qc19"
version="0.1.0"
edition="2021"
[workspace]
[[bin]]
name="qc19"
path="../../tools/manet-z19-qc.rs"
[dependencies]
metal2vulkan={path="../z18-bridge/metal2vulkan/crates/metal2vulkan"}
[profile.dev]
debug=0
''')
env=dict(os.environ,CARGO_HOME=str(base/'cargo-home'),RUSTC=str(rust/'rustc.exe'),
         PATH=str(rust)+os.pathsep+os.environ['PATH'],TEMP=str(work),TMP=str(work),TMPDIR=str(work),
         CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER='clang.exe',
         CARGO_TARGET_X86_64_PC_WINDOWS_GNU_RUSTFLAGS='-C link-arg=-fuse-ld=lld')
profile=base/'metal2vulkan/crates/metal2vulkan-validation/profiles/runtime-floor.json'
print('QuartzCore AIR64',size,'offline profile',profile.name,flush=True)
sp.run([rust/'cargo.exe','run','--offline','-j2','--',profile,*sys.argv[1:]],env=env,cwd=work,check=True)
