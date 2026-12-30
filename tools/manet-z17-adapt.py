"""Apply only the manet overlay on top of the pinned UniXNU patch series."""
import hashlib
from pathlib import Path
import subprocess

TOOLS=Path(__file__).resolve().parent
TU=Path('mesa/src/freedreno/vulkan')
PIN='e32fe449f5a4d6a671a0494eb7d0c1a994c7d646a1ef1f93d1fef911f5cc7e90'
PATCHED='698fa9e3ea1c3b6e081d16dd4db9e4cc4d84dd71'

def one(s,a,b):
    if s.count(a)!=1:
        raise ValueError(a)
    return s.replace(a,b)

def adapt(s):
    i=s.index('static kern_return_t\ndw_call(')
    j=s.index('/* What the process',i)
    s=s[:i]+'#include "manet-z17-transport.inc"\n\n'+s[j:]
    s=one(s,'if (info->chip_id == 0x43050a01)\n      device->dev_id.gpu_id = 740;',
          'device->dev_id.gpu_id = 750; /* validated 0x43051401, not a decimal KGSL ID */')
    s=one(s,'device->has_lazy_bos = true;', 'device->has_lazy_bos = false;')
    s=one(s,'   device->heap.used = 0u;', '''   /* Four BO slots, 256 KiB per allocation. */
   device->heap.size = 4 * manet17::max_bo;
   device->heap.used = 0u;''')
    s=one(s,'   if (dw.open) {\n      if (dw.status_page)', '''   if (dw.open) {
      if (z17_serial) {
         NativeAdrenoAbiQueue q = {z17_serial};
         dw_call(NativeAdrenoMethodCloseQueue,&q,sizeof(q),nullptr,0);
         z17_serial=0;
      }
      if (dw.status_page)''')
    i=s.index('   /* The enumeration probe closed its connection')
    j=s.index('   struct darwin_retire_state *retire',i)
    s=s[:i]+'''   if (dw.open || z17_serial)
      return VK_ERROR_TOO_MANY_OBJECTS;
   VkResult opened=dw_open_connection(dev->physical_device->instance);
   if (opened != VK_SUCCESS)
      return opened;
   NativeAdrenoAbiQueue create = {};
   NativeAdrenoAbiQueueReply reply = {};
   if (!Z17Map{}.request(NativeAdrenoMethodCreateQueue,create,reply) ||
       !reply.queue || reply.queue > UINT32_MAX) {
      dw_close_connection();
      return VK_ERROR_INITIALIZATION_FAILED;
   }
   z17_serial=reply.queue;
'''+s[j:]
    s=one(s,'   queue->msm_queue_id = 0;', '''   if (!z17_serial)
      return -1;
   queue->msm_queue_id = (uint32_t)z17_serial;''')
    s=one(s,'static const bool cache_enabled = debug_get_bool_option("TU_DARWIN_BO_CACHE", true);',
          '''const bool cache_enabled = false;
   if (!size || size > manet17::max_bo || (size & 4095) || lazy_vma || !z17_serial)
      return VK_ERROR_OUT_OF_DEVICE_MEMORY;''')
    i=s.index('      NativeAdrenoAbiBoMap map = {')
    j=s.index('      handle = reply.handle;',i)
    s=s[:i]+'''      Z17Map io;
      if (!manet17::stage(io,reply.handle,iova,alloc_size,&cached_mapping,&cached_token))
         return darwin_map_failure(dev,reply.handle,iova,alloc_size,kIOReturnBadArgument,!lazy_vma);
'''+s[j:]
    s=one(s,'if (reused && cached_mapping)', 'if (cached_mapping)')
    s=one(s,'   /* Syncs belong to this client,', '''   /* z16e only accepts the private fixed Metal draws. Never forward
    * a generic Vulkan IB or signal a fence for one. */
   if (util_dynarray_num_elements(&submit->commands,NativeAdrenoAbiSubmitBuffer))
      return VK_ERROR_FEATURE_NOT_PRESENT;
   /* Syncs belong to this client,''')
    s=one(s,'   /* Closing the connection makes the kernel drain', '''   if (retire) {
      pthread_mutex_lock(&retire->lock);
      darwin_reap_locked(dev,retire);
      pthread_mutex_unlock(&retire->lock);
   }
   /* Closing the connection makes the kernel drain''')
    return s

def apply():
    p=TU/'tu_knl_darwin.cc'
    raw=subprocess.check_output(['git','-C','mesa','show',PATCHED+':src/freedreno/vulkan/tu_knl_darwin.cc'])
    if hashlib.sha256(raw).hexdigest()!=PIN:
        raise ValueError('unexpected Darwin backend')
    new=adapt(raw.decode()).encode()
    for dst,data in [(p,new)]+[(TU/n,(TOOLS/n).read_bytes()) for n in ['manet-z17-transport.inc','manet-z17-kmd.h']]:
        if dst.exists() and data==dst.read_bytes():
            continue
        if dst.exists() and subprocess.call(['git','-C','mesa','diff','--quiet','--',dst.relative_to('mesa')]):
            raise ValueError('unstaged changes in '+str(dst))
        dst.write_bytes(data)
        subprocess.run(['git','-C','mesa','add','--',dst.relative_to('mesa')],check=True)
    print('manet Darwin backend',hashlib.sha256(new).hexdigest())

if __name__=='__main__':
    apply()
