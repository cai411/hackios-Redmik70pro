"""Isolated arm64e iOS build of the pinned NativeMetal Rust backend."""
from pathlib import Path
import hashlib
import os
import subprocess as sp
import tarfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'out/z9-parts'
RUST = OUT / 'rust-gnu'
NM = ROOT / 'ref/NativeMetal-z6'
IOS = 'arm64e-apple-ios'
HOST = 'x86_64-pc-windows-gnu'
SDK = 'D:/ios/work/sdk/iPhoneOS27.2.sdk'


def extract():
    for name, target, sha in [
        ('rustc', HOST, 'c6014908d7ac053a3255c2dc84b2e5ca610f025e2e2fde61ee355d207847a790'),
        ('cargo', 'x86_64-pc-windows-msvc', '1b76b2463ca8f8f1635cbcc423ab392ae3177fa4c4adde185418fc6983b1d43a'),
        ('rust-src', '', '3b07a7dead424a5f21ed8a09e5b6547180db934f1236b89ad3cd72a2df677256'),
        ('rust-std', HOST, '5ea6ae34ad54afa4a0c1a754777b1158672b4dba4e6f903f50c8e4d4616b306d')
    ]:
        prefix = name+'-1.101.0'+('-'+target if target else '')
        folder = {'cargo':ROOT/'out/z6-rust-parts','rust-std':ROOT/'out/z8-replay'}.get(name,OUT)
        archive = folder/(prefix+'.tar.xz')
        if hashlib.sha256(archive.read_bytes()).hexdigest()!=sha:
            raise ValueError(archive)
        marker = RUST/(prefix+'.verified')
        if marker.exists() and marker.read_text()==sha:
            continue
        print('extract',name,flush=True)
        with tarfile.open(archive) as tf:
            for item in tf:
                path=item.name.split('/',2)
                if len(path)!=3 or path[1] not in (name,name+'-'+target) or not item.isfile():
                    continue
                if not path[2].startswith(('bin/','lib/')) or item.name.endswith('.pdb'):
                    continue
                item.name=path[2]
                tf.extract(item,RUST,filter='data')
        marker.write_text(sha)


def build():
    if sp.check_output(['git','-C',NM,'rev-parse','HEAD'],text=True).strip()!='13fdbead63070f54d7f0a95dfbbac80874fc1c81' or sp.check_output(['git','-C',NM,'status','--porcelain']):
        raise ValueError('Unexpected NativeMetal sources')
    extract()
    env = dict(os.environ, RUSTC_BOOTSTRAP='1', CARGO_HOME=str(OUT/'cargo-home'),
               RUSTC=str(RUST/'bin/rustc.exe'), CARGO_TARGET_DIR=str(OUT/'target'),
               SDKROOT=SDK, IPHONEOS_DEPLOYMENT_TARGET='27.2',
               CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER='clang.exe',
               CARGO_TARGET_X86_64_PC_WINDOWS_GNU_RUSTFLAGS='-C link-arg=-fuse-ld=lld',
               CARGO_PROFILE_RELEASE_PANIC='abort', CARGO_NET_RETRY='3',
               CARGO_PROFILE_RELEASE_OPT_LEVEL='z')
    env['PATH']=str(RUST/'bin')+os.pathsep+env['PATH']
    sp.run([RUST/'bin/cargo.exe','rustc','-Zbuild-std=std,panic_abort',
            '--release','--locked','--target',IOS,'-p','native-metal-v2-ffi',
            '--lib','--crate-type','staticlib','--','--emit=llvm-bc',
            '-C','lto=fat','-C','embed-bitcode=yes'],cwd=NM,env=env,check=True)


if __name__=='__main__':
    build()
