"""Build the pinned z16d display library with z16e sampling, timing and row batches."""
from pathlib import Path
from hashlib import sha256
import subprocess as sp

tools=Path(__file__).resolve().parent
root=tools.parent
old=root/'out/z16d-parts'
stage=root/'out/z16e-parts'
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

src=verified('display.c','8e74769e9327ee1bc610bd0014d62e818cf56350f2d2af784b78fc572ac30bab').decode()
def change(needle,replacement):
    global src
    if src.count(needle)!=1:raise ValueError(needle)
    src=src.replace(needle,replacement)

change('manet-z16d-client.inc','manet-z16e-client.inc')
change('manet-z16d-render.inc','manet-z16e-render.inc')
key='static void beginL(void *arg){'
change(key,'#include "manet-z16e-link.inc"\n'+key)
key='    CFRunLoopObserverContext c={.info=(void*)1};'
change(key,'    if(!strcmp(nameL,"sb"))ze_listen();\n'+key)
key='            sent37++;'
change(key,key+'''
            bool first16e=t.finger==9 && t.type==HAKIOS_TOUCH_DOWN && downE==1 &&
                __atomic_load_n(&zd_events[0].valid,__ATOMIC_ACQUIRE);''')
key='\t\t\tpthread_mutex_unlock(&touch_lock);\n\t\t\tif (touch_latency) {'
change(key,key.replace('if (touch_latency)', 'if(first16e)notify_post("org.manet.gesture16e");\n            if (touch_latency)'))
save('display.c',src.encode())
save('probe.o',verified('probe.o','7999e47ed6453d37d4658396351360541ff86d4d96f565c0bf8d291a2ede1201'))
save('NativeAdrenoMetal-slim',verified('NativeAdrenoMetal-slim','6ffdf72702fdeca085ebc88823d602a59d3bdb63e828b73fe95f129ae1b90ad2'))
out=stage/'libhakios26.dylib'
if out.exists():raise FileExistsError(out)
common=['clang','-target','arm64e-apple-ios27.2','-isysroot','D:/ios/work/sdk/iPhoneOS27.2.sdk']
sp.run([*common,'-O3','-ffp-contract=off','-Wall','-Wextra','-Werror','-c',tools/'manet-z16e-pixels.c','-o',stage/'pixels.o'],check=True,cwd=root)
sp.run(['ld64.lld.exe','-arch','arm64e','-platform_version','ios','27.2','27.2','-dylib','-o',stage/'pixelcheck.dylib',stage/'pixels.o'],check=True,cwd=root)
sp.run(['python','-B',tools/'manet-z16e-pixel-test.py'],check=True,cwd=root)
sp.run([*common,
        '-fblocks','-Oz','-c','-I',tools,'-I',root/'tmp/libsrc',stage/'display.c','-o',stage/'display.o'],check=True,cwd=root)
sp.run(['wsl.exe','-d','kali-linux','-e','bash','-c',r'''
set -eu
cd out/z16e-parts
sdk=/mnt/d/ios/work/sdk/iPhoneOS27.2.sdk
~/manet-build/theos/toolchain/linux/iphone/bin/ld -arch arm64e -platform_version ios 27.2 27.2 \
 -syslibroot "$sdk" -dylib -install_name /hakios/lib/libhakios26.dylib -fixup_chains -adhoc_codesign \
 -x -undefined error -F"$sdk/System/Library/PrivateFrameworks" -o libhakios26.dylib \
 display.o pixels.o probe.o -lSystem -lobjc -framework Foundation -framework CoreFoundation \
 -framework IOMobileFramebuffer -framework IOSurface -framework IOKit -framework Accelerate
'''],check=True,cwd=root)
sp.run(['python','-B',tools/'manet-z16e-pixel-test.py','--linked'],check=True,cwd=root)
print('z16e client',out.stat().st_size,sha256(out.read_bytes()).hexdigest())
