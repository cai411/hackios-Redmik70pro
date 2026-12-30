"""A/B test the known working desktop route with explicit pair submission."""
import runpy
from pathlib import Path
from hashlib import sha256
t=Path(__file__).resolve().parent
z=runpy.run_path(str(t/'manet-z70-payload.py'))
codec=z['codec']
entries=codec['parse'](z['image'])
base=codec['parse'](z['old']['first']['old'])
if entries[1]!=base[1] or entries[-1][1]!=base[-1][1][:-1]+b' metal=1\0':
    raise ValueError('z65 timing and device identity required')
entries[-1]=base[-1]
image=codec['build'](entries,entries[-1][1][:-1].decode('ascii'),[])
if codec['parse'](image)!=entries:raise ValueError('manual payload')
if __name__=='__main__':
    p=z['dist']/'payload-cpu0x6-var53c37z70-display.bin'
    if not p.exists():
        with p.open('xb') as f:f.write(image)
    if p.read_bytes()!=image:raise ValueError('preserve existing payload')
    print('z70 explicit display payload',sha256(image).hexdigest())
