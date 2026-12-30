/* Linked into Mesa's tu_knl_darwin.cc for the isolated z17 test ICD. */
#include "manet-z17-kmd.h"
static uint64_t z17_serial;
static uint32_t z17_counts[10];

extern "C" __attribute__((visibility("default"))) void manet_z17_stats(uint32_t *out);
extern "C" __attribute__((visibility("default"))) void manet_z17_stats(uint32_t *out)
{
   for (unsigned i=0;i<10;i++)
      out[i]=__atomic_load_n(&z17_counts[i],__ATOMIC_RELAXED);
}

static kern_return_t
dw_call(uint32_t method, const void *in, size_t in_size, void *out, size_t out_size)
{
   if (!dw.conn || !manet17::permitted(method,in_size,out_size) ||
       (in_size && !in) || (out_size && !out))
      return kIOReturnUnsupported;
   uint32_t request[10] = {DW_TUNNEL_MAGIC,method};
   if (in_size)
      memcpy(request+2,in,in_size);
   size_t n = out_size;
   kern_return_t kr = IOConnectCallStructMethod(dw.conn,0,request,8+in_size,
                                                out_size ? out : nullptr,out_size ? &n : nullptr);
   if (kr == KERN_SUCCESS && n != out_size)
      kr = kIOReturnBadArgument;
   if (kr == KERN_SUCCESS) {
      unsigned index = method == 1 ? 0 : method == 15 ? 1 : method == 11 ? 2 :
                       method == 2 ? 3 : method == 13 ? 4 : method == 3 ? 5 :
                       method == 14 ? 6 : method == 4 ? 7 : method == 12 ? 8 : 9;
      __atomic_fetch_add(&z17_counts[index],1u,__ATOMIC_RELAXED);
   }
   return kr;
}

struct Z17Map {
   template<typename In,typename Out>
   bool request(uint32_t op,const In &in,Out &out) {
      return dw_call(op,&in,sizeof(in),&out,sizeof(out)) == KERN_SUCCESS;
   }
   bool map(uint32_t token, void *&p, uint64_t &n) {
      mach_vm_address_t address = 0;
      mach_vm_size_t bytes = 0;
      kern_return_t kr = IOConnectMapMemory64(dw.conn,token,mach_task_self(),&address,&bytes,
                                              kIOMapAnywhere | kIOMapWriteCombineCache);
      if (kr != KERN_SUCCESS)
         return false;
      p=(void *)(uintptr_t)address;
      n=bytes;
      return true;
   }
   void unmap(uint32_t token,void *p) {
      IOConnectUnmapMemory64(dw.conn,token,mach_task_self(),(mach_vm_address_t)(uintptr_t)p);
   }
   void cancel(uint64_t handle,uint32_t token) {
      NativeAdrenoAbiBoCpuUnmap undo = {handle,token,0};
      dw_call(NativeAdrenoMethodBoCpuUnmap,&undo,sizeof(undo),nullptr,0);
   }
};

static VkResult dw_open_connection(struct tu_instance *instance)
{
   if (dw.open || dw.conn)
      return VK_ERROR_INITIALIZATION_FAILED;
   io_service_t service=IOServiceGetMatchingService(0,IOServiceMatching("AGXAccelerator"));
   if (!service)
      return VK_ERROR_INCOMPATIBLE_DRIVER;
   kern_return_t kr=IOServiceOpen(service,mach_task_self(),0x4147u,&dw.conn);
   IOObjectRelease(service);
   if (kr != KERN_SUCCESS) {
      dw.conn=0;
      return VK_ERROR_INITIALIZATION_FAILED;
   }
   dw.tunnel=true;
   dw.selector=0;
   if (dw_call(1,nullptr,0,&dw.params,sizeof(dw.params)) != KERN_SUCCESS ||
       dw_call(15,nullptr,0,&dw.info,sizeof(dw.info)) != KERN_SUCCESS ||
       !manet17::compatible(dw.params,dw.info)) {
      IOServiceClose(dw.conn);
      dw.conn=0;
      return VK_ERROR_INCOMPATIBLE_DRIVER;
   }
   dw.inflight_count=0;
   dw.last_fence=0;
   dw.open=true;
   return VK_SUCCESS;
}
