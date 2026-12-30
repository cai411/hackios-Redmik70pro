"""Offline only. Preserve z24p identity and boot arguments, replace kernel."""
from pathlib import Path
from hashlib import sha256
import runpy
tools=Path(__file__).resolve().parent
dist=tools.parent/'dist'
repack=runpy.run_path(str(tools/'repack-payload.py'))
def checked(path,digest):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=digest:raise ValueError(path)
    return data
def build():
    source=checked(dist/'payload-cpu0x6-var53c37z24p-auto.bin',
        'e2a207be7939b5f237a11b43096456a0da939a02169605f3f320dbfdbaf3d24b')
    entries=repack['parse'](source)
    if [name for name,_ in entries]!=['kernel','identity','cmdline']:raise ValueError('layout')
    cmd=entries[-1][1]
    if cmd.count(b'loader_return_after=295 ')!=1:raise ValueError('deadline')
    folder=dist/'xnu27-var53c37z39'
    kernel=checked(folder/'mach.development.bcm2837',
        '7057b6abc3bf1402385a49e61037ea6e0db6e59f0c0abfa92832854f9b86e793')
    for name in ('goodix.c','manet_a750.h','manet_a750_map.h'):
        if (folder/name).read_bytes()!=(dist/'xnu27-var53c37z24p'/name).read_bytes():
            raise ValueError(name)
    for marker in (b'manet-z25: desktop prefix before z18',b'D32 records=',b'CA23 k ',b'D31 '):
        if marker not in kernel:raise ValueError(marker)
    entries[0]=('kernel',kernel)
    blob=repack['build'](entries,cmd[:-1].decode(),[])
    target=dist/'payload-cpu0x6-var53c37z39-auto.bin'
    if not target.exists():
        with target.open('xb') as stream:stream.write(blob)
    if target.read_bytes()!=blob or repack['parse'](target.read_bytes())!=entries:
        raise ValueError('payload readback')
    print(target.name,len(blob),sha256(blob).hexdigest())
if __name__=='__main__':build()


