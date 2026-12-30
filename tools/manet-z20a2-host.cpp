#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <manet-z17-kmd.h>

constexpr unsigned PAGE_SIZE=16384;
using task_t=int;
static int current_task(){return 17;}
static int gSurfaceLock=1;
static bool locked;
static void IOLockLock(int){assert(!locked);locked=true;}
static void IOLockUnlock(int){assert(locked);locked=false;}
static unsigned mach_absolute_time(){return 123;}
struct IOMemoryMap {
    uint64_t length=PAGE_SIZE+Z18_PAYLOAD,address=0x80000;
    unsigned refs=1;
    void retain(){refs++;}
    void release(){assert(refs>1);refs--;}
    uint64_t getAddress()const{return address;}
    uint64_t getLength()const{return length;}
};
struct MiniIOSurface {
    bool client=false,clientReadOnly=false;
    IOMemoryMap *memory=nullptr;
    uint8_t *kbase=nullptr,*kpixels=nullptr;
    unsigned kernelHolds=0,touched=0,sid=9;
    struct {unsigned width=828,height=1792,offset=0,planeCount=0,bytesPerRow=3328,
        pixelFormat=0x42475241,bytesPerElement=4,allocSize=Z18_PAYLOAD;} info;
};
struct minisurf_client_ref {
    unsigned link20;
    MiniIOSurface *surface;
    IOMemoryMap *map,*pixelMap;
};
static void surfaceHold(MiniIOSurface *){assert(locked);}
static void MiniIOSurfaceDrop(MiniIOSurface *s){assert(s->kernelHolds);--s->kernelHolds;}
#include "manet-z20-surface.inc"
static unsigned z18_total;
static uint64_t z10_ids;
using IOReturn=int;
enum {kIOReturnSuccess,kIOReturnBadArgument,kIOReturnNoResources,kIOReturnBusy};
struct IOExternalMethodArguments {
    unsigned structureInputSize,structureOutputSize;
    void *structureInput,*structureOutput;
};
#define IOLog(...) ((void)0)
struct Client {
    unsigned bytes18=0,queue=3;
    task_t z11Task=17;
    bool extended18=true;
    struct Buffer {
        IOMemoryMap *mem;
        uint64_t handle,va;
        uint32_t bytes,token,lookups;
    } buffers[Z18_SLOTS];
#include "manet-z20-import.inc"
};
int main(){
    static uint8_t storage[PAGE_SIZE+Z18_PAYLOAD];
    static Client client;
    MiniIOSurface s;
    IOMemoryMap map;
    s.memory=&map;s.kbase=storage;s.kpixels=storage+PAGE_SIZE;
    minisurf_client_ref ref={0,&s,&map,nullptr};
    uint64_t in[]={0,map.address+PAGE_SIZE,Z18_PAYLOAD},out=0;
    IOExternalMethodArguments args={24,8,in,&out};
    auto call=[&](){return client.import20(&args);};
    auto track=[&](int task){track20(task,&ref);assert(ref.link20);};
    assert(!manet17::permitted(16,16,16) && manet17::permitted(16,16,8));
    assert(!manet17::permitted(21,32,8) && !manet17::permitted(6,32,8));
    NativeAdrenoAbiParams p={2,39,36,NativeAdrenoParamsHostImport,Z18_MAX};
    NativeAdrenoAbiDeviceInfo d={0x43051401,0x300000,0x1000000,0x1ffffffff000ull,
                                0x100000000ull,Z18_APERTURE,0,0,0,4,0,0};
    assert(manet17::compatible(p,d));p.flags=0;assert(!manet17::compatible(p,d));
    assert(call()==kIOReturnBadArgument);
    track(2);assert(call()==kIOReturnBadArgument);untrack20(&ref);
    track(17);
    s.client=true;assert(call()==kIOReturnBadArgument);s.client=false;
    s.clientReadOnly=true;assert(call()==kIOReturnBadArgument);s.clientReadOnly=false;
    s.info.offset=4;assert(call()==kIOReturnBadArgument);s.info.offset=0;
    s.info.planeCount=1;assert(call()==kIOReturnBadArgument);s.info.planeCount=0;
    --map.length;assert(call()==kIOReturnBadArgument);++map.length;
    in[1]-=PAGE_SIZE;assert(call()==kIOReturnBadArgument);in[1]+=PAGE_SIZE;
    in[2]--;assert(call()==kIOReturnBadArgument);in[2]++;
    z18_total=Z18_APERTURE;assert(call()==kIOReturnNoResources);z18_total=0;
    assert(!s.kernelHolds && !out && map.refs==1 && !locked);
    assert(call()==kIOReturnSuccess && call()==kIOReturnBusy);
    assert(out && out==client.buffers[0].handle && !client.buffers[0].token);
    assert(client.bytes18==Z18_PAYLOAD && z18_total==Z18_PAYLOAD);
    untrack20(&ref);untrack20(&ref);
    assert(call()==kIOReturnBadArgument && map.refs==2 && s.kernelHolds==1 && !locked);
    map.release();MiniIOSurfaceDrop(&s);
    assert(!s.kernelHolds && map.refs==1);
    puts("PASS IOSurface task, mapping, layout, bounds, retention and duplicate rejection");
}
