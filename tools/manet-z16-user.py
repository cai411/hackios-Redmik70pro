"""Build a private z16 client from the original display library without changing it."""
from pathlib import Path
import hashlib
import subprocess as sp

tools = Path(__file__).resolve().parent
root = tools.parent
stage = root/'out/z16-parts'
source = root/'tmp/libsrc/inject26.var53c37z8-ready.c'
assert hashlib.sha256(source.read_bytes()).hexdigest() == '4fea8ec4fe5696860a4b5748a6168a2e1f3ded09932ff05e6b2d718e564211a4'
s = source.read_text(encoding='utf8')

def edit(before, after):
    global s
    if s.count(before) != 1: raise ValueError(before)
    s = s.replace(before, after)

key='static void *\ninput_thread(__unused void *arg)'
edit(key, (tools/'manet-z16-client.inc').read_text()+'\n'+key)
edit('    qos36=readerQos37=', '''    dispatch_async_f(dispatch_get_global_queue(QOS_CLASS_UTILITY,0),
                     (void *)(intptr_t)device,z16_ready);
    qos36=readerQos37=''')
edit('''    dispatch_after_f(dispatch_time(DISPATCH_TIME_NOW, NSEC_PER_SEC),
        dispatch_get_global_queue(QOS_CLASS_UTILITY,0),NULL,z6_start);''','')
stage.mkdir(exist_ok=True)
generated=stage/'display.c'
if not generated.exists():
    with generated.open('x',encoding='utf8',newline='\n') as f: f.write(s)
assert generated.read_text(encoding='utf8')==s
if (stage/'libhakios26.dylib').exists(): raise FileExistsError(stage)
common=['clang','-target','arm64e-apple-ios27.2','-isysroot','D:/ios/work/sdk/iPhoneOS27.2.sdk',
        '-fblocks','-Oz','-c']
sp.run([*common,'-I',source.parent,generated,'-o',stage/'display.o'],check=True,cwd=root)
sp.run([*common,'-I','ref/NativeMetal-z6/objc/NativeAdrenoMetalV2','-fobjc-arc',
        '-DMANET_Z9A','-DMANET_Z10','-DMANET_Z11','-DMANET_Z12','-DMANET_Z15','-DMANET_Z16',
        '-I','D:/ios/work/ref-adreno740','tools/manet-var53c37z9.m','-o',stage/'probe.o'],check=True,cwd=root)
sp.run(['wsl.exe','-d','kali-linux','-e','bash','-c',r'''
set -eu
cd out/z16-parts
sdk=/mnt/d/ios/work/sdk/iPhoneOS27.2.sdk
~/manet-build/theos/toolchain/linux/iphone/bin/ld -arch arm64e -platform_version ios 27.2 27.2 \
 -syslibroot "$sdk" -dylib -install_name /hakios/lib/libhakios26.dylib -fixup_chains -adhoc_codesign \
 -x -undefined error -F"$sdk/System/Library/PrivateFrameworks" -o libhakios26.dylib \
 display.o probe.o -lSystem -lobjc -framework Foundation -framework CoreFoundation \
 -framework IOMobileFramebuffer -framework IOSurface -framework IOKit
'''],check=True,cwd=root)
print('z16 client', hashlib.sha256((stage/'libhakios26.dylib').read_bytes()).hexdigest())
