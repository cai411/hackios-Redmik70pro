"""Build the z16a display library with the z16b source-over adapter."""
from pathlib import Path
from hashlib import sha256
import subprocess as sp

tools=Path(__file__).resolve().parent
root=tools.parent
old=root/'out/z16-parts'
stage=root/'out/z16b-parts'
stage.mkdir(exist_ok=True)
def verified(name,pin):
    raw=(old/name).read_bytes()
    if sha256(raw).hexdigest()!=pin: raise ValueError(name)
    return raw
def save(name,data):
    p=stage/name
    if not p.exists():
        with p.open('xb') as f:f.write(data)
    if p.read_bytes()!=data: raise ValueError(name)

src=verified('display.c','248ac1dc9c5a115e9062d5d583d3bed576a7e7ef2016b944a0a15775a0060e26').decode()
def change(needle,replacement):
    global src
    if src.count(needle)!=1:raise ValueError(needle)
    src=src.replace(needle,replacement)
key='static void z6_start(void *);'
change(key,'#include "manet-z16b-client.inc"\n'+key)
change('        z6_start(NULL);','        zb_start(opaque);\n        z6_start(NULL);\n        zb_stop();')
key='} interposers[] __attribute__((section("__DATA,__interpose"))) = {'
change(key,key+'\n    { (const void *)(uintptr_t)&zb_blend, (const void *)(uintptr_t)&ZB_ORIG },')
save('display.c',src.encode())
save('probe.o',verified('probe.o','7999e47ed6453d37d4658396351360541ff86d4d96f565c0bf8d291a2ede1201'))
save('NativeAdrenoMetal-slim',verified('NativeAdrenoMetal-slim','6ffdf72702fdeca085ebc88823d602a59d3bdb63e828b73fe95f129ae1b90ad2'))
out=stage/'libhakios26.dylib'
if out.exists():raise FileExistsError(out)
sp.run(['clang','-target','arm64e-apple-ios27.2','-isysroot','D:/ios/work/sdk/iPhoneOS27.2.sdk',
        '-fblocks','-Oz','-c','-I',tools,'-I',root/'tmp/libsrc',stage/'display.c','-o',stage/'display.o'],check=True,cwd=root)
sp.run(['wsl.exe','-d','kali-linux','-e','bash','-c',r'''
set -eu
cd out/z16b-parts
sdk=/mnt/d/ios/work/sdk/iPhoneOS27.2.sdk
~/manet-build/theos/toolchain/linux/iphone/bin/ld -arch arm64e -platform_version ios 27.2 27.2 \
 -syslibroot "$sdk" -dylib -install_name /hakios/lib/libhakios26.dylib -fixup_chains -adhoc_codesign \
 -x -undefined error -F"$sdk/System/Library/PrivateFrameworks" -o libhakios26.dylib \
 display.o probe.o -lSystem -lobjc -framework Foundation -framework CoreFoundation \
 -framework IOMobileFramebuffer -framework IOSurface -framework IOKit -framework Accelerate
'''],check=True,cwd=root)
print('z16b client',out.stat().st_size,sha256(out.read_bytes()).hexdigest())
