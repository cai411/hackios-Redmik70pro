#include <cstdint>
#include <cstddef>
#include <cassert>
#include <cstdio>
#include <cstring>
#include "manet-z17-kmd.h"
using namespace manet17;

/* Replay the exact ABI shape and CPU-before-staging contract of the z16e
 * kernel. Fault injection covers ownership on every acquisition boundary. */
struct Mock {
   unsigned fault,step;
   bool lease,mapped,staged;
   uint8_t *ptr;
   bool request(uint32_t op,const NativeAdrenoAbiBoCpuMap &q,NativeAdrenoAbiBoCpuMapReply &r) {
      assert(op==13 && q.handle==4 && step++==0);
      if (fault==1) return false;
      if (fault==2) return true;
      lease=true;
      r={0x51000004u, unsigned(fault==3), fault==4 ? 8192u:16384u};
      return true;
   }
   bool map(uint32_t token,void *&p,uint64_t &len) {
      assert(token==0x51000004u && step++==1 && lease);
      if (fault==5) return false;
      if (fault==6) return true;
      p=ptr;
      mapped=true;
      len=fault==7 ? 4096u : fault==8 ? 32768u : 16384u;
      return true;
   }
   bool request(uint32_t op,const NativeAdrenoAbiBoMap &q,NativeAdrenoAbiBoMapReply &r) {
      assert(op==3 && step++==2 && mapped && lease);
      assert(q.handle==4 && q.iova==start && q.permissions==3 && !q.writeback &&
             q.shareability==2 && !q.reserved);
      if (fault==9) return false;
      r.iova=fault==10 ? start+4096 : start;
      staged=fault==0;
      return true;
   }
   void unmap(uint32_t token,void *p) {
      assert(token==0x51000004u && mapped && p==ptr);
      mapped=false;
   }
   void cancel(uint64_t handle,uint32_t token) {
      assert(handle==4 && token==0x51000004u && lease && !mapped);
      lease=false;
   }
};

int main() {
   NativeAdrenoAbiParams p={2,39,36,0,262144};
   NativeAdrenoAbiDeviceInfo d={0x43051401,0x300000,0x1000000,0x1ffffffff000ull,
                               0x100000000ull,0x200000,0,0,0,4,0,0};
   assert(compatible(p,d));
   p.flags=NativeAdrenoParamsHostImport;
   assert(!compatible(p,d));p.flags=0;
   d.chip_id=0x43050a01;assert(!compatible(p,d));d.chip_id=chip_id;
   d.va_size=0x400000;assert(!compatible(p,d));d.va_size=span;
   d.flags=1;assert(!compatible(p,d));d.flags=0;
   p.abi_version=1;assert(!compatible(p,d));p.abi_version=2;
   p.max_bo_bytes=4096;assert(!compatible(p,d));
   unsigned allowed=0;
   for (unsigned m=0;m<32;m++)for(unsigned in=0;in<=64;in++)for(unsigned out=0;out<=64;out++){
      if(permitted(m,in,out)){
         assert(m!=5 && m!=6 && m!=16 && m!=19 && m!=21);
         allowed++;
      }
   }
   assert(allowed==10 && !permitted(UINT32_MAX,0,0) && !permitted(21,120,8));
   uint8_t storage[16384]={};
   for(unsigned fault=0;fault<=10;fault++){
      Mock io={fault,0,false,false,false,storage};
      void *map=storage;uint32_t token=1;
      bool ok=stage(io,4,start,sizeof(storage),&map,&token);
      assert(ok==(fault==0) && io.staged==ok);
      if(ok){
         assert(map==storage && token==0x51000004u && io.step==3);
         io.unmap(token,map);io.cancel(4,token);
      }else assert(!map && !token);
      assert(!io.mapped && !io.lease);
   }
   assert(fits(start,max_bo) && fits(start+span-max_bo,max_bo));
   assert(!fits(start-4096,4096) && !fits(start+1,4096) && !fits(start,0));
   assert(!fits(start,1) && !fits(start,max_bo+4096) && !fits(start+span-4096,8192));
   assert(!fits(UINT64_MAX-4095,4096) && !fits(start,UINT64_MAX));
   Mock io={0,0,false,false,false,storage};
   void *map=nullptr;uint32_t token=0;
   assert(!stage(io,0,start,4096,&map,&token));
   assert(!stage(io,UINT64_MAX,start,4096,&map,&token));
   assert(!stage(io,4,start+span,4096,&map,&token) && !io.step);
   puts("PASS manet ABI v2, 135200 method/size combinations, 11 mapping scenarios, aperture and ownership");
}
