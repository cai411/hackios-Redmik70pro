"""Exercise z16e against the installed 24B119 row implementations, offline."""
from pathlib import Path
from hashlib import sha256
import argparse,random,struct,sys
from collections import Counter
from manet_sigbus import Cache,DEFAULT_DIR,CACHE

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'out/z16c-emulator'))
from unicorn import Uc,UC_ARCH_ARM64,UC_MODE_ARM
from unicorn.arm64_const import (UC_CPU_ARM64_MAX,UC_ARM64_REG_X0,UC_ARM64_REG_X30,
                                 UC_ARM64_REG_SP,UC_ARM64_REG_PC)

renderers=[
(0x18459bad4,0x31c,'f054c3cc75241d306f1b919c1366c3f2be62fe539ae0e7ff2a2a49fac783ccca'),
(0x18459b73c,0xb4,'7d3f93f52757ae43c496e781d9f4ad20f21c800f02a105a769567218a11166e4'),
(0x18459b8a8,0x108,'9d32464716f862546af43c41b1c3ae4999629bbac96be7cf14ec6f9641aecab2'),
(0x1845a0620,0xd8,'c2f740775d43242883246c3312a11765ab6e82d583cd3ae2243488638161c4ba'),
(0x1845a07d4,0x12c,'b0cede5b6a69319304835fb8becb49990de81efdb2a18729684fdf5bd2878085'),
(0x1845b3760,0x12c,'e989c41db416d3bd3713293a111784cdb6fa64318fa503dcbff5f3d3a66c3401'),
(0x1845b075c,0x78,'eee8685714e8036163dd80bf67860ed9ec8eeb5c5ee9374df0249d243a1bc884')]
def renderer_bytes():
    cache=Cache(DEFAULT_DIR)
    assert cache.symbol_uuid.hex()=='b871570af7753d3cba3b356642c77d42'
    def read(addr,n):
        suffix,off=cache.locate(addr)
        with (DEFAULT_DIR/(CACHE+suffix)).open('rb') as f:
            f.seek(off)
            return f.read(n)
    for addr,n,pin in renderers:
        assert sha256(read(addr,n)).hexdigest()==pin
    return read

def image(binary):
    data=binary.read_bytes()
    pos=32
    funcs,sections={},{}
    for _ in range(struct.unpack_from('<I',data,16)[0]):
        cmd,n=struct.unpack_from('<II',data,pos)
        if cmd==0x19: # LC_SEGMENT_64
            for i in range(struct.unpack_from('<I',data,pos+64)[0]):
                start=pos+72+80*i
                name=data[start:start+16].rstrip(b'\0').decode()
                sections[name]=struct.unpack_from('<QQI',data,start+32)
        if cmd==2:
            off,count,strings,_=struct.unpack_from('<4I',data,pos+8)
            for j in range(count):
                k,_,_,_,addr=struct.unpack_from('<IBBHQ',data,off+j*16)
                funcs[data[strings+k:data.index(0,strings+k)].decode()]=addr
        pos+=n
    return data,funcs,sections

def main():
    read=renderer_bytes()
    em=Uc(UC_ARCH_ARM64,UC_MODE_ARM)
    em.ctl_set_cpu_model(UC_CPU_ARM64_MAX)
    parser=argparse.ArgumentParser()
    parser.add_argument('--linked',action='store_true')
    parser.add_argument('--stage',type=Path,default=root/'out/z16e-parts')
    parser.add_argument('--expect-sha256')
    args=parser.parse_args()
    if not __debug__: raise RuntimeError('run without -O')
    obj,fn,sections=image(args.stage/('libhakios26.dylib' if args.linked else 'pixelcheck.dylib'))
    digest=sha256(obj).hexdigest()
    if args.expect_sha256: assert digest==args.expect_sha256
    print('ARM64e pixel test image sha256',digest,flush=True)
    text,size,offset=sections['__text']
    assert text==offset
    assert all(text<=fn[k]<text+size for k in ('_zd_pixels','_zc_pixels','_zc_matrix'))
    code,done,stack=0x1000000,0x1200000,0x1800000
    bss,bss_size,_=sections.get('__bss',(0,0,0))
    mapped=(max(bss+bss_size,len(obj))+4095)&~4095
    assert code+mapped<done
    em.mem_map(code,mapped)
    em.mem_write(code,obj)
    native=[x[0] for x in renderers]
    if args.linked:
        # Re-run the same workload with the exact linked pixel kernels and
        # the seven renderer-specific native fallbacks from the RAM dylib.
        import capstone as cs
        table=obj.index(struct.pack('<III',0x459bad4,0x31c,0xce3160dc))
        # display.o is first in the link order. The assembler labels are
        # local and stripped from the dylib, so use their section offsets.
        display,layout,parts=image(args.stage/'display.o')
        base,_,first=parts['__text']
        decoder=cs.Cs(cs.CS_ARCH_ARM64,cs.CS_MODE_ARM)
        decoder.detail=True
        cont=None
        for k,(addr,count,pin) in enumerate(renderers):
            cached=read(addr,count)
            check=2166136261
            for c in cached:check=((check^c)*16777619)&0xffffffff
            assert (addr-0x180000000,count,check)==struct.unpack_from('<3I',obj,table+12*k)
            entry=text+layout['_zc_ref'+str(k)]-base
            prefix=entry+(20 if k==5 else 16)
            assert obj[entry:prefix]==display[first+entry-text:first+prefix-text]
            if k!=5:
                i=0 if k==6 else 4
                assert obj[entry:prefix]==cached[i:i+16]
            operands=list(decoder.disasm(obj[prefix:prefix+16],prefix))
            assert [op.mnemonic for op in operands]==['adrp','add','ldr','br']
            block=operands[0].operands[1].imm+operands[1].operands[2].imm
            if cont is None:cont=block
            assert block==cont and bss<=block<=bss+bss_size-56 and block%8==0
            assert operands[2].operands[1].mem.disp==8*k
            em.mem_write(code+block+8*k,struct.pack('<Q',addr+(16 if k==6 else 20)))
            native[k]=code+entry
        print('Linked 24B119 graphics entries and native row returns verified',
              hex(text+layout['_zc_ref0']-base),hex(cont))
    em.mem_map(stack-0x10000,0x10000)
    for page in (0x184598000,0x1845a0000,0x1845b0000,0x1846fc000):
        em.mem_map(page,16384)
        em.mem_write(page,read(page,16384))
    sd,info,v,dv=0x2000000,0x2000200,0x2000300,0x2000400
    src,ref,out=0x3000000,0x4100000,0x4200000
    em.mem_map(sd,0x2000)
    em.mem_map(src,0x40000)
    for p in (ref,out): em.mem_map(p,0x1000)
    rng=random.Random(530016)
    em.mem_write(src,rng.randbytes(0x40000))
    guard=b'\x5a'*0x1000
    def call(pc,*args):
        for k,a in enumerate(args): em.reg_write(UC_ARM64_REG_X0+k,a)
        em.reg_write(UC_ARM64_REG_SP,stack)
        em.reg_write(UC_ARM64_REG_X30,done)
        em.emu_start(pc,done,count=750000)
        assert em.reg_read(UC_ARM64_REG_PC)==done
        assert em.reg_read(UC_ARM64_REG_SP)==stack
        return em.reg_read(UC_ARM64_REG_X0)
    def compare(n,desc):
        a=em.mem_read(ref,0x1000);b=em.mem_read(out,0x1000)
        if a!=b:
            at=next(i for i,(x,y) in enumerate(zip(a,b)) if x!=y)
            raise ValueError((desc,at,a[at:at+16].hex(),b[at:at+16].hex()))
        assert b[:32]==guard[:32] and b[32+4*n:]==guard[32+4*n:]
    def prepare():
        em.mem_write(ref,guard);em.mem_write(out,guard)
    def setup(w,h,pitch,x,y,dx,dy,mode,weight,dweight,texture=src,fx=65535,fy=65535):
        em.mem_write(info,struct.pack('<QQQIIIIff',texture,0,pitch,w,h,
                                     ((w-1)<<16)+fx,((h-1)<<16)+fy,1/w,1/h))
        em.mem_write(sd,struct.pack('<QQQQ16xIiiii16x4f',info,0,v,dv,mode,x,dx,y,dy,0.11,0.04,0.817,0.95))
        em.mem_write(v,struct.pack('<12xf',weight))
        em.mem_write(dv,struct.pack('<12xf',dweight))
    hits=Counter()
    pixels=0
    for variant in range(5):
        edge=variant in (0,2,4)
        bpp=1 if variant>=3 else 4
        for i in range(768):
            n=rng.randint(1,256) if i>=512 else rng.choice((16,24,32,64,128,192,248,256))
            w=rng.choice((16,17,19,64,256,828,1024,2048)) if edge else 828
            h=rng.choice((1,3,9,19)) if edge else 16
            pitch=w*bpp+rng.choice((0,4,12,16))
            dx=rng.choice((0,1,32768,65535,65536,65537,101323,128449,128450,128451,rng.randrange(1,115000)))
            dy=0
            mode=0;weight=1.;dw=0.
            if edge:
                x=rng.randrange(-50<<16,(w+20)<<16)
                y=rng.randrange(-1<<16,(h+1)<<16)
                if variant==0:
                    mode=rng.choice((0,0,5,3,4,1))
                    weight=rng.choice((1.,0.5,1.7,3.14159,0.9999))
                    if i%7==0:dy=rng.randint(-500,500)
                    if i%11==0:dw=rng.choice((0.0003,-0.00012))
                elif variant==2 and i%7==0:dx=-dx
            else:
                x=rng.randrange(32768,200<<16)
                y=rng.randrange(32768,14<<16)
            if i<40:
                x=32768+i*256; y=32768+(i%4)*16384;dx=65536
                if variant==0:weight=1.;mode=0
            setup(w,h,pitch,x,y,dx,dy,mode,weight,dw,
                  fx=65535 if i%2 else rng.randrange(65536),
                  fy=65535 if i%3 else rng.randrange(65536))
            prepare()
            flags=call(code+fn['_zd_pixels'],sd,n,out+32,variant)
            assert flags in (1,2,3),(flags,variant,i,n,w,h)
            call(native[variant],sd,n,ref+32,0)
            compare(n,(variant,i,n,w,h,x,y,dx,dy,mode,weight))
            hits[variant,flags]+=1
            pixels+=n
        assert sum(t for (k,key),t in hits.items() if k==variant)==768
    for reason,n,mode,dw,kind,to,step in (
        (6,255,0,0,1,out,65536),(3,128,2,0,0,out,65536),(3,128,6,0,0,out,65536),
        (4,128,0,0.1,0,out,65536),(2,16,0,0,0,src,65536),(1,257,0,0,0,out,0),
        (1,0,0,0,0,out,0),(5,16,0,0,0,out,1<<30),(7,8,0,0,5,out,0)):
        setup(128,10,512,0,0,step,0,mode,1,dw)
        before=bytes(em.mem_read(to,4096))
        assert call(code+fn['_zd_pixels'],sd,n,to+32,kind)&0xffffffff==(-reason)&0xffffffff
        assert not call(code+fn['_zc_pixels'],sd,n,to+32,kind)
        assert bytes(em.mem_read(to,4096))==before
    print('samplers',hits,'pixels',pixels,flush=True)
    # Last column, narrow textures, malformed repeat parameters and extreme steps.
    for width in (1,2,4,7,8,15):
        for variant in (0,2,4):
            prepare()
            setup(width,1,4*width,2<<16,0,-65536,0,0,1.,0.)
            flag=call(code+fn['_zc_pixels'],sd,32,out+32,variant)
            assert flag
            call(native[variant],sd,32,ref+32,0)
            compare(32,('narrow',width,variant))
            pixels+=32
    for offset in (84,88,92,96):
        prepare()
        setup(16,3,64,0,0,10000,0,3,1.,0.)
        em.mem_write(sd+offset,struct.pack('<f',float('nan')))
        assert not call(code+fn['_zc_pixels'],sd,16,out+32,0)
        assert bytes(em.mem_read(out,4096))==guard
    setup(16,3,64,0,0,1<<30,0,0,1.,0.)
    assert not call(code+fn['_zc_pixels'],sd,16,out+32,0)
    # Sweep every supported length, including incomplete vectors. Right-align
    # each input and output against an unmapped page to detect read overruns.
    modes=Counter()
    for n in range(1,257):
        for variant,mode in [(0,k) for k in (0,1,3,4,5)]+[(k,0) for k in range(1,5)]:
            w,h=n+2,2
            pitch=w*(1 if variant>=3 else 4)
            phase=(n%4)*16384
            x=32768+phase
            if mode==1:x=-x
            setup(w,h,pitch,x,32768+phase,65536,0,mode,1.,0.,src+0x40000-pitch*h,
                  (n*239)%65536,0)
            if mode==5:
                em.mem_write(sd+84,struct.pack('<4f',0.,0.,1.,1.))
            prepare()
            right=4096-4*n
            flag=call(code+fn['_zd_pixels'],sd,n,out+right,variant)
            assert flag in (1,2,3)
            call(native[variant],sd,n,ref+right,0)
            assert em.mem_read(out,4096)==em.mem_read(ref,4096),(variant,n,mode)
            assert em.mem_read(out,right)==guard[:right]
            modes[variant,mode]+=1
            pixels+=n
    print('All row lengths 1..256, guard pages, fractional extents',modes,flush=True)
    # Clamp, table width, and conversion boundaries. End the final unpadded
    # source row on the last mapped byte, exercising both adjacent taps.
    edge_cases=0
    for width in (1,2,7,8,15,16,17,255,256,257,828,4096,8192):
        for variant,mode in ((0,0),(0,1),(0,3),(0,4),(0,5),(2,0),(4,0)):
            pitch=width*(1 if variant==4 else 4)
            limit=(width-1)<<16
            for fx in (0,1,32767,32768,65534,65535):
                n=rng.choice((1,2,3,4,5,7,8,9,15,16,31,60,127,253,254,255,256))
                dx=rng.choice((-65536,0,32768,65536,128450,128451))
                x=limit+32768-(n-1)*dx+rng.choice((-257,-1,0,1,255,256))
                setup(width,2,pitch,x,98303,dx,0,mode,1.,0.,src+0x40000-2*pitch,fx,fx)
                prepare()
                flag=call(code+fn['_zd_pixels'],sd,n,out+32,variant)
                assert flag in (1,2,3)
                call(native[variant],sd,n,ref+32,0)
                compare(n,('edge',width,variant,mode,fx,x,n,dx))
                edge_cases+=1
                pixels+=n
    for offset,value,reason in ((52,1<<30,5),(64,1<<30,5)):
        setup(16,3,64,0,0,1<<28 if offset==52 else 1,0,0,1.,0.)
        em.mem_write(sd+offset,struct.pack('<I',value))
        prepare()
        assert call(code+fn['_zd_pixels'],sd,16,out+32,0)&0xffffffff==(-reason)&0xffffffff
        assert em.mem_read(out,4096)==guard
    setup(16,3,64,0,0,1,0,0,1.,0.,fx=0)
    em.mem_write(info+24,struct.pack('<I',15))
    assert call(code+fn['_zd_pixels'],sd,16,out+32,0)&0xffffffff==(-6)&0xffffffff
    assert em.mem_read(out,4096)==guard
    print('Unpadded texture and clamp cases',edge_cases,flush=True)
    # Full-length projected spans end at an unmapped page. Separate buffers
    # avoid weakening any of the original 256-pixel guard tests.
    ext=0x4500000
    for a in (ext,ext+0x8000):
        em.mem_map(a,0x3000)
    long_count=0
    long_pixels=0
    rng2=random.Random(53001605)
    lengths=list(range(257,2049))+[828,828,828,827,829,1440,1792,2048]*64
    guard_long=b'X'*0x3000
    for j,n in enumerate(lengths):
        w=rng2.choice([1,7,8,13,256,828,1440,2048,4096])
        h=rng2.choice([1,2,4,8])
        stride=w*4+rng2.choice([0,4,8])
        step=rng2.choice([0,35001,65536,65535,65537,128450,145123,-51111])
        dy=rng2.choice([0,0,0,-133,412])
        dw=rng2.choice([0.,0.,0.,0.00007,-0.00003])
        weight=rng2.choice([1.,1.25,0.717])
        x=rng2.randrange(-50000,w<<16)
        y=rng2.randrange(-8192,h<<16)
        if j%5==0:
            w=max(w,2048);stride=w*4;weight=1.;step=65536;x=32768+(j%4)*8192;dy=dw=0
        setup(w,h,stride,x,y,step,dy,5,weight,dw,src+0x40000-stride*h)
        if j%5==0:
            em.mem_write(sd+84,struct.pack('<4f',0.,0.,1.,1.))
        for a in (ext,ext+0x8000):em.mem_write(a,guard_long)
        to=ext+0x3000-4*n
        flag=call(code+fn['_zd_pixels'],sd,n,to,0)
        assert flag in (1,3), (j,n,flag)
        call(native[0],sd,n,to+0x8000,0)
        assert em.mem_read(ext,0x3000)==em.mem_read(ext+0x8000,0x3000),(j,n,w,h,x,y,step,dy,weight,dw)
        assert em.mem_read(ext,to-ext)==guard_long[:to-ext]
        long_count+=1;long_pixels+=n
    for n,k,mode in [(2049,0,5),(257,1,5),(828,0,3),(828,4,0)]:
        setup(828,2,3312,0,0,65536,0,mode,1.,0.)
        em.mem_write(ext,guard_long)
        assert call(code+fn['_zd_pixels'],sd,n,ext,k)&0xffffffff==0xffffffff
        assert em.mem_read(ext,len(guard_long))==guard_long
    print('Mode 5 lengths 257..2048, long rows',long_count,'pixels',long_pixels,flush=True)
    pixels+=long_pixels
    identity=[float(j in (0,5,10,15)) for j in range(20)]
    for i in range(384):
        n=i+1 if i<256 else rng.choice((16,36,64,128,256))
        prepare()
        values=identity if i==0 else [rng.uniform(-1.2,1.2) for _ in range(20)]
        em.mem_write(info,struct.pack('<20f',*values))
        rgba=(bytes([0]*4+[1,1,0,1]+[255]*4)+rng.randbytes(max(0,4*n-12)))[:4*n]
        last=src+0x40000-4*n
        em.mem_write(last,rgba)
        right=4096-4*n
        if i%2:
            em.mem_write(ref+right,rgba);em.mem_write(out+right,rgba)
        assert call(code+fn['_zc_matrix'],out+right,out+right if i%2 else last,n,info)==1
        call(native[5],ref+right,ref+right if i%2 else last,n,info)
        assert em.mem_read(out,4096)==em.mem_read(ref,4096),('matrix',i)
        assert em.mem_read(out,right)==guard[:right]
        pixels+=n
    for n,source,matrix in ((257,src,info),(0,src,info),(32,out+36,info),(32,src,out+32)):
        prepare()
        assert not call(code+fn['_zc_matrix'],out+32,source,n,matrix)
        assert em.mem_read(out,4096)==guard
    print('384 color matrix rows, alias, guards, unsupported cases OK. Total BGRA pixels',pixels)
if __name__=='__main__':main()
