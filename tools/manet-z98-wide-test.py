"""Compare linked long rows with the pinned 24B119 native routines."""
from pathlib import Path
import runpy,sys
t=Path(__file__).resolve().parent
user=runpy.run_path(str(t/'manet-z98-user.py'))
path=t/'manet-z16e-pixel-test.py'
src=user['base']['pinned'](path,'7e754449969e2394ebb9dbbc3381c17eff54d4ee856680d6bf18b54f8433bd30').decode()
src=src.replace('0x1000000,0x1200000,0x1800000','0x1000000,0x1e00000,0x1f00000')
src=src[:src.index('    hits=Counter()')]+r'''
    entry=code+fn['_c93_wide']
    total=0
    for k in (1,2,3,4):
        for n in (257,259,263,319,396,511,512,513,640,767,824,827,828):
            for i in range(16):
                edge=k in (2,4)
                w,h=(rng.choice([9,16,127,903,1080]),16) if edge else (1200,16)
                pitch=w*(1 if k>=3 else 4)+rng.choice([0,4,12])
                dx=rng.choice((0,32768,65535,65536,65537,85000))
                if edge and i%4==0:dx=-dx
                x=rng.randrange(-64<<16,w<<16) if edge else rng.randrange(32768,64<<16)
                y=rng.randrange(-2<<16,18<<16) if edge else rng.randrange(32768,14<<16)
                setup(w,h,pitch,x,y,dx,0,0,1.,0.)
                prepare()
                assert call(entry,sd,n,out+32,k) in (1,2,3)
                call(native[k],sd,n,ref+32,0)
                compare(n,('wide',k,i,n,x,y,dx,w))
                total+=n
    setup(1200,16,4800,32768,32768,65536,0,0,1.,0.)
    for n,k,d in [(256,1,out),(829,2,out),(512,0,out),(828,5,out),(828,1,src)]:
        assert call(entry,sd,n,d,k)&0x80000000
    print('PASS 832 long rows',total,'pixels, four samplers, edge clamps, negative step, tails, guards and alias rejection')
'''
env={'__file__':str(path),'__name__':'wide93'}
exec(compile(src,str(path),'exec'),env)
sys.argv=[str(path),'--stage',str(user['stage']),'--linked','--expect-sha256',user['library_pin']]
env['main']()
