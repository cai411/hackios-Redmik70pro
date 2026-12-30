"""Check the actual linked sampler against the three local system references."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
user=runpy.run_path(str(tools/'manet-z62-user.py'))
path=tools/'manet-z16e-pixel-test.py'
src=user['base']['pinned'](path,'7e754449969e2394ebb9dbbc3381c17eff54d4ee856680d6bf18b54f8433bd30').decode()
src=user['base']['once'](src,'0x1000000,0x1200000,0x1800000','0x1000000,0x1e00000,0x1f00000')
src=src[:src.index('    hits=Counter()')]+r'''
    kernel=code+text+layout['_c62_filter']-base
    cases=Counter()
    pixels=0
    for k in range(3):
        for n in (32,33,34,35,36,39,40,43,63,64,95,96,127,128,191,192,255,256,257,431,827,828):
            if k and n>256:continue
            for fx in (0,1,64,127,128,252,255):
                for fy in (0,1,127,128,255):
                    for mode in ((0,5) if not k and n<=256 else (0,) if k else (5,)):
                        x0=(145<<16)+32768+fx*256
                        y0=(3<<16)+32768+fy*256
                        setup(1280,12,5132,x0,y0,65536,0,mode,1.,0.)
                        prepare()
                        result=call(kernel,sd,n,out+32,k)
                        assert result==1+bool(fx)+2*bool(fy)
                        call(native[k],sd,n,ref+32,0)
                        compare(n,(k,mode,n,fx,fy))
                        cases[k,result]+=1
                        pixels+=n
    assert len(cases)==12
    for k in range(3):
        for n in (32,33,34,35,63,64,127,255,256):
            for fx in (0,128):
                # Last contributing byte immediately borders an unmapped page.
                w=n+1
                h=2
                pitch=w*4
                addr=src+0x40000-h*pitch
                setup(w,h,pitch,32768+(fx<<8),65536,65536,0,0,1.,0.,texture=addr)
                prepare()
                assert call(kernel,sd,n,out+32,k)
                call(native[k],sd,n,ref+32,0)
                compare(n,(k,n,fx,'edge'))
                pixels+=n
    for k in range(3):
        setup(828,12,3312,32768,32768,65536,0,0,1.,0.)
        prepare()
        for n in (0,1,16,31,829):
            assert not call(kernel,sd,n,out+32,k),(k,n)
        assert not call(kernel,sd,128,out+32,3)
        assert not call(kernel,sd,128,src+4,k)
        assert not call(kernel,0,128,out+32,k)
        for x,y,dx in ((-1,32768,65536),(32768,0,65536),(32768,32768,65535),(800<<16,32768,65536)):
            setup(828,12,3312,x,y,dx,0,0,1.,0.)
            assert not call(kernel,sd,128,out+32,k)
        assert em.mem_read(out,4096)==guard
    print('PASS linked consecutive sampler',sum(cases.values())+54,'rows',pixels,'pixels exact, fallback and guards')
'''
namespace={'__file__':str(path),'__name__':'check62'}
exec(compile(src,str(path),'exec'),namespace)
if not __debug__:raise RuntimeError('Assertions required')
sys.argv=[str(path),'--linked','--stage',str(user['stage']),'--expect-sha256',user['library_pin']]
namespace['main']()
