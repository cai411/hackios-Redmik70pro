"""Use the existing driver's opt-in for Metal discovery in the z45 RAM payload."""
from hashlib import sha256
from pathlib import Path
import runpy

t=Path(__file__).resolve().parent
d=t.parent/'dist'
parent=runpy.run_path(str(t/'manet-z45-payload.py'))
codec=parent['codec']
old=parent['read'](d/'payload-cpu0x6-var53c37z45-auto.bin',
                   '085dd793f4a2e0b3fda62c708843df12d4bb00c2a57820ef3ec37756a17cbb9a')
entries=codec['parse'](old)
line=entries[-1][1]
if (entries[-1][0]!='cmdline' or not line.endswith(b'\0') or len(line)>990
        or any(k.startswith(b'metal=') for k in line.split())
        or sha256(entries[0][1]).hexdigest()!=parent['kernel_pin']):
    raise ValueError('unexpected kernel or command line')
cmd=line[:-1]+b' metal=1'
image=codec['build'](entries,cmd.decode('ascii'),[])
if codec['parse'](image)!=entries[:-1]+[('cmdline',cmd+b'\0')]:
    raise ValueError('unexpected payload change')
if __name__=='__main__':
    path=d/'payload-cpu0x6-var53c37z66-auto.bin'
    if not path.exists():
        with path.open('xb') as f:f.write(image)
    if path.read_bytes()!=image:raise ValueError('keep previous payload')
    print('z66 RAM payload',sha256(image).hexdigest())
