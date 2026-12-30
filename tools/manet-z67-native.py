"""Build the upstream encoder and batch processor in an isolated E: directory."""
from pathlib import Path
import hashlib
import os
import runpy
import subprocess as sp
import tarfile

tools = Path(__file__).resolve().parent
root = tools.parent
cfg = runpy.run_path(str(tools / 'manet-var53c37z9-rust.py'))
nm, old = cfg['NM'], cfg['OUT']
stage = root / 'out/z67-native'
src = stage / 'src'
rev = '13fdbead63070f54d7f0a95dfbbac80874fc1c81'


def prepare():
    git = ['git', '-c', 'safe.directory='+nm.as_posix(), '-C', nm]
    if sp.check_output(git+['rev-parse','HEAD'], text=True).strip()!=rev:
        raise ValueError('Unexpected upstream revision')
    if not src.exists():
        stage.mkdir(exist_ok=True)
        with sp.Popen(git+['archive',rev], stdout=sp.PIPE) as p:
            with tarfile.open(fileobj=p.stdout, mode='r|') as tf:
                tf.extractall(stage/'extract', filter='data')
            if p.wait():
                raise ValueError('Incomplete upstream checkout')
        (stage/'extract').rename(src)
    # Only append a separate display service. Do not interpose on any method
    # of the render encoder, or on command buffer commit or fence retirement.
    for rel, suffix in (
        ('rust/backend-xnu-adreno/src/lib.rs','manet-z16-backend.rs'),
        ('rust/native-metal-v2-ffi/src/lib.rs','manet-z16-ffi.rs'),
        ('objc/NativeAdrenoMetalV2/NativeAdrenoMetalV2.mm','manet-z67-present.inc'),
        ('rust/metal-plan/src/batch_builder.rs',None)):
        path = src/rel
        blob = sp.check_output(git+['show',rev+':'+rel])
        original = (nm/rel).read_bytes()
        if original.replace(b'\r\n',b'\n')!=blob.replace(b'\r\n',b'\n'):
            raise ValueError('Unexpected local changes in '+rel)
        appended = original + (b'\n'+(tools/suffix).read_bytes() if suffix else b'')
        if path.read_bytes() not in (original,appended):
            raise ValueError('Unexpected source '+rel)
        if appended!=path.read_bytes():
            path.write_bytes(appended)
        print(rel,hashlib.sha256(appended).hexdigest(), flush=True)
    (stage/'symbols').write_bytes((old/'z9.exports').read_bytes().rstrip()+b'\n_manet_z16_present\n')


def build():
    rustbin = cfg['RUST']/'bin'
    env = dict(os.environ, RUSTC_BOOTSTRAP='1', CARGO_HOME=str(old/'cargo-home'),
        RUSTC=str(rustbin/'rustc.exe'), CARGO_TARGET_DIR=str(stage/'target'),
        SDKROOT=cfg['SDK'], IPHONEOS_DEPLOYMENT_TARGET='27.2',
        CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER='clang.exe',
        CARGO_TARGET_X86_64_PC_WINDOWS_GNU_RUSTFLAGS='-C link-arg=-fuse-ld=lld',
        CARGO_PROFILE_RELEASE_PANIC='abort', CARGO_PROFILE_RELEASE_OPT_LEVEL='z')
    env['PATH'] = str(rustbin)+os.pathsep+env['PATH']
    sp.run([rustbin/'cargo.exe','rustc','--offline','-Zbuild-std=std,panic_abort','--release','--locked',
        '--target',cfg['IOS'],'-p','native-metal-v2-ffi','--lib','--crate-type','staticlib','--',
        '--emit=llvm-bc','-C','lto=fat','-C','embed-bitcode=yes'],cwd=src,env=env,check=True)
    release=stage/'target'/cfg['IOS']/'release'
    lib=(release/'libnative_metal_v2_ffi.a').read_bytes()
    [bc]=[a.with_name(a.stem[3:]+'.bc') for a in release.rglob('libnative_metal_v2_ffi-*.a') if a.read_bytes()==lib]
    sp.run([old/'pac-full.exe',bc,stage/'native.pac.bc'],check=True)
    sp.run(['clang','-target','arm64e-apple-ios27.2','-isysroot',cfg['SDK'],'-Oz','-c',
            stage/'native.pac.bc','-o',stage/'native.pac.o'],check=True)


if __name__=='__main__':
    if (stage/'NativeAdrenoMetal').exists():
        raise FileExistsError(stage)
    prepare()
    build()
