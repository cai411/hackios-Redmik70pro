"""Build the pinned z16e display library with z16f software rendering and batched blends."""
from pathlib import Path
from hashlib import sha256
import subprocess as sp

tools=Path(__file__).resolve().parent
root=tools.parent
old=root/'out/z16e-parts'
stage=root/'out/z16f-parts'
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

src=verified('display.c','08ed9be0d87abf849d548d5e81ec1e3fa6e155699f2ada43e95f0efba7e0dd7e').decode()
def change(needle,replacement):
    global src
    if src.count(needle)!=1:raise ValueError(needle)
    src=src.replace(needle,replacement)

change('manet-z16e-client.inc','manet-z16f-client.inc')
change('manet-z16e-render.inc','manet-z16f-render.inc')
change('manet-z16c-24B119.inc','manet-z16f-24B119.inc')
change('static void z6_start(void *);','static void zf_prepare_drag(void *);\nstatic void z6_start(void *);')
change('        zb_start(opaque);','        notify_post("org.manet.warm16f");\n        zb_start(opaque);')
change('        zc_dump();','        zc_dump();\n        zf_dump();')
change('#include "manet-z16e-link.inc"','#include "manet-z16e-link.inc"\n#include "manet-z16f-link.inc"')
change('if(!strcmp(nameL,"sb"))ze_listen();','if(!strcmp(nameL,"sb")){ze_listen();zf_listen();}')
key='if(first16e)notify_post("org.manet.gesture16e");'
change(key,key+"""
            if(t.finger==9 && (t.type==HAKIOS_TOUCH_DOWN || t.type==HAKIOS_TOUCH_UP)){
                zf_window(downE,upE);
                if(t.type==HAKIOS_TOUCH_UP && upE==3)
                    dispatch_after_f(dispatch_time(DISPATCH_TIME_NOW,1800000000LL),
                        dispatch_get_global_queue(QOS_CLASS_DEFAULT,0),NULL,zf_prepare_drag);
            }""")
save('display.c',src.encode())
save('probe.o',verified('probe.o','7999e47ed6453d37d4658396351360541ff86d4d96f565c0bf8d291a2ede1201'))
save('NativeAdrenoMetal-slim',verified('NativeAdrenoMetal-slim','6ffdf72702fdeca085ebc88823d602a59d3bdb63e828b73fe95f129ae1b90ad2'))
out=stage/'libhakios26.dylib'
if out.exists():raise FileExistsError(out)
common=['clang','-target','arm64e-apple-ios27.2','-isysroot','D:/ios/work/sdk/iPhoneOS27.2.sdk']
sp.run([*common,'-O3','-ffp-contract=off','-Wall','-Wextra','-Werror','-c',tools/'manet-z16f-pixels.c','-o',stage/'pixels.o'],check=True,cwd=root)
sp.run(['ld64.lld.exe','-arch','arm64e','-platform_version','ios','27.2','27.2','-dylib','-o',stage/'pixelcheck.dylib',stage/'pixels.o'],check=True,cwd=root)
sp.run(['python','-B',tools/'manet-z16f-pixel-test.py'],check=True,cwd=root)
sp.run([*common,
        '-fblocks','-Oz','-ffp-contract=off','-c','-I',tools,'-I',root/'tmp/libsrc',stage/'display.c','-o',stage/'display.o'],check=True,cwd=root)
sp.run(['wsl.exe','-d','kali-linux','-e','bash','-c',r'''
set -eu
cd out/z16f-parts
sdk=/mnt/d/ios/work/sdk/iPhoneOS27.2.sdk
~/manet-build/theos/toolchain/linux/iphone/bin/ld -arch arm64e -platform_version ios 27.2 27.2 \
 -syslibroot "$sdk" -dylib -install_name /hakios/lib/libhakios26.dylib -fixup_chains -adhoc_codesign \
 -x -undefined error -F"$sdk/System/Library/PrivateFrameworks" -o libhakios26.dylib \
 display.o pixels.o probe.o -lSystem -lobjc -framework Foundation -framework CoreFoundation \
 -framework IOMobileFramebuffer -framework IOSurface -framework IOKit -framework Accelerate
'''],check=True,cwd=root)
sp.run(['python','-B',tools/'manet-z16f-pixel-test.py','--linked'],check=True,cwd=root)
print('z16f client',out.stat().st_size,sha256(out.read_bytes()).hexdigest())
