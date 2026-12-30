#include <cassert>
#include <cstdio>
#include "manet-z20a6-resolve.h"
using namespace manet26;
int main() {
    NativeAdrenoAbiParams p={};
    p.abi_version=2;
    p.flags=NativeAdrenoParamsHostImport;
    assert(!supported(p));
    p.flags=flags;
    assert(supported(p));
    p.abi_version=1;
    assert(!supported(p));
    Packet w;
    IB ib[32];
    Access a[160];
    for(auto &b:ib)b={1,Z18_BASE,16};
    for(auto &b:a)b={2,0,NativeAdrenoAccessFlagRead|1u,42};
    auto pack=[&](unsigned n,unsigned m){return encode(w,19,3,1,ib,n,a,m);};
    assert(!pack(0,0) && !pack(33,1) && !pack(1,161) && !pack(9,160));
    assert(pack(8,160)==4088 && pack(32,136)==4088);
    ib[0].iova=Z18_BASE+Z18_APERTURE-4;
    assert(!pack(1,1));
    ib[0].iova=Z18_BASE;
    a[0].offset_pages=UINT32_MAX;
    assert(!pack(1,1));
    a[0].offset_pages=0;
    const auto bytes=pack(1,2);
    assert(bytes==128 && w.method==21 && w.h.manifest_flags==7 && !w.h.reserved);
    assert(!memcmp(w.entries,ib,24) && !memcmp(w.entries+24,a,48));
    for(int mode=0;mode<4;mode++) {
        int calls=0;
        bool ok=complete(w,bytes,[&](const void *data,size_t len,void *out,size_t size){
            if (++calls==1) {
                assert(data==&w && len==bytes && size==8);
                static_cast<NativeAdrenoAbiSubmitReply*>(out)->fence=mode==1?0:0x100000003ull;
                return mode!=0;
            }
            uint64_t args[3]={};
            assert(!size && !out && len==sizeof(args));
            memcpy(args,data,len);
            assert(args[0]==(6ull<<32|19) && args[1]==0x100000003ull && args[2]==5000000000ull);
            return mode==3;
        });
        assert(ok==(mode==3) && calls==(mode<2?1:2));
    }
    Slot slots[]={{1,Z18_BASE,4096,4096,false},
                  {2,Z18_BASE+16384,Z18_PAYLOAD,Z18_PAYLOAD+16384,true}};
    Plan plan;
    a[0].pages_and_flags=NativeAdrenoAccessFlagWrite|(Z18_PAYLOAD/4096);
    const auto size=encode(w,0x4e544e4c,3,2,ib,1,a,1);
    assert(resolve(&w,size,slots,2,1,plan));
    assert(plan.commands==1 && plan.writes==2 && plan.seq==2);
    assert(!resolve(&w,size,slots,2,2,plan) && !plan.writes);
    assert(!resolve(&w,size-1,slots,2,1,plan));
    assert(!resolve(&w,size,slots,1,1,plan));
    slots[1].backingBytes-=16384;
    assert(!resolve(&w,size,slots,2,1,plan));
    slots[1].backingBytes+=16384;
    ib[0].iova+=4092;
    assert(encode(w,0x4e544e4c,3,2,ib,1,a,1)==size && !resolve(&w,size,slots,2,1,plan));
    ib[0].iova=Z18_BASE;
    a[0]={1,0,NativeAdrenoAccessFlagWrite|1u,0};
    assert(encode(w,0x4e544e4c,3,2,ib,1,a,1)==size && !resolve(&w,size,slots,2,1,plan));
    puts("PASS ABI, bounds, manifest, fence, replay, BO ownership, surface layout and access checks");
}
