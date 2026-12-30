#include "manet-z20a4-solid.h"
// Same synchronous thread as the retained texture import. Consumed once.
static thread_local struct { tu_device *dev; uint64_t handle; unsigned sid; } target27;
extern "C" __attribute__((visibility("default"))) int manet_draw27(const z20_request *,Trace20);
extern "C" int manet_draw27(const z20_request *scene,Trace20 log)
{
   const auto target=target27;
   target27={};
   if (!target.dev || !target.handle || !scene || !log || !target.sid || scene->sid!=target.sid ||
       scene->queue!=3 || !z20_valid(&scene->scene) || !dw.conn || dw.params.flags!=0x40000049u)
      return 1;
   auto *dev=target.dev;
   auto *retire=(struct darwin_retire_state *)dev->darwin_retire;
   uint64_t va=0;
   constexpr uint64_t size=16384;
   if (!retire || darwin_allocate_iova(dev,size,0,TU_BO_ALLOC_NO_FLAGS,&va)!=VK_SUCCESS)
      return 2;
   NativeAdrenoAbiBoAlloc alloc={.bytes=size,.align_log2=12,.contiguous=0};
   NativeAdrenoAbiBoAllocReply bo={};
   Z17Map io;
   if (!io.request(NativeAdrenoMethodBoAlloc,alloc,bo) || !bo.handle) {
      darwin_free_iova(dev,va,size);
      return 3;
   }
   uint32_t token=0;
   void *ptr=nullptr;
   bool done=false;
   if (manet17::stage(io,bo.handle,va,size,&ptr,&token)) {
      memcpy(ptr,scene,sizeof(*scene));
      __atomic_thread_fence(__ATOMIC_SEQ_CST);
      manet26::Packet wire;
      const manet26::IB ib={bo.handle,va,sizeof(*scene)};
      const manet26::Access acc[]={{bo.handle,0,NativeAdrenoAccessFlagRead|1u,0},
         {target.handle,0,NativeAdrenoAccessFlagWrite|(Z18_PAYLOAD/4096),0}};
      const size_t n=manet26::encode(wire,DW_TUNNEL_MAGIC,3,1,&ib,1,acc,2);
      auto send=[log](const void *in,size_t len,void *out,size_t expected) {
         size_t got=expected;
         kern_return_t kr=IOConnectCallStructMethod(dw.conn,0,in,len,out,expected ? &got : nullptr);
         uint64_t fence=0;
         if (expected && got==8 && kr==KERN_SUCCESS) memcpy(&fence,out,8);
         if (!expected) memcpy(&fence,(const unsigned char *)in+8,8);
         log("manet-z27: method=%u bytes=%u rc=%x fence=%llu\n",expected?21u:6u,
             (unsigned)len,(unsigned)kr,(unsigned long long)fence);
         return kr==KERN_SUCCESS && got==expected && fence==8;
      };
      done=manet26::complete(wire,n,send);
   }
   pthread_mutex_lock(&retire->lock);
   VkResult result=darwin_release_native(dev,retire,bo.handle,va,size,&ptr,&token);
   pthread_mutex_unlock(&retire->lock);
   if (result!=VK_SUCCESS) return 5;
   return done?0:4;
}
