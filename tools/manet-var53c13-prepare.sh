#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
bash "$root/tools/manet-var53c12-prepare.sh" "$1"
for f in manet-var53b5y.h manet-var53c1-ring.h; do
    cmp "$HOME/manet-build/var53c12-clean/hk/drivers/board/$f" "$1/$f"
done
python3 -B - "$1" <<'PY'
from pathlib import Path
import sys
d=Path(sys.argv[1])
def edit(p,pairs):
    s=p.read_text()
    for a,b in pairs:
        assert a in s,a
        s=s.replace(a,b)
    p.write_text(s)
edit(d/'manet-var53b5y.h',[
 ('c11_va[2];','c11_va[3];'),('0x34000u','0x84000u'),('j<2;j++','j<3;j++'),
 ('46+j*2','46+j*28'),('i<2048;i++)((uint32_t *)c11_va','i<28672;i++)((uint32_t *)c11_va'),
 ('i<1664','i<26624'),('c12 surfaces=2 width=828','c13 surfaces=3 width=828 rows=32'),
 ('page>=50','page>=130'),('c11_va[(page-46)/2]+(page&1)*4096','c11_va[(page-46)/28]+((page-46)%28)*4096'),
 ('1536+78','1536+158'),('i<50;i++','i<130;i++'),('i<14;i++','i<94;i++'),('leaves=36','leaves=116')])
edit(d/'manet-var53c.h',[('pages=36','pages=116')])
if d==Path('hk/drivers/board'):
    p=d.parent/'iokit/MiniIOMobileFramebuffer.cpp'
    assert p.read_bytes()==(Path.home()/'manet-build/var53c12-clean'/p).read_bytes()
    s=p.read_text()
    i=s.index('static MiniIOSurface *c12Surf')
    pre,s=s[:i],s[i:]
    for a,b in [('c12Surf[2];','c12Surf[3];'),('slot>1','slot>2'),('828,4,','828,36,'),('height!=4','height!=36'),
        ('holds(0,8192)','holds(0,114688)'),('i<2048','i<28672'),('i<1664','i<26624')]:
        assert a in s
        s=s.replace(a,b)
    p.write_text(pre+s)
p=d/'manet-var53c1-ring.h'
s=p.read_text()
s=s.replace('static bool c1_submit','static __attribute__((noinline)) bool c13_kick',1)
i=s.index('#ifdef B53_HOST\n    c1_emulate')
j=s.index('    bool done=false;',i)
s=s[:i]+'''    return true;
}
static bool c13_wait(struct b5f_state *a,unsigned pos,unsigned fence,unsigned *tries)
{
    volatile uint32_t *gx=x5_gx,*ptr=c53_result;
#ifdef B53_HOST
    c1_emulate(gx,ptr,(uint32_t *)(y5_base+36*4096),pos,fence);
#endif
'''+s[j:]
i=s.index('    if(copy)hakios_say')
s=s[:i]+'''    if(tries)*tries=polls;
'''+s[s.index('    if(!x5_access(a))',i):]
i=s.index('static unsigned c6_direct')
s=s[:i]+'''static bool c1_submit(struct b5f_state *a,unsigned pos,unsigned fence)
{
    return c13_kick(a,pos,fence) && c13_wait(a,pos+5,fence,NULL);
}
static void c13_sync(volatile uint32_t *p)
{
#ifndef B53_HOST
    for(unsigned i=0;i<28672;i+=16)__asm__ volatile("dc civac, %0"::"r"(p+i):"memory");
#else
    (void)p;
#endif
    b53_fence(NULL);
}
'''+s[i:]
s=s.replace('/* Two 828-pixel rows','/* 32 828-pixel rows').replace('src=c53_result+256','src=(volatile uint32_t *)c11_va[2]')
s=s.replace('y<2;y++','y<32;y++').replace('0x61048400','0x61082000').replace('pos+193>4096','pos+283>8192')
s=s.replace('0x10000+827','0x1f0000+827').replace('0x10000+(j','0x1f0000+(j')
i=s.index('        c6a_copy(ring+pos')
j=s.index('        unsigned match=',i)
s=s[:i]+'''        for(unsigned chunk=0;chunk<16;chunk++){
            c6a_copy(ring+pos,0x61082000+6656*chunk,0x6104a000+114688*(f&1)+6656*chunk);
            ring[pos+1]=1664;
            pos+=6;
        }
        if(!c13_kick(a,pos,seq))return false;
        unsigned seen=c53_result[1],tries=0;
#ifdef B53_HOST
        unsigned ready=seen==seq;
#else
        unsigned ready=manet_c12_poll(seq);
#endif
        if((seen!=seq-1 && seen!=seq) || (ready && seen!=seq && c53_result[1]!=seq))return false;
        /* Prepare the first expected row while the copy is outstanding. */
        unsigned rowhash=2166136261u;
        for(unsigned i=0;i<828;i++)
            rowhash=(rowhash^(i>=x && i<x+64?colors[1]:colors[0]))*16777619u;
        bool ok=c13_wait(a,pos+5,seq,&tries);
        hakios_say("manet-gpu: c13 async=%u slot=%u seen=%u ready=%u polls=%u ok=%u\\n",
            seq,f&1,seen,ready,tries,(unsigned)ok);
        if(!ok || !c53_ready(a))return false;
        pos+=5;
        c13_sync(src);
        c13_sync(dst);
'''+s[j:]
s=s.replace('i<1664','i<26624').replace('y && col==827','y==31 && col==827')
s=s.replace('for(unsigned i=1664;i<2048;i++)extra+=dst[i]!=0xc1100000u+i;', '''for(unsigned i=26624;i<28672;i++){
            extra+=dst[i]!=0xc1100000u+i;
            extra+=src[i]!=0xc1100000u+i;
        }''')
s=s.replace('!=1656','!=26496').replace('pad!=8','pad!=128').replace('c12 frame=','c13 frame=')
i=s.index('        if(match!=26496',s.index('c13 frame='))
s=s[:i]+s[s.index('    }\n    return true;',i):]
s=s.replace('            h=(h^want)*16777619u;', '            h=(h^want)*16777619u;\n            if(i==827 && h!=rowhash)return false;')
p.write_text(s)
PY
