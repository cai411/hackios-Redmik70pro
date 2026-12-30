"""Build the z19 frontend's Rust object using the same arm64e C ABI pass as z15."""
from pathlib import Path
from hashlib import sha256
import os
import subprocess as sp

root=Path(__file__).resolve().parents[1]
work=root/'out/z19-parts'
release=work/'target/arm64e-apple-ios/release'
compiler=root/'out/z9-parts/pac-full.exe'
sdk=Path('D:/ios/work/sdk/iPhoneOS27.2.sdk')

def sha(p):
    with p.open('rb') as stream:
        return __import__('hashlib').file_digest(stream,'sha256').hexdigest()

def build(bridge=root/'out/z18-bridge'):
    if sha(compiler)!='5e7264258bb16951b5acda58bd18eaa8ffed987498fd46ccd9c0c8ce603abdec':
        raise ValueError('changed ABI compiler')
    if sha(bridge/'build/Cargo.lock')!='26af452c7d3b29eb9070272b451e7464d9753ce3772deee0f3599f69db237059':
        raise ValueError('unexpected dependency lock')
    archive=release/'libadreno_metal_bridge.a'
    digest=sha(archive)
    bc,=[p.with_name(p.stem[3:]+'.bc') for p in release.rglob('libadreno_metal_bridge-*.a') if sha(p)==digest]
    print('input IR',bc,bc.stat().st_size,sha(bc),flush=True)
    target=work/'bridge.arm64e.bc'
    obj=work/'bridge.arm64e.o'
    for path in (obj,target):
        if path.exists():raise FileExistsError(path)
    temp=work/'temp'
    temp.mkdir(exist_ok=True)
    env=dict(os.environ,TEMP=str(temp),TMP=str(temp),TMPDIR=str(temp))
    sp.run([compiler,bc,target],check=True,env=env)
    print('arm64e IR',target.stat().st_size,sha(target),flush=True)
    sp.run(['clang.exe','-target','arm64e-apple-ios27.2','-isysroot',sdk,'-Oz','-c',target,'-o',obj],
           env=env,check=True)
    print('arm64e object',obj.stat().st_size,sha(obj),flush=True)

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--z19b',action='store_true')
    if parser.parse_args().z19b:
        work=root/'out/z19b-parts'
        release=work/'target/arm64e-apple-ios/release'
        build(root/'out/z19b-bridge')
    else:
        build()
