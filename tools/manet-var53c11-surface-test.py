"""Exercise the actual framebuffer adapter with CPU cache instructions stubbed out."""
from pathlib import Path
import tempfile,subprocess
code=Path(__file__).with_name('manet-var53c11-surface.inc').read_text()
for asm in ('__asm__ volatile("dc civac, %0"::"r"(p+i):"memory");','__asm__ volatile("dsb sy":::"memory");'):
    assert code.count(asm)==(3 if 'dsb sy' in asm else 2)
    code=code.replace(asm,'(void)0;')
mock='''
#include <cstdint>
#include <cassert>
using SInt32=int32_t;
struct MiniIOSurface {
    unsigned client=0,memory=1,drawn=0;
    volatile uint32_t shownReading=0;
    struct {unsigned pixelFormat=0x42475241,width=828,height=4,bytesPerRow=3328,bytesPerElement=4,planeCount=0,offset=0;} info;
    unsigned alloc=16384;
    alignas(16384) uint32_t data[4096];
    uint32_t *pixels(){return data;}
    bool holds(unsigned start,unsigned length){return start+length<=alloc;}
};
static MiniIOSurface surface;
static unsigned dropped,waits;
static bool ready;
static MiniIOSurface *MiniIOSurfaceCreateSimple(unsigned x,unsigned y,unsigned fmt){
    assert(x==828 && y==4 && fmt==0x42475241);
    return &surface;
}
static void MiniIOSurfaceDrop(MiniIOSurface *s){assert(s==&surface);dropped++;}
static bool MiniIOSurfaceDrawn(MiniIOSurface *s,unsigned ms){assert(s==&surface && !ms);waits++;return ready;}
static void OSIncrementAtomic(volatile SInt32 *v){assert(*v==0);*v=1;}
static void OSDecrementAtomic(volatile SInt32 *v){assert(*v==1);*v=0;}
'''
cases='''
int main(){
    volatile uint32_t done=6;
    unsigned h=0;
    assert(!manet_c11_read(&done,7,&h));
    surface.info.bytesPerRow=3312;
    assert(!manet_c11_create());
    surface.info.bytesPerRow=3328;
    surface.alloc=8191;
    assert(!manet_c11_create());
    surface.alloc=16384;
    surface.client=1;
    assert(!manet_c11_create() && dropped==3);
    surface.client=0;
    assert(manet_c11_create()==(uintptr_t)surface.data);
    assert(!manet_c11_create());
    assert(manet_c11_read(&done,7,&h)==2 && !waits && !h);
    done=7;
    assert(!manet_c11_read(&done,7,&h) && waits==1 && !h);
    ready=true;
    surface.shownReading=1;
    assert(!manet_c11_read(&done,7,&h) && waits==1);
    surface.shownReading=0;
    surface.drawn=3;
    assert(!manet_c11_read(&done,7,&h) && waits==1);
    surface.drawn=0;
    assert(manet_c11_read(&done,7,&h)==1 && waits==2 && h && !surface.shownReading);
    assert(surface.data[2047]==0xc11007ff && surface.data[2048]==0);
    assert(manet_c11_read(&done,9,&h)==2 && waits==2);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    src=Path(tmp)/'fixture.cpp'
    src.write_text(mock+code+cases)
    for cc in ('g++','clang++-21'):
        exe=Path(tmp)/cc
        subprocess.run([cc,'-std=c++17','-O2','-Wall','-Wextra','-Werror',src,'-o',exe],check=True)
        subprocess.run([exe],check=True)
        print(cc,'framebuffer handoff passed')
