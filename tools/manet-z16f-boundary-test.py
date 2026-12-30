"""Run the one-ULP regression against the exact phone library and a separate trial object.
Does not modify the tested display library, registration, or RAM images.
"""
from pathlib import Path
from hashlib import sha256
from subprocess import run
import runpy,sys
root=Path(__file__).resolve().parents[1]
tools=root/'tools'
sys.path.insert(0,str(tools))
stage=root/'out/z16f-parts'
trial=root/'out/z16f-rounding'
trial.mkdir(exist_ok=True)
assert sha256((stage/'libhakios26.dylib').read_bytes()).hexdigest()=='71a25c2415e3f0c625f1e1b340343d36145c6c27fcb714a3a81512879ff413b4'
source=(tools/'manet-z16f-pixels.c').read_text()
assert source.count('V(-.52866494656f)')==2
# The adjustment inside the distance equation and the factor for rim
# have distinct rounding in 24B119. Change only the two vector offsets.
new=source.replace('V(-.52866494656f)','V(-.5286650061607361f)')
path=trial/'trial.c'
if path.exists():assert path.read_text()==new
else:path.write_bytes(new.encode())
run(['clang','-target','arm64e-apple-ios27.2','-isysroot','D:/ios/work/sdk/iPhoneOS27.2.sdk',
     '-O3','-ffp-contract=off','-I',tools,'-c',path,'-o',trial/'trial.o'],check=True)
run(['ld64.lld.exe','-arch','arm64e','-platform_version','ios','27.2','27.2','-dylib',
     '-o',trial/'pixelcheck.dylib',trial/'trial.o'],check=True)
cases=[list(map(float,s.split())) for s in (root/'dist/z16f-boundary.txt').read_text(encoding='utf-8-sig').splitlines()]
assert len(cases)==24
t=runpy.run_path(str(tools/'manet-z16f-pixel-test.py'))
test=t['test']
for name,directory,linked in [('captured-build',stage,True),('corrected-trial',trial,False)]:
    errors=test(directory,linked,True,cases)
    print(name,'mismatching rows',errors,'of',len(cases))
    if linked:assert errors
    else:assert not errors
