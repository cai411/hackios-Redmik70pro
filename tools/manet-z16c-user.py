"""Build the pinned z16b display library with the 24B119 pixel kernels."""
from pathlib import Path
from hashlib import sha256
import subprocess as sp

tools=Path(__file__).resolve().parent
root=tools.parent
old=root/'out/z16b-parts'
stage=root/'out/z16c-parts'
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

src=verified('display.c','36b2f375d3409318aef8a66eda5b04e6a946e37e388ed3cff5fd321fcd7af757').decode()
def change(needle,replacement):
    global src
    if src.count(needle)!=1:raise ValueError(needle)
    src=src.replace(needle,replacement)

key='#include "manet-z16b-client.inc"'
change(key,key+'\n#include "manet-z16c-render.inc"')
# The CA Sover dispatch supplies these two inputs directly.
change('    { (const void *)(uintptr_t)&zb_blend, (const void *)(uintptr_t)&ZB_ORIG },\n','')
change('            manet_y1_touch(t.type, t.finger);','            zc_touch(t.type);\n            manet_y1_touch(t.type, t.finger);')
change('        zb_stop();','        zb_stop();\n        zc_dump();')
key='__attribute__((constructor))\nstatic void\nhakios26_init(void)'
change(key,'#include "manet-z16c-24B119.inc"\n'+key)
change('\t\tmanet_y1_install();','\t\tmanet_y1_install();\n\t\tzc_display_init();')
save('display.c',src.encode())
save('probe.o',verified('probe.o','7999e47ed6453d37d4658396351360541ff86d4d96f565c0bf8d291a2ede1201'))
save('NativeAdrenoMetal-slim',verified('NativeAdrenoMetal-slim','6ffdf72702fdeca085ebc88823d602a59d3bdb63e828b73fe95f129ae1b90ad2'))
out=stage/'libhakios26.dylib'
if out.exists():raise FileExistsError(out)
common=['clang','-target','arm64e-apple-ios27.2','-isysroot','D:/ios/work/sdk/iPhoneOS27.2.sdk']
sp.run([*common,'-O3','-ffp-contract=off','-Wall','-Wextra','-Werror','-c',tools/'manet-z16c-pixels.c','-o',stage/'pixels.o'],check=True,cwd=root)
sp.run(['ld64.lld.exe','-arch','arm64e','-platform_version','ios','27.2','27.2','-dylib','-o',stage/'pixelcheck.dylib',stage/'pixels.o'],check=True,cwd=root)
sp.run(['python','-B',tools/'manet-z16c-pixel-test.py'],check=True,cwd=root)
sp.run([*common,
        '-fblocks','-Oz','-c','-I',tools,'-I',root/'tmp/libsrc',stage/'display.c','-o',stage/'display.o'],check=True,cwd=root)
sp.run(['wsl.exe','-d','kali-linux','-e','bash','-c',r'''
set -eu
cd out/z16c-parts
sdk=/mnt/d/ios/work/sdk/iPhoneOS27.2.sdk
~/manet-build/theos/toolchain/linux/iphone/bin/ld -arch arm64e -platform_version ios 27.2 27.2 \
 -syslibroot "$sdk" -dylib -install_name /hakios/lib/libhakios26.dylib -fixup_chains -adhoc_codesign \
 -x -undefined error -F"$sdk/System/Library/PrivateFrameworks" -o libhakios26.dylib \
 display.o pixels.o probe.o -lSystem -lobjc -framework Foundation -framework CoreFoundation \
 -framework IOMobileFramebuffer -framework IOSurface -framework IOKit -framework Accelerate
'''],check=True,cwd=root)
print('z16c client',out.stat().st_size,sha256(out.read_bytes()).hexdigest())
