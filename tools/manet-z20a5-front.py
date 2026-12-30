"""Reuse z20a3 retirement gate and layer tree. Bind only the retained test surface."""
from pathlib import Path
import runpy
import sys

prior = runpy.run_path(str(Path(__file__).with_name('manet-z20a3-front.py')))
change = prior['change']
front, ca = prior['generate'](Path(sys.argv[1]))
key = 'static NBBuffer *surfaceBuffer(IOSurfaceRef surface,void *base,size_t bytes) {'
front = change(front, key, r'''
#include "manet-z20a5-pixels.h"
#include <dlfcn.h>
static thread_local ManetPixels pixels20;
extern "C" bool manet_retained_pixels(void *base, uint64_t bytes) {
 return pixels20.accepts(base,bytes);
}
struct ImportScope20 {
 using Trace = void (*)(Z20Log,const void *,unsigned);
 void *driver;
 Trace trace;
 ImportScope20(IOSurfaceRef surface,void *base,size_t bytes) {
  driver=dlopen("/hakios/hakios/libmanetTurnip.dylib",RTLD_NOW|RTLD_NOLOAD);
  trace=driver?(Trace)dlsym(driver,"manet_trace20"):nullptr;
  unsigned sid=IOSurfaceGetID(surface);
  if(trace)trace(z20log.load(),base,sid);
  bool layout=IOSurfaceGetWidth(surface)==828 && IOSurfaceGetHeight(surface)==1792 &&
    IOSurfaceGetBytesPerRow(surface)==3328 && IOSurfaceGetBytesPerElement(surface)==4 &&
    IOSurfaceGetPixelFormat(surface)==0x42475241u && !IOSurfaceGetPlaneCount(surface) &&
    IOSurfaceGetAllocSize(surface)==bytes && base==IOSurfaceGetBaseAddress(surface);
  if(layout && z20log.load())pixels20={base,bytes,sid};
  if(auto log=z20log.load())
   log("manet-z20i: surface sid=%u bytes=%llu layout=%u trace=%u\n",sid,
       (unsigned long long)bytes,(unsigned)layout,(unsigned)!!trace);
 }
 ~ImportScope20() {
  pixels20={};
  if(trace)trace(nullptr,nullptr,0);
  if(driver)dlclose(driver);
 }
};
''' + key)
key = ' NmbBuffer *handle=nmb_buffer_new_no_copy_releasing(gDevice,base,bytes,MTLResourceStorageModeShared,releaseSurface,(void *)CFRetain(surface));'
front = change(front, key, ' ImportScope20 scope(surface,base,bytes);\n' + key)
# No reuse of this one-shot diagnostic surface. Keep all texture, buffer,
# in-flight and release-callback ownership, without an extra idle cache owner.
key = '  holdImport(value.identity,value.address,value.bytes,buffer,gone);'
front = change(front, '\n'+key, '\n  if(!pixels20.accepts(base,bytes)) '+key.strip())
for name, data in [('front.mm',front),('ca.m',ca)]:
    path=Path(name)
    if path.exists() and path.read_bytes()!=data.encode():
        raise ValueError(path)
    path.write_bytes(data.encode())
