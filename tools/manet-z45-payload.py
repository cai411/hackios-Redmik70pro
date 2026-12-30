"""Build the short capture with the original identity and a pinned z45 kernel."""
from hashlib import sha256
from pathlib import Path
import runpy

t=Path(__file__).resolve().parent
d=t.parent/'dist'
old=runpy.run_path(str(t/'manet-z39-payload.py'))
read=old['checked']
codec=old['repack']
kernel_pin='eb0ac0f901c1aed38dc765b61887ee06fda31d99d54c06d1ba682140d6b95e33'

def build():
    original=read(d/'payload-cpu0x6-var53c37z39-auto.bin',
                  '854ca666b812c54123de64a6a4fac4d9989e6909da52c860e2136735f892d9b7')
    entries=codec['parse'](original)
    assert [k for k,v in entries]==['kernel','identity','cmdline']
    folder=d/'xnu27-var53c37z45'
    kernel=read(folder/'mach.development.bcm2837',kernel_pin)
    for name in ['goodix.c','manet_a750.h','manet_a750_map.h']:
        expected=(d/'xnu27-var53c37z39'/name).read_bytes()
        for a,b in [(b'239500',b'194500'),(b'241500',b'196500'),(b'244000',b'199000'),(b'seconds != 295',b'seconds != 230')]:
            expected=expected.replace(a,b)
        assert (folder/name).read_bytes()==expected
    cmd=entries[-1][1]
    assert cmd.endswith(b'\0') and cmd.count(b'loader_return_after=295 ')==1
    cmd=cmd.replace(b'loader_return_after=295 ',b'loader_return_after=230 ')
    entries[0]=('kernel',kernel)
    entries[-1]=('cmdline',cmd)
    data=codec['build'](entries,cmd[:-1].decode(),[])
    assert codec['parse'](data)==entries
    p=d/'payload-cpu0x6-var53c37z45-auto.bin'
    if not p.exists():
        with p.open('xb') as f:f.write(data)
    assert p.read_bytes()==data
    print(sha256(data).hexdigest())

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    build()
