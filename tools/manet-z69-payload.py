"""Pair the verified z69 kernel with the unchanged z68 launch configuration."""
from hashlib import sha256
from pathlib import Path
import runpy

t=Path(__file__).resolve().parent
d=t.parent/'dist'
first=runpy.run_path(str(t/'manet-z66-payload.py'))
codec=first['codec']
read=first['parent']['read']
kernel_pin='c02b91f78d2dbf7d6726df2046a01dfa1bcebb7300f4e82df6d7ff6e41e74f12'
prior=read(d/'payload-cpu0x6-var53c37z66-auto.bin',
           '20c565ac7a11759c30c34ab69f74fec8edfe029f321e785aefc1c11796e5cb18')
entries=codec['parse'](prior)
if prior!=first['image'] or [k for k,v in entries]!=['kernel','identity','cmdline']:
    raise ValueError('z66 baseline')
here=d/'xnu27-var53c37z69'
for name in ('goodix.c','manet_a750.h','manet_a750_map.h'):
    if (here/name).read_bytes()!=(d/'xnu27-var53c37z45'/name).read_bytes():
        raise ValueError(name)
entries[0]=('kernel',read(here/'mach.development.bcm2837',kernel_pin))
image=codec['build'](entries,entries[-1][1][:-1].decode('ascii'),[])
if codec['parse'](image)!=entries:raise ValueError('kernel payload')
if __name__=='__main__':
    path=d/'payload-cpu0x6-var53c37z69-auto.bin'
    if not path.exists():
        with path.open('xb') as f:f.write(image)
    if path.read_bytes()!=image:raise ValueError('refuse to replace existing payload')
    print('z69 RAM payload',sha256(image).hexdigest())
