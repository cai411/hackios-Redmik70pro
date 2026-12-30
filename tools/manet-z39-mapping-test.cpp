// Host harness for the exact kernel lookup implementation.
#include <cassert>
#include <cstdint>
#include <strings.h>
#include "manet-z31-abi.h"
using task_t=unsigned;
constexpr unsigned PAGE_SIZE=16384;
struct IOMemoryMap {
    uint64_t base,len;
    uint64_t getAddress(){return base;}
    uint64_t getLength(){return len;}
};
struct MiniIOSurface {
    unsigned sid,client;
    struct {unsigned planeCount,offset,width,height,bytesPerElement,pixelFormat,bytesPerRow,allocSize;} info;
};
struct minisurf_client_ref {
    MiniIOSurface *surface; IOMemoryMap *map; unsigned pixelMap,link31;
};
static unsigned gSurfaceLock=1,level;
static void IOLockLock(unsigned){assert(!level);level++;}
static void IOLockUnlock(unsigned){assert(level==1);level--;}
static unsigned current_task(){assert(level==1);return 7;}
#include "manet-z39-surface.inc"
int main(){
    MiniIOSurface s{10,0,{0,0,828,1792,4,0x42475241,3328,3328*1792}};
    IOMemoryMap m{65536,PAGE_SIZE+s.info.allocSize};
    minisurf_client_ref a{&s,&m,0,0},other=a;
    track31(7,&a);track31(8,&other);assert(a.link31 && other.link31);
    auto base=m.base+PAGE_SIZE;
    ca31_req r{{base,base+3328*1791+4,base+3328*1791+4},827,0,{}};
    write31(&a,true);manet_ca31_lookup(&r);
    assert(r.view[0].sid==10 && r.view[1].x==1 && r.view[2].y==1791 && r.view[2].writers==1);
    auto n=r.view[2].serial;
    write31(&a,false);manet_ca31_lookup(&r);assert(!r.view[2].writers && r.view[2].serial!=n);
    r.n=828;r.ptr[0]=base-4;r.ptr[2]=base+s.info.allocSize;manet_ca31_lookup(&r);
    for(auto v:r.view)assert(!v.sid);
    r.ptr[0]=base+1;r.ptr[1]=base+3312;r.ptr[2]=~0ULL;r.n=1;manet_ca31_lookup(&r);
    for(auto v:r.view)assert(!v.sid);
    r.ptr[0]=base;links31[a.link31-1]={};manet_ca31_lookup(&r);assert(!r.view[0].sid);
    track31(7,&a);track31(7,&other);manet_ca31_lookup(&r);assert(r.view[0].sid==~0u);
    MiniIOSurface half{23,0,{0,0,128,128,8,0,1040,1040*128}};
    IOMemoryMap hm{9000000+16,PAGE_SIZE+half.info.allocSize};
    minisurf_client_ref hr{&half,&hm,0,0};
    track31(7,&hr);assert(hr.link31>2048);
    r.ptr[0]=hm.base+PAGE_SIZE+1040+8;r.pad=8;
    manet_ca31_lookup(&r);
    assert(r.view[0].sid==23 && r.view[0].x==1 && r.view[0].y==1 && !r.view[1].sid);
    r.pad=1;manet_ca31_lookup(&r);assert(!r.view[0].sid);
    r.pad=8;r.ptr[0]+=4;manet_ca31_lookup(&r);assert(!r.view[0].sid);
    r.ptr[0]=hm.base+PAGE_SIZE+1024;manet_ca31_lookup(&r);assert(!r.view[0].sid);
    MiniIOSurface a8{24,0,{0,0,100,2,1,0,112,224}};
    IOMemoryMap am{9999992,PAGE_SIZE+224};
    minisurf_client_ref ar{&a8,&am,0,0};track31(7,&ar);
    r.ptr[0]=am.base+PAGE_SIZE+211;r.pad=1;manet_ca31_lookup(&r);
    assert(r.view[0].sid==24 && r.view[0].x==99 && r.view[0].y==1);
    r.pad=0;manet_ca31_lookup(&r);assert(!r.view[0].sid);
    assert(!level);
}
