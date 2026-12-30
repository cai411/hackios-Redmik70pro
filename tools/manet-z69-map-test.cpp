#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include "manet-z18-layout.h"
#include "manet-z69-reservation.h"
using IOReturn=int;
enum { kIOReturnSuccess,kIOReturnBadArgument };
static int current_task(){return 17;}
struct Test {
    struct Buffer {
        void *mem;
        uint64_t handle,va;
        uint32_t bytes,token,lookups;
    } buffers[Z18_SLOTS]={};
    void *imports20[Z18_SLOTS]={};
    bool extended18=true;
    int z11Task=17;
    unsigned queue=3;
#include "manet-z69-map.inc"
};
int main(){
    Test t{};
    auto &b=t.buffers[0];
    b={&t,42,0,16384,0,0};
    uint64_t input[]={42,Z18_BASE,1,2},output=0;
    auto map=[&](){return t.stage18(b,input,&output)==0;};
    auto reject=[&](){assert(!map() && !b.va && !output && !t.access69[0]);};
    auto reset=[&](){output=b.va=t.access69[0]=0;};
    // Actual order in NativeMetal's IB uploader, opposed to z45's
    // !token || !lookups || in[2]!=3 gate.
    assert((!b.token || !b.lookups || input[2]!=3) && map());
    assert(output==Z18_BASE && t.access69[0]==1 && !t.usable69(b,false));
    b.token=99;
    assert(!t.usable69(b,false));
    b.lookups=1;
    assert(t.usable69(b,false) && !t.usable69(b,true));
    input[2]=3;
    assert(!map() && !t.usable69(b,true));
    reset();
    b.token=b.lookups=0;
    reject();
    b.token=99;
    reject();
    b.lookups=2;
    assert(map() && t.usable69(b,true));
    reset();
    t.queue=2;reject();t.queue=3;
    t.z11Task=9;reject();t.z11Task=17;
    input[1]++;reject();input[1]--;
    input[1]=Z18_BASE+Z18_APERTURE-4096;reject();input[1]=Z18_BASE;
    input[0]++;reject();input[0]--;
    input[3]=3;reject();input[3]=2;
    t.buffers[1]={&t,43,Z18_BASE+4096,16384,1,1};
    reject();t.buffers[1]={};
    t.imports20[0]=&b;
    reject();b.token=b.lookups=0;
    reject();b.bytes=Z18_PAYLOAD;
    for(unsigned m=0;m<256;m++){
        input[2]=m;
        if(m!=1 && m!=3){reject();continue;}
        assert(map() && t.usable69(b,false) && t.usable69(b,true)==(m==3));
        reset();
    }
    input[2]=(1ull<<32)|1;reject();
    puts("PASS BO_MAP order, no access before lookup, read-only input, surface, bounds and owner");
}
