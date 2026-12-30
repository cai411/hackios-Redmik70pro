"""Build the iOS Rust archive in isolation. This is arm64, before arm64e adaptation."""
from pathlib import Path
import hashlib, subprocess, tarfile, os
root = Path(__file__).resolve().parents[1]
tmp = root/'out/z6-rust-parts'
tmp.mkdir(exist_ok=True)
# Download these three archives from https://static.rust-lang.org/dist/2026-12-24/
# to out/z6-rust-parts first. Never change PATH outside this subprocess.
ios = 'aarch64-apple-ios'
pins = {
    'rustc-1.101.0-x86_64-pc-windows-msvc.tar.xz': '53cc02e86e43f2c41a73a12f4e585ba17421cb3dab492c88cf92152d0a74ac6e',
    'cargo-1.101.0-x86_64-pc-windows-msvc.tar.xz': '1b76b2463ca8f8f1635cbcc423ab392ae3177fa4c4adde185418fc6983b1d43a',
    'rust-std-1.101.0-aarch64-apple-ios.tar.xz': 'ba1f198d9152917bba0c86546ad5005d8559d310f6187112816a293d88f8f150',
}
for file,digest in pins.items():
    name = file.split('-1.101.0-')[0]
    target = file.split('-1.101.0-')[1].removesuffix('.tar.xz')
    archive = tmp/file
    print(archive.name,flush=True)
    if not archive.exists(): raise FileNotFoundError(archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=digest:
        raise ValueError('Digest mismatch')
    with tarfile.open(archive) as tf:
        for item in tf:
            path = item.name.split('/',2)
            if len(path)!=3 or path[1] not in (name,name+'-'+target) or not item.isfile():continue
            if path[2].split('/')[0] not in ('bin','lib'): continue
            item.name = path[2]
            tf.extract(item,tmp,filter='data')
env = dict(os.environ,CARGO_HOME=str(tmp/'cargo-home'),RUSTC=str(tmp/'bin/rustc.exe'),
           CARGO_TARGET_DIR=str(tmp/'target'),SDKROOT='D:/ios/work/sdk/iPhoneOS27.2.sdk')
env['PATH']=str(tmp/'bin')+os.pathsep+env['PATH']
subprocess.run([tmp/'bin/cargo.exe','build','--release','--locked','--offline','--target',ios,
                '-p','native-metal-v2-ffi'],cwd=root/'ref/NativeMetal-z6',env=env,check=True)

