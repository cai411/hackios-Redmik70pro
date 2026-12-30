"""Offline z16f1 client. The measured z16f dylib, plugin, and both logs stay immutable."""
from pathlib import Path
from hashlib import sha256
import runpy
import subprocess as sp
import sys

tools=Path(__file__).resolve().parent
root=tools.parent
old=root/'out/z16f-parts'
stage=root/'out/z16f1-parts'
stage.mkdir(exist_ok=True)
out=stage/'libhakios26.dylib'
if out.exists():raise FileExistsError(out)
if not __debug__:raise RuntimeError('assertions required')


def pinned(p,pin):
    raw=p.read_bytes()
    if sha256(raw).hexdigest()!=pin:raise ValueError(p)
    return raw


def save(name,data):
    path=stage/name
    if not path.exists():
        with path.open('xb') as f:f.write(data)
    if path.read_bytes()!=data:raise ValueError(path)


def run(*args):
    sp.run(args,check=True,cwd=root)


def verify(linked=False):
    flags=['--stage',stage]+(['--linked'] if linked else [])
    for version in ['z16f','z16f1']:
        run(sys.executable,'-B','-u',tools/f'manet-{version}-pixel-test.py',*flags)
    cases=pinned(root/'dist/z16f-boundary.txt','59e81b3d8e7af26440ef0d25990b846b60385d63640235b0e2b2196ecd88bb15')
    data=[list(map(float,s.split())) for s in cases.decode('utf-8-sig').splitlines()]
    test=runpy.run_path(str(tools/'manet-z16f-pixel-test.py'))['test']
    assert len(data)==24 and test(stage,linked,True,data)==0
    print('24/24 supercircle boundary rows exact',flush=True)


for name,digest in {
    'manet-z16f-24B119.inc':'ba4b8d3a6d3dbdab34774e0f6329e7c4d82b0a8d03b195d6174fcb3dcc5481b1',
    'manet-z16f-render.inc':'93dd832739ad31edbc262838b9cf5c551ae61fb6e513eab78cf3d0497264bdff',
    'manet-var53c37z6.m':'73e0dd33895e3cb55418a863a4a470e1bff64d60f12c1a78016c3fd32b87dcf5',
    'manet-z15.inc':'dd02a4dcd37fbd1b525c0c91e7d9215cef8421fbee7e90651989cbfb69330274'
}.items():pinned(tools/name,digest)
pinned(old/'libhakios26.dylib','71a25c2415e3f0c625f1e1b340343d36145c6c27fcb714a3a81512879ff413b4')
src=pinned(old/'display.c','5ecaaa8b613d3f5342f2dc63a5ad2b35a6f003bfd36f42b4b11483f2650abd83').decode()
i=src.index('static void z6_start(void *);')
j=src.index('static void *\ninput_thread',i)
src=src[:i]+'#include "manet-z16f1-ready.inc"\n\n'+src[j:]
assert src.count('"manet-z16f-client.inc"')==1
save('display.c',src.replace('"manet-z16f-client.inc"','"manet-z16f1-client.inc"').encode())
save('NativeAdrenoMetal-slim',pinned(old/'NativeAdrenoMetal-slim','6ffdf72702fdeca085ebc88823d602a59d3bdb63e828b73fe95f129ae1b90ad2'))
common=['clang','-target','arm64e-apple-ios27.2','-isysroot','D:/ios/work/sdk/iPhoneOS27.2.sdk',
        '-ffp-contract=off','-c','-I',tools]
run(*common,'-fblocks','-Oz','-I',root/'tmp/libsrc',stage/'display.c','-o',stage/'display.o')
run(*common,'-fblocks','-Oz','-fobjc-arc','-I',root/'ref/NativeMetal-z6/objc/NativeAdrenoMetalV2',
    '-I','D:/ios/work/ref-adreno740','-DMANET_Z9A','-DMANET_Z10','-DMANET_Z11','-DMANET_Z12',
    '-DMANET_Z15','-DMANET_Z16',tools/'manet-z16f1-probe.m','-o',stage/'probe.o')
run(*common,'-O3','-Wall','-Wextra','-Werror',tools/'manet-z16f1-pixels.c','-o',stage/'pixels.o')
run('ld64.lld.exe','-arch','arm64e','-platform_version','ios','27.2','27.2','-dylib',
    '-o',stage/'pixelcheck.dylib',stage/'pixels.o')
verify()
run('wsl.exe','-d','kali-linux','-e','bash','-c',r'''
set -eu
cd out/z16f1-parts
sdk=/mnt/d/ios/work/sdk/iPhoneOS27.2.sdk
~/manet-build/theos/toolchain/linux/iphone/bin/ld -arch arm64e -platform_version ios 27.2 27.2 \
 -syslibroot "$sdk" -dylib -install_name /hakios/lib/libhakios26.dylib -fixup_chains -adhoc_codesign \
 -x -undefined error -F"$sdk/System/Library/PrivateFrameworks" -o libhakios26.dylib \
 display.o pixels.o probe.o -lSystem -lobjc -framework Foundation -framework CoreFoundation \
 -framework IOMobileFramebuffer -framework IOSurface -framework IOKit -framework Accelerate
''')
verify(True)
data=out.read_bytes()
print('z16f1 offline client',len(data),sha256(data).hexdigest(),
      runpy.run_path(str(tools/'test_tramp_signature.py'))['checked_pages'](data),'signed pages')
