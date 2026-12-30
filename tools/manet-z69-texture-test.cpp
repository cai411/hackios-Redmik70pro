#include <cassert>
#include <cstdio>
#include <cstdint>
#include <cstring>
#include "manet-z18-layout.h"
#include "manet-z69-reservation.h"
#include "manet-z69-texture.h"
#include "manet-z20a6-submit.h"
using IOReturn=int;
enum {kIOReturnSuccess,kIOReturnBadArgument,kIOReturnNotReady};
struct IOExternalMethodArguments {
    unsigned structureInputSize,structureOutputSize;
    void *structureInput,*structureOutput;
};
struct Mem {
    uint8_t *p;
    size_t len;
    size_t getLength()const{return len;}
    void *getBytesNoCopy(){return p;}
};
struct Surface {
    bool client=false,clientReadOnly=false;
    Mem *memory=nullptr;
    uint8_t *kbase=nullptr,*kpixels=nullptr;
    struct {
        unsigned width=828,height=1792,bytesPerRow=3328,bytesPerElement=4,allocSize=Z18_PAYLOAD,
                 elementWidth=1,elementHeight=1,planeCount=0,offset=0,pixelFormat=0x42475241,
                 protectionOptions=0,sliceCount=1,subsampling=0;
    } info;
};
static bool reader=true;
static int manet_z16_reader(){return reader;}
static int current_task(){return 17;}
static unsigned calls,reply;
static uint8_t images[3][16384+Z18_PAYLOAD];
static unsigned manet_over69(const uint8_t *front,const uint8_t *back,uint8_t *out) {
    assert(front==images[0]+16384 && back==images[1]+16384 && out==images[2]+16384);
    ++calls;
    return reply;
}
#define IOLog(...) ((void)0)
struct Test {
    struct Buffer {Mem *mem;uint64_t handle,va;uint32_t bytes,token,lookups;} buffers[Z18_SLOTS]={};
    Surface *imports20[Z18_SLOTS]={};
    bool extended18=true,used18=false;
    int z11Task=17;
    unsigned queue=3;
#include "manet-z69-map.inc"
#include "manet-z69-texture.inc"
};
int main(){
    using namespace manet69;
    Test t{};
    alignas(16) uint8_t desc[16384]={};
    Mem ib {desc,sizeof(desc)};
    t.buffers[0]={&ib,1,Z18_BASE,16384,1,2};
    t.access69[0]=Read;
    Surface surf[3];
    Mem backing[3];
    for(unsigned i=0;i<3;i++){
        backing[i]={images[i],sizeof(images[i])};
        surf[i].kbase=images[i];surf[i].kpixels=images[i]+16384;surf[i].memory=&backing[i];
        t.imports20[i+1]=&surf[i];
        t.buffers[i+1]={&backing[i],2+i,Z18_BASE+(1+i)*Z18_MAX,Bytes,0,0};
        t.access69[i+1]=i==2?ReadWrite:Read;
    }
    Over op={OverOp,BGRA,Width,Height,Pitch,0,1,2,3,4};
    memcpy(desc,&op,sizeof(op));
    manet26::IB command={1,Z18_BASE,sizeof(op)};
    manet26::Access accesses[]={{1,0,0x40000001,0},{2,0,0x40000000u|Pages,0},
                              {3,0,0x40000000u|Pages,0},{4,0,0x80000000u|Pages,0}};
    manet26::Packet wire{};
    unsigned n=manet26::encode(wire,0x4e544e4c,3,1,&command,1,accesses,4);
    assert(n==176);
    uint64_t result=0,wait[]={0,0x5301,0};
    IOExternalMethodArguments args{n,8,&wire,&result},w{24,0,wait,nullptr};
    auto send=[&](){return t.texture69(&args);};
    auto poll=[&](){return t.wait69(&w);};
    auto reject=[&](){assert(send()!=0 && !result && !calls && !t.sequence69 && !t.fence69);};
    assert(poll()!=0);
    for(unsigned i=8;i<n;i++){
        auto *p=(uint8_t *)&wire;
        p[i]^=1;reject();p[i]^=1;
    }
    for(unsigned i=0;i<sizeof(op);i++){
        desc[i]^=1;reject();desc[i]^=1;
    }
    for(unsigned i=0;i<n;i++){args.structureInputSize=i;reject();}
    args.structureInputSize=n;
    reader=false;reject();reader=true;
    t.used18=true;reject();t.used18=false;
    t.z11Task=21;reject();t.z11Task=17;
    t.access69[3]=Read;reject();t.access69[3]=ReadWrite;
    auto &s=surf[2];
    s.info.protectionOptions=1;reject();s.info.protectionOptions=0;
    s.info.bytesPerRow=3312;reject();s.info.bytesPerRow=3328;
    s.clientReadOnly=true;reject();s.clientReadOnly=false;
    s.kpixels++;reject();s.kpixels--;
    backing[2].len--;reject();backing[2].len++;
    auto va=t.buffers[2].va;t.buffers[2].va=t.buffers[1].va;reject();t.buffers[2].va=va;
    assert(send()==kIOReturnNotReady && !result && calls==1 && poll()!=0);
    reply=0x5301;
    assert(!send() && calls==2 && result==reply && !poll());
    assert(send()!=0 && calls==2);
    // A second frame uses a regular Metal BO for the foreground and two surfaces.
    auto &b=t.buffers[1];
    t.imports20[1]=nullptr;
    backing[0].p+=16384;backing[0].len=Bytes;
    b.token=9;b.lookups=2;
    op.sequence=wire.h.manifest_seq=2;
    memcpy(desc,&op,sizeof(op));
    assert(send()==kIOReturnNotReady && calls==3 && !poll());
    reply++;
    assert(!send() && calls==4 && result==reply && poll()!=0);
    wait[1]=reply;assert(!poll());
    wait[1]++;assert(poll()!=0);
    puts("PASS texture Method 21/6, two frames, 224 descriptor/manifest mutations, bounds, owner, stale fences");
}
