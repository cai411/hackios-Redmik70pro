"""Compare dynamic ARM instruction counts on the same RGBAh rows. No CPU timing claim."""
from pathlib import Path
import json
import random
import runpy
import struct
from hashlib import sha256

root=Path(__file__).resolve().parents[1]
test=runpy.run_path(str(root/'tools/manet-z16f1-pixel-test.py'))
from unicorn import UC_HOOK_CODE

def measure(tag,pin):
    path=root/f'out/{tag}-parts'
    if sha256((path/'libhakios26.dylib').read_bytes()).hexdigest()!=pin:raise ValueError(tag)
    em,call,native,sampler=test['setup'](path,True)
    sd,info,src,ref,out=(test[k] for k in ('SD','INFO','SRC','REF','OUT'))
    rng=random.Random(0x160f1)
    count=0
    def inc(*_):
        nonlocal count
        count+=1
    em.hook_add(UC_HOOK_CODE,inc,begin=test['CODE'],end=test['DONE']-1)
    counts={}
    w,h=384,2
    em.mem_write(src,rng.randbytes(8*w*h))
    em.mem_write(info,struct.pack('<QQQIIII',src,0,w*8,w,h,(w<<16)-1,(h<<16)-1))
    for label,fx,fy,dx,dy in [('aligned',0,0,65536,0),('horizontal',20000,0,65536,0),
                               ('vertical',0,20000,65536,0),('bilinear',20000,30000,65536,0),
                               ('varying_y',12345,8192,61500,140),('reflected',12345,8192,-48000,0)]:
        rows={}
        for n in (7,32,63,128,256):
            x=32768+fx+((w-2)<<16 if dx<0 else 0)
            em.mem_write(sd,struct.pack('<Q44x4i',info,x,dx,32768+fy,dy))
            call(native,sd,n,ref,0)
            count=0
            assert call(sampler,sd,n,out)==1
            assert em.mem_read(out,n*4)==em.mem_read(ref,n*4)
            rows[n]=count
        counts[label]=rows
    return counts


if __name__=='__main__':
    if not __debug__:raise ValueError('assertions required')
    old=measure('z16f','71a25c2415e3f0c625f1e1b340343d36145c6c27fcb714a3a81512879ff413b4')
    new=measure('z16f1','6e329c40d368b39ec9f590f4728bbc887f4e97b8064cfc74d403bf57502f911b')
    delta={k:{n:round((1-new[k][n]/d)*100,2) for n,d in a.items()} for k,a in old.items()}
    for k,d in delta.items():
        print(k,'n=128',old[k][128],new[k][128],'reduction %',d)
    with (root/'dist/z16f1-opcount.json').open('x',encoding='utf8') as f:
        json.dump(dict(method=__doc__,z16f=old,z16f1=new,instruction_reduction_pct=delta),f,indent=2)
        f.write('\n')
