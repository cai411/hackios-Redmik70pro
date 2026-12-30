#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
bash "$root/tools/manet-var53c11-prepare.sh" "$1"
for f in manet-var53b5y.h manet-var53c1-ring.h; do
    cmp "$HOME/manet-build/var53c11-clean/hk/drivers/board/$f" "$1/$f"
done
python3 -B - "$1" "$root/tools" <<'PY'
from pathlib import Path
import sys
d,t=map(Path,sys.argv[1:])
p=d/'manet-var53b5y.h'
s=p.read_text()
a=s.index('static vm_offset_t c11_va;')
b=s.index('static bool y5_reserve')
s=s[:a]+'''static vm_offset_t c11_va[2];
#ifndef B53_HOST
extern uintptr_t manet_c12_create(unsigned);
extern unsigned manet_c12_swap(volatile uint32_t *,unsigned,unsigned *,unsigned);
extern unsigned manet_c12_poll(unsigned);
#else
static unsigned manet_c12_swap(volatile uint32_t *done,unsigned seq,unsigned *digest,unsigned commit)
{
    if(!commit)return *done==seq-1 && !*digest?2:0;
    unsigned h=2166136261u;
    for(unsigned i=0;i<1664;i++)h=(h^((uint32_t *)c11_va[((seq-7)/2)&1])[i])*16777619u;
    return *done==seq && h==*digest;
}
#endif
'''+s[b:]
a=s.index('#ifdef B53_HOST\n    c11_va=')
b=s.index('    /* Tables',a)
s=s[:a]+'''    for(unsigned j=0;j<2;j++){
#ifdef B53_HOST
        c11_va[j]=y5_base+(46+j*2)*4096;
        for(unsigned i=0;i<2048;i++)((uint32_t *)c11_va[j])[i]=0xc1100000u+i;
#else
        c11_va[j]=manet_c12_create(j);
#endif
        if(!c11_va[j])return false;
    }
    hakios_say("manet-gpu: c12 surfaces=2 width=828 stride=3328 bgra=1\\n");
'''+s[b:]
for a,b in [('0x30000u','0x34000u'),('page>=48','page>=50'),('c11_va+(page-46)*4096','c11_va[(page-46)/2]+(page&1)*4096'),('1536+76','1536+78'),('i<48;i++','i<50;i++'),('i<12;i++','i<14;i++'),('leaves=34','leaves=36')]:
    assert s.count(a)==1,a
    s=s.replace(a,b)
p.write_text(s)
p=d/'manet-var53c.h'
s=p.read_text()
assert 'pages=32' in s
p.write_text(s.replace('pages=32','pages=36'))
p=d/'manet-var53c1-ring.h'
s=p.read_text().replace('c11_va;','c11_va[0];')
s=s.replace('unsigned x=(f*53','dst=(volatile uint32_t *)c11_va[f&1];\n        unsigned x=(f*53')
s=s.replace('manet_c11_read(c53_result+1,seq,&hash)!=2','manet_c12_swap(c53_result+1,seq,&hash,0)!=2')
s=s.replace('0x6104a000);','0x6104a000+8192*(f&1));')
s=s.replace('        if(manet_c11_read(c53_result+1,seq,&hash)!=1)return false;\n','')
s=s.replace('    bool done=false;', '''    bool done=false;
    unsigned polls=0;
    bool copy=fence>=7 && (fence&1);''')
s=s.replace('        if(ptr[1]==fence', '''        if(copy){
            polls++;
#ifndef B53_HOST
            if(!manet_c12_poll(fence)){f5_wait();continue;}
#endif
        }
        if(ptr[1]==fence''')
s=s.replace('    if(!x5_access(a))return false;', '''    if(copy)hakios_say("manet-gpu: c12 wait=%u polls=%u done=%u\\\\n",fence,polls,(unsigned)done);
    if(!x5_access(a))return false;''',1)
s=s.replace('        unsigned match=0','''        for(unsigned i=0;i<2048;i+=16){
#ifndef B53_HOST
            __asm__ volatile("dc civac, %0"::"r"(dst+i):"memory");
#endif
        }
        b53_fence(NULL);
        unsigned match=0''')
s=s.replace('        hakios_say("manet-gpu: c11 frame=', '''        hash=h;
        if(match!=1656 || copy!=1656 || pad!=8 || extra || gx[0x201] ||
            manet_c12_swap(c53_result+1,seq,&hash,1)!=1)return false;
        hakios_say("manet-gpu: c12 frame=''')
s=s.replace('c11 first=', 'c12 first=')
assert 'manet_c11_read' not in s and s.count('manet_c12_swap')==2
p.write_text(s)
if d==Path('hk/drivers/board'):
    fb=d.parent/'iokit/MiniIOMobileFramebuffer.cpp'
    board=fb.with_name('BoardGPU.cpp')
    for f in (fb,board):
        assert f.read_bytes()==(Path.home()/'manet-build/var53c11-clean'/f).read_bytes()
    s=fb.read_text()
    s=s[:s.index('extern "C" unsigned manet_c11_read(volatile uint32_t *done')]
    s=s.replace('static MiniIOSurface *c11Surface;', 'static MiniIOSurface *c12Surf[2];').replace('manet_c11_create(void)','manet_c12_create(unsigned slot)').replace('if(c11Surface)','if(slot>1 || c12Surf[slot])').replace('c11Surface=s;', 'c12Surf[slot]=s;')
    fb.write_text(s+(t/'manet-var53c12-fb.inc').read_text())
    s=board.read_text()
    i=s.index('bool\nMiniIOSurfaceDrawn(')
    j=s.index('\tuint32_t fence = surface->drawn;',i)
    s=s[:i]+(t/'manet-var53c12-board.inc').read_text()+'\n'+s[i:j]+'''    if(surface && (surface==c12Pair[0] || surface==c12Pair[1])){
        unsigned goal=c12Expected[surface==c12Pair[1]];
        if(!goal || !c12Done)return false;
        unsigned now=*c12Done;
        __asm__ volatile("dsb sy":::"memory");
        return now>=goal && now<=37;
    }
'''+s[j:]
    board.write_text(s)
PY
