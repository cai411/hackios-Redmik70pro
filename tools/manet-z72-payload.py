"""Use the z70 input trajectory and system-device mode with the z71 pressure counters."""
from pathlib import Path
from hashlib import sha256
import runpy,re

t=Path(__file__).resolve().parent
old=runpy.run_path(str(t/'manet-z69-payload.py'))
codec=old['codec']
dist=old['d']
prev=dist/'xnu27-var53c37z69'
here=dist/'xnu27-var53c37z72'
gesture=runpy.run_path(str(t/'manet-z70-gesture.py'))
if (here/'goodix.c').read_bytes()!=gesture['generate']():raise ValueError('wrong input sequence')
for name in ('manet_a750.h','manet_a750_map.h'):
    if (here/name).read_bytes()!=(prev/name).read_bytes():raise ValueError(name)
kernel=(here/'mach.development.bcm2837').read_bytes()
pin=sha256(kernel).hexdigest()
record=(t.parent/'z72-build.log').read_text(encoding='utf8',errors='replace')
if len(re.findall('^'+pin+r'  .*?/mach\.development\.bcm2837$',record,re.M))!=2:
    raise ValueError('kernel differs from build output')
for key in (b'manet-z72: desktop prefix before z11',b'manet-z71: pressure kind=',b'manet-z70: upper-right x=%u y=%u ms=%u',b'manet-z69: texture seq='):
    if key not in kernel:raise ValueError(key)
entries=codec['parse'](old['image'])
entries[0]=('kernel',kernel)
image=codec['build'](entries,entries[-1][1][:-1].decode('ascii'),[])
if codec['parse'](image)!=entries:raise ValueError('payload readback')
if __name__=='__main__':
    target=dist/'payload-cpu0x6-var53c37z72-auto.bin'
    if not target.exists():
        with target.open('xb') as f:f.write(image)
    if target.read_bytes()!=image:raise ValueError('preserve other payload')
    print('z72 kernel',pin)
    print('z72 RAM payload',sha256(image).hexdigest())
