"""Offline arm64e reference suite for z16f, before and after final link."""
import runpy, argparse, struct, random, sys, hashlib
from pathlib import Path
tools=Path(__file__).resolve().parent
root=tools.parent
e=runpy.run_path(str(tools/'manet-z16e-pixel-test.py'))
from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM
from unicorn.arm64_const import (UC_ARM64_REG_X0,UC_ARM64_REG_X30,UC_ARM64_REG_PC,UC_ARM64_REG_SP,
                                 UC_CPU_ARM64_MAX)
refs=[(0x1845a3258,480,'ac4e72b9254b25c706b34efc52c4016114e5ee2956a4e67c7a4a4c65de52c282'),
      (0x184598b98,504,'e3dc69fe9298aa711f6453df15182b62d54c8b139dcbe594d8ebb5e69d6659cd'),
      (0x184598d90,1068,'0cedb3e18b75de5f79106a37a61026982b6461b42d1bea204ddc4d34835be313')]
def test(stage,linked,quick,edge_cases=None):
    read=e['renderer_bytes']()
    for addr,n,pin in refs+[
        (0x1845ba5c8,244,'356304eff2d7c96de3517f2c0fb16471f385f5835f657557923a50bb68bf4386'),
        (0x1845655cc,80,'0103b161f155f26892faed9e7eb4cef96f8353343e9d9ef6cd30a21208a75a32'),
        (0x1846fd000,16,'99c9bee763a810c6bf3a568763a4f71be14362107d1395e96b3a83d70b7a7d40'),
        (0x1846fe9f4,36,'a328bfc9b0a725149aae0201554476187f84acde73f3a93ae958da5997cd451c')]:
        assert hashlib.sha256(read(addr,n)).hexdigest()==pin
    data,fn,parts=e['image'](stage/('libhakios26.dylib' if linked else 'pixelcheck.dylib'))
    em=Uc(UC_ARCH_ARM64,UC_MODE_ARM)
    em.ctl_set_cpu_model(UC_CPU_ARM64_MAX)
    code,done,stack=0x1000000,0x1200000,0x1800000
    bss,size,_=parts.get('__bss',(0,0,0))
    length=(max(len(data),bss+size)+4095)&~4095
    assert code+length<done
    em.mem_map(code,length)
    em.mem_write(code,data)
    em.mem_map(stack-0x10000,0x10000)
    for page in (0x184564000,0x184598000,0x1845a0000,0x1845b8000,0x1846fc000):
        em.mem_map(page,0x4000)
        em.mem_write(page,read(page,0x4000))
    # Model a constant thread-local runtime word for the system sampler.
    em.mem_map(0x1e0172000,4096)
    em.mem_write(0x1e0172190,struct.pack('<QQ',0x1e0172198,12345))
    native=[a for a,_,_ in refs]
    if linked:
        import capstone as cs
        display,syms,sections=e['image'](stage/'display.o')
        table=data.index(struct.pack('<III',0x459bad4,0x31c,0xce3160dc))
        base=parts['__text'][0]-sections['__text'][0]
        decoder=cs.Cs(cs.CS_ARCH_ARM64,cs.CS_MODE_ARM)
        decoder.detail=True
        for j,(addr,n,pin) in enumerate(refs):
            k=7+j
            entry=base+syms['_zc_ref'+str(k)]
            row=read(addr,n)
            h=2166136261
            for b in row:h=((h^b)*16777619)&0xffffffff
            assert struct.unpack_from('<III',data,table+12*k)==(addr-0x180000000,n,h)
            skip=4 if j else 0
            assert data[entry:entry+16]==row[skip:skip+16]
            ops=list(decoder.disasm(data[entry+16:entry+32],entry+16))
            assert [op.mnemonic for op in ops]==['adrp','add','ldr','br']
            address=ops[0].operands[1].imm+ops[1].operands[2].imm
            assert bss<=address<=bss+size-80 and ops[2].operands[1].mem.disp==k*8
            em.mem_write(code+address+8*k,struct.pack('<Q',addr+skip+16))
            native[j]=code+entry
    sd,info,v,dv,shape,q=range(0x2000000,0x2000600,0x100)
    tex,ref,out=0x3000000,0x4100000,0x4200000
    em.mem_map(sd,0x2000)
    em.mem_map(tex,0x40000)
    for a in (ref,out):em.mem_map(a,0x3000)
    rng=random.Random(53001606)
    em.mem_write(tex,rng.randbytes(0x40000))
    guard=b'\xd5'*0x3000
    def call(pc,*args):
        for k,x in enumerate(args):em.reg_write(UC_ARM64_REG_X0+k,x)
        em.reg_write(UC_ARM64_REG_SP,stack)
        em.reg_write(UC_ARM64_REG_X30,done)
        em.emu_start(pc,done,count=3000000)
        assert em.reg_read(UC_ARM64_REG_PC)==done and em.reg_read(UC_ARM64_REG_SP)==stack
        return em.reg_read(UC_ARM64_REG_X0)&0xffffffff
    def reset(n):
        for a in (ref,out):em.mem_write(a,guard)
        return len(guard)-4*n
    def check(off,diag):
        a,b=(em.mem_read(p,len(guard)) for p in (ref,out))
        if a!=b:
            i=(next(j for j in range(len(a)) if a[j]!=b[j])//4)*4
            raise AssertionError((diag,(i-off)//4,a[i:i+16].hex(),b[i:i+16].hex()))
        assert a[:off]==guard[:off]
    def lengths():
        return list(range(1,20 if quick else 257))+[256,828,2048]*(1 if quick else 12)
    if edge_cases is not None:
        errors=0
        for x,y,a,b,r,old,new in edge_cases:
            off=reset(32)
            m=[100,150,0,.5,1,0,0,1,a,b,r]
            em.mem_write(sd,struct.pack('<QI4xQQ16xB35x4f4xQ',info,0,v,dv,0,0,0,0,0,shape))
            em.mem_write(v+32,struct.pack('<2f',x,y))
            em.mem_write(dv+32,struct.pack('<2f',-.25,0))
            em.mem_write(shape,struct.pack('<11f',*m))
            em.mem_write(q,struct.pack('<19fI',x,y,-.25,0,0,0,0,0,*m,0))
            call(native[2],sd,32,ref+off,0)
            assert call(code+fn['_zf_distance'],q,32,out+off,1)==1
            assert struct.unpack('<h',em.mem_read(ref+off,2))[0]==new
            errors+=em.mem_read(ref,0x3000)!=em.mem_read(out,0x3000)
        return errors
    for kind in (0,1,2):
        pixels=0
        for j,n in enumerate(lengths()):
            off=reset(n)
            if not kind:
                w=rng.choice([1,2,8,13,64,156,828,2048])
                h=rng.choice([1,2,8])
                pitch=w*8+rng.choice([0,8,16])
                start=tex+0x40000-h*pitch
                coords=[rng.randrange(-65536,w<<16),rng.choice([65536,12533,-42653,0,78921]),
                        rng.randrange(-32768,h<<16),rng.choice([0,0,27,-131])]
                em.mem_write(info,struct.pack('<QQQIIII',start,0,pitch,w,h,(w<<16)-1,(h<<16)-1))
                em.mem_write(sd,struct.pack('<Q44x4i',info,*coords))
                call(native[0],sd,n,ref+off,0)
                assert call(code+fn['_zf_half'],sd,n,out+off)==1
                diag=(kind,n,w,h,coords)
            else:
                idx=j%4
                m=[rng.uniform(.25,160),rng.uniform(.25,200),0,rng.random(),
                   rng.uniform(-2,2),rng.uniform(-2,2),rng.uniform(-2,2),rng.uniform(-2,2),
                   rng.random(),rng.random(),rng.uniform(.02,45)]
                p=[rng.uniform(-200,150),rng.uniform(-200,200)]
                step=[rng.choice([1,.33,-1.01,.57]),rng.choice([0,0,.02,-.56])]
                if j%5==0:p=[-m[0],-m[1]];step=[1,0]
                if j%9==0:p=[0,0];m[3]=0
                if j%11==0:m[3]=1
                mode=(0,5,4)[j%3]
                bounds=[-125.,-70.,180.,100.]
                em.mem_write(sd,struct.pack('<QI4xQQ16xB35x4f4xQ',info,idx,v,dv,mode,*bounds,shape))
                em.mem_write(v+32+8*idx,struct.pack('<2f',*p))
                em.mem_write(dv+32+8*idx,struct.pack('<2f',*step))
                em.mem_write(shape+48*idx,struct.pack('<11f',*m))
                em.mem_write(q,struct.pack('<19fI',*p,*step,*bounds,*m,mode))
                call(native[kind],sd,n,ref+off,0)
                assert call(code+fn['_zf_distance'],q,n,out+off,kind-1)==1
                diag=(kind,n,p,step,m,mode)
            check(off,diag)
            pixels+=n
        print(('RGBAh','rectangle','supercircle')[kind],pixels,'pixels exact',flush=True)
    # All half encodings, all four channels including signed zero, subnormals and NaN.
    if not quick:
        for i in range(0,65536,2048):
            n=2048
            off=reset(n)
            em.mem_write(tex,b''.join(struct.pack('<4H',k,k^32767,k^32768,k^65535) for k in range(i,i+n)))
            em.mem_write(info,struct.pack('<QQQIIII',tex,0,n*8,n,1,(n<<16)-1,65535))
            em.mem_write(sd,struct.pack('<Q44x4i',info,32768,65536,32768,0))
            call(native[0],sd,n,ref+off,0)
            assert call(code+fn['_zf_half'],sd,n,out+off)==1
            check(off,('half',i))
        print('65536 half encodings OK')
    # The cheap prefilter is not the authority for acceptance. Check all
    # lanes, including the last byte at a guard page, before the full mixed
    # row checks exercised in the separate transport test.
    addr=tex+0x40000-1024
    opaque=bytearray(b'\x7f\x33\x55\xff'*256)
    for i in range(256):
        for alpha in (0,1,127,254,255):
            opaque[4*i+3]=alpha
            em.mem_write(addr,bytes(opaque))
            assert call(code+fn['_zf_candidate'],addr)==int(0<alpha<255)
        opaque[4*i+3]=0
    print('1280 alpha candidate positions and thresholds OK')
    for n in lengths():
        k=4*n
        a=tex+0x20000-k
        b=tex+0x40000-k
        x,y=rng.randbytes(k),rng.randbytes(k)
        em.mem_write(a,x);em.mem_write(b,y)
        expect=bytes(min(255,x[j]+(y[j]*(255-x[j|3])+127)//255) for j in range(k))
        for alias in (0,1,2):
            off=reset(n)
            if alias:em.mem_write(out+off,(x,y)[alias-1])
            call(code+fn['_zf_over'],out+off if alias==1 else a,out+off if alias==2 else b,out+off,n)
            assert em.mem_read(out,0x3000)==guard[:off]+expect
    reset(0)
    for n in (0,2049):
        assert not call(code+fn['_zf_half'],sd,n,out)
        assert not call(code+fn['_zf_distance'],q,n,out,0)
    em.mem_write(info,struct.pack('<QQQIIII',tex,0,128,16,1,1048575,65535))
    assert not call(code+fn['_zf_half'],sd,12,tex)
    assert not call(code+fn['_zf_distance'],q,64,out,2)
    assert em.mem_read(out,0x3000)==guard
    print('Sover tails, exact alias and refusal guards OK',flush=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--linked',action='store_true')
    cli.add_argument('--quick',action='store_true')
    cli.add_argument('--stage',type=Path,default=root/'out/z16f-parts')
    args=cli.parse_args()
    if not __debug__:raise ValueError('checks require assertions')
    test(args.stage,args.linked,args.quick)
    if not args.quick:
        sys.argv=[sys.argv[0],'--stage',str(args.stage)]+(['--linked'] if args.linked else [])
        e['main']()
