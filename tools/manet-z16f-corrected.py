"""Offline relink of the isolated precision correction. Never deploy over the measured pair."""
from pathlib import Path
from hashlib import sha256
import runpy,sys,subprocess as sp

tools=Path(__file__).resolve().parent
root=tools.parent
stage=root/'out/z16f-parts'
trial=root/'out/z16f-rounding'
out=trial/'libhakios26.dylib'
if out.exists():raise FileExistsError(out)
if not __debug__:raise ValueError('enable assertions')
def checked(p,h):
    data=p.read_bytes()
    if sha256(data).hexdigest()!=h:raise ValueError(p)
    return data
checked(tools/'manet-z16f-pixels.c','718c023dd852620f546cf48667c7d6d7d990219926efe828e9bd5984c47cbcb1')
sp.run(['python','-B','-u',tools/'manet-z16f-boundary-test.py'],check=True)
for name,pin in [('display.o','c6aaeb1376b3ace48b64e182a109ee376112d1a12adb6ffcf0ad4c08c4431007'),
                 ('probe.o','7999e47ed6453d37d4658396351360541ff86d4d96f565c0bf8d291a2ede1201')]:
    src=checked(stage/name,pin)
    if not (trial/name).exists():
        with (trial/name).open('xb') as file:file.write(src)
    checked(trial/name,pin)
checked(trial/'trial.o','7becaeb3a585eb948fd12279bf45c7ecbda2314d65cd27e89a88445e92f08bf8')
sp.run(['wsl.exe','-d','kali-linux','-e','bash','-c',r'''
set -eu
cd out/z16f-rounding
sdk=/mnt/d/ios/work/sdk/iPhoneOS27.2.sdk
~/manet-build/theos/toolchain/linux/iphone/bin/ld -arch arm64e -platform_version ios 27.2 27.2 \
 -syslibroot "$sdk" -dylib -install_name /hakios/lib/libhakios26.dylib -fixup_chains -adhoc_codesign \
 -x -undefined error -F"$sdk/System/Library/PrivateFrameworks" -o libhakios26.dylib \
 display.o trial.o probe.o -lSystem -lobjc -framework Foundation -framework CoreFoundation \
 -framework IOMobileFramebuffer -framework IOSurface -framework IOKit -framework Accelerate
'''],check=True,cwd=root)
sys.path.insert(0,str(tools))
cases=[list(map(float,s.split())) for s in (root/'dist/z16f-boundary.txt').read_text(encoding='utf-8-sig').splitlines()]
test=runpy.run_path(str(tools/'manet-z16f-pixel-test.py'))['test']
assert len(cases)==24 and test(trial,True,True,cases)==0
print('24/24 corrected linked edge cases passed',flush=True)
sp.run(['python','-B','-u',tools/'manet-z16f-pixel-test.py','--stage',trial,'--linked'],check=True,cwd=root)
data=out.read_bytes()
print('Offline trial only',len(data),sha256(data).hexdigest(),
      runpy.run_path(str(tools/'test_tramp_signature.py'))['checked_pages'](data),'signed pages')
