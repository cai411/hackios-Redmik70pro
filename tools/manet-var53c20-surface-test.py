"""Host check of the two staged IOKit functions with mock buffers."""
from pathlib import Path
import sys,tempfile,subprocess
d=Path(sys.argv[1])
s=(d/'BoardGPU.cpp').read_text()
board=s[s.index('static MiniIOSurface *c12Pair'):s.index('\tuint32_t fence = surface->drawn;',s.index('static MiniIOSurface *c12Pair'))]+'(void)milliseconds;return false;}\n'
fb=(d/'MiniIOMobileFramebuffer.cpp').read_text()
code=board+s[s.index('extern "C" bool manet_c16_reset_fences'):]+'static MiniIOSurface *c12Surf[3];\n'+fb[fb.index('extern "C" bool manet_c12_track'):]
for asm in ('__asm__ volatile("dc civac, %0"::"r"(p+i):"memory");','__asm__ volatile("dsb sy":::"memory");'):
    code=code.replace(asm,'(void)0;')
prefix='''
#include <cstdint>
#include <cassert>
using SInt32=int32_t;
struct MiniIOSurface {
 unsigned drawn=0;
 volatile uint32_t shownReading=0;
 uint32_t data[28672]={};
 uint32_t *pixels(){return data;}
};
static void OSIncrementAtomic(volatile SInt32 *v){assert(*v==0);*v=1;}
static void OSDecrementAtomic(volatile SInt32 *v){assert(*v==1);*v=0;}
'''
main='''
int main(){
 MiniIOSurface a,b;
 c12Surf[0]=&a;c12Surf[1]=&b;
 volatile uint32_t done=6;
 for(unsigned pass=0;pass<4;pass++){
 for(unsigned i=0;i<32;i++){
    unsigned h=0,seq=7+2*i;
    done=seq-2;
    assert(manet_c12_swap(&done,seq,&h,0)==2);
    for(unsigned n=0;n<2000;n++)assert(!manet_c12_poll(seq));
    assert(!manet_c12_swap(&done,seq,&h,1));
    if(i)assert(c12Front==1-(i&1) && c12Surf[c12Front]->shownReading);
    MiniIOSurface *back=c12Surf[i&1];
    back->data[65]=i+1;
    done=seq;
    assert(manet_c12_poll(seq));
    assert(!manet_c12_swap(&done,seq,&h,1));
    h=c12_digest(back);
    assert(manet_c12_swap(&done,seq,&h,1));
    assert(c12Front==(i&1) && back->shownReading==1);
    assert(!manet_c12_swap(&done,seq,&h,1));
 }
 done=68;
 assert(!manet_c16_front(&done));
 done=69;
 assert(manet_c16_front(&done) && c12Next==7 && c12Front==2 && !b.shownReading);
 assert(!manet_c16_front(&done));
 }
}
'''
with tempfile.TemporaryDirectory() as tmp:
    src=Path(tmp)/'test.cpp'
    src.write_text(prefix+code+main)
    for cc in ('g++','clang++-21'):
        exe=Path(tmp)/cc
        subprocess.run([cc,'-std=c++17','-O2','-Wall','-Wextra','-Werror',src,'-o',exe],check=True)
        subprocess.run([exe],check=True)
        print(cc,'128 delayed completions and invalid digests tested')
