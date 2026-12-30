"""Offline differential render tests. Use only the local 24B119 cache and z16c build."""
from pathlib import Path
from hashlib import sha256
import random,struct,sys
from collections import Counter
from manet_sigbus import Cache,DEFAULT_DIR,CACHE

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'out/z16c-emulator'))
from unicorn import Uc,UC_ARCH_ARM64,UC_MODE_ARM
from unicorn.arm64_const import UC_ARM64_REG_X0,UC_ARM64_REG_X30,UC_ARM64_REG_SP,UC_ARM64_REG_PC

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
    data=(root/'out/z16c-parts'/binary).read_bytes()
    pos=32
    funcs={}
    for _ in range(struct.unpack_from('<I',data,16)[0]):
        cmd,n=struct.unpack_from('<II',data,pos)
        if cmd==2:
            off,count,strings,_=struct.unpack_from('<4I',data,pos+8)
            for j in range(count):
                k,_,_,_,addr=struct.unpack_from('<IBBHQ',data,off+j*16)
                funcs[data[strings+k:data.index(0,strings+k)].decode()]=addr
        pos+=n
    return data,funcs

def main():
    read=renderer_bytes()
    em=Uc(UC_ARCH_ARM64,UC_MODE_ARM)
    linked='--linked' in sys.argv
    obj,fn=image('libhakios26.dylib' if linked else 'pixelcheck.dylib')
    code,done,stack=0x1000000,0x1200000,0x1800000
    em.mem_map(code,0x54000)
    em.mem_write(code,obj)
    native=[x[0] for x in renderers]
    if linked:
        # Re-run the same workload with the exact linked pixel kernels and
        # the seven renderer-specific native fallbacks from the RAM dylib.
        import capstone as cs
        assert sha256(obj).hexdigest()=='1f26a5553db1d4562b06511c430823a6debae0af7bfe6f3139eda71ff4b4d5fe'
        table=obj.index(struct.pack('<III',0x459bad4,0x31c,0xce3160dc))
        _,layout=image('display.o')
        decoder=cs.Cs(cs.CS_ARCH_ARM64,cs.CS_MODE_ARM)
        decoder.detail=True
        for k,(addr,count,pin) in enumerate(renderers):
            cached=read(addr,count)
            check=2166136261
            for c in cached:check=((check^c)*16777619)&0xffffffff
            assert (addr-0x180000000,count,check)==struct.unpack_from('<3I',obj,table+12*k)
            entry=0x6b50+layout['_zc_ref'+str(k)]-layout['_zc_ref0']
            prefix=entry+(20 if k==5 else 16)
            if k!=5:
                i=0 if k==6 else 4
                assert obj[entry:prefix]==cached[i:i+16]
            operands=list(decoder.disasm(obj[prefix:prefix+16],prefix))
            assert [op.mnemonic for op in operands]==['adrp','add','ldr','br']
            block=int(operands[0].op_str.split('#')[-1],0)+int(operands[1].op_str.split('#')[-1],0)
            assert block==0x1c280 and operands[2].operands[1].mem.disp==8*k
            em.mem_write(code+block+8*k,struct.pack('<Q',addr+(16 if k==6 else 20)))
            native[k]=code+entry
        print('Linked 24B119 graphics entries and native row returns verified')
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
        em.emu_start(pc,done,count=150000)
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
    def setup(w,h,pitch,x,y,dx,dy,mode,weight,dweight):
        em.mem_write(info,struct.pack('<QQQIIIIff',src,0,pitch,w,h,(w<<16)-1,(h<<16)-1,1/w,1/h))
        em.mem_write(sd,struct.pack('<QQQQ16xIiiii16x4f',info,0,v,dv,mode,x,dx,y,dy,0.11,0.04,0.817,0.95))
        em.mem_write(v,struct.pack('<12xf',weight))
        em.mem_write(dv,struct.pack('<12xf',dweight))
    hits=Counter()
    pixels=0
    for variant in range(5):
        edge=variant in (0,2,4)
        bpp=1 if variant>=3 else 4
        for i in range(512):
            n=rng.choice((16,24,32,64,128,192,248,256))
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
                    mode=rng.choice((0,0,5,3))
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
            setup(w,h,pitch,x,y,dx,dy,mode,weight,dw)
            prepare()
            flags=call(code+fn['_zc_pixels'],sd,n,out+32,variant)
            if not flags:
                assert bytes(em.mem_read(out,4096))==guard
                hits[variant,'skip']+=1
                continue
            call(native[variant],sd,n,ref+32,0)
            compare(n,(variant,i,n,w,h,x,y,dx,dy,mode,weight))
            hits[variant,flags]+=1
            pixels+=n
        assert sum(t for (k,key),t in hits.items() if k==variant and key!='skip')>=300
    for n,mode,dw,kind,to in ((255,0,0,1,out),(128,1,0,0,out),(128,0,0.1,0,out),
                               (16,0,0,0,src),(257,0,0,0,out),(8,0,0,0,out)):
        setup(128,10,512,0,0,65536,0,mode,1,dw)
        before=bytes(em.mem_read(to,4096))
        assert not call(code+fn['_zc_pixels'],sd,n,to+32,kind)
        assert bytes(em.mem_read(to,4096))==before
    print('samplers',hits,'pixels',pixels,flush=True)
    # Last column, narrow textures, malformed repeat parameters and extreme steps.
    for width in (1,2,4,7,8,15):
        for variant in (0,2,4):
            prepare()
            setup(width,1,4*width,2<<16,0,-65536,0,0,1.,0.)
            flag=call(code+fn['_zc_pixels'],sd,32,out+32,variant)
            if variant==4:
                assert not flag and bytes(em.mem_read(out,4096))==guard
            else:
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
    identity=[float(j in (0,5,10,15)) for j in range(20)]
    for i in range(384):
        n=rng.choice((16,36,64,128,256));prepare()
        values=identity if i==0 else [rng.uniform(-1.2,1.2) for _ in range(20)]
        em.mem_write(info,struct.pack('<20f',*values))
        rgba=bytes([0]*4+[1,1,0,1]+[255]*4)+rng.randbytes(4*n-12)
        em.mem_write(src,rgba)
        if i%2:
            em.mem_write(ref+32,rgba);em.mem_write(out+32,rgba)
        assert call(code+fn['_zc_matrix'],out+32,out+32 if i%2 else src,n,info)==1
        call(native[5],ref+32,ref+32 if i%2 else src,n,info)
        compare(n,('matrix',i))
        pixels+=n
    print('384 color matrix rows, alias, guards, unsupported cases OK. Total BGRA pixels',pixels)
if __name__=='__main__':main()
