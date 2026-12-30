"""Generate local sources for the late-loaded z20a3 client only."""
import hashlib
from pathlib import Path
import sys

tools = Path(__file__).resolve().parent

def read(path, pin):
    data = path.read_bytes().replace(b'\r\n',b'\n')
    if hashlib.sha256(data).hexdigest() != pin:
        raise ValueError(path)
    return data.decode()

def change(data, key, value):
    if data.count(key) != 1:
        raise ValueError(key)
    return data.replace(key, value)

def generate(src):
    front = read(src, "faf1a90ee27ea8cb3f578a7ca14384acad0d1ef7f53fa1424ad4dc970c97654e")
    ca = read(tools/'manet-z20-ca.m', "2308d23d0b7aa82796c1177065cf69b0c4b9f228961369814737dcf4c364fff4")
    anchor = 'static NmbDevice *gDevice;'
    front = change(front, anchor, anchor + r'''
#include "manet-z18-layout.h"
using Z20Log = void (*)(const char *,...);
static std::atomic<Z20Log> z20log{nullptr};
static std::atomic<unsigned> z20lines{0},z20created{0},z20gone{0};
static uint64_t z20base;
extern "C" void z20_trace(Z20Log log) { z20log.store(log); }
extern "C" bool z20_ready(uint64_t *baseline,unsigned *gone) {
 *baseline=z20base;
 *gone=z20gone.load();
 return z20created.load()==2 && *gone==2;
}
#define Z20_NOTE(...) do { auto logger=z20log.load(); \
 if(logger && z20lines.fetch_add(1)<48)logger("manet-z20g: " __VA_ARGS__); } while(0)
''')
    # This private device has exactly one producer until CARenderer starts.
    anchor = " NmbBuffer *handle=nmb_buffer_new(gDevice,length,options,nullptr);"
    front = change(front, anchor, ''' if(length==Z18_STORAGE && !z20created.load())
  z20base=nmb_device_current_allocated_size(gDevice);
''' + anchor + '''
 if(handle && length==Z18_STORAGE)z20created++;''')
    front = change(front, " nmb_buffer_release(_handle);", ''' bool copyBuffer=_handle && nmb_buffer_length(_handle)==Z18_STORAGE;
 nmb_buffer_release(_handle);
 if(copyBuffer)z20gone++;''')
    # Only structural metadata from this test tree. Never log resource contents.
    hooks = [
        (' auto *p=new NBRenderDescriptor();',
         r''' Z20_NOTE("pipeline vs=%.48s fs=%.48s fmt=%u blend=%u src=%u dst=%u\n",d.vertexFunction.name.UTF8String?:"-",d.fragmentFunction.name.UTF8String?:"-",(unsigned)d.colorAttachments[0].pixelFormat,(unsigned)d.colorAttachments[0].blendingEnabled,(unsigned)d.colorAttachments[0].sourceRGBBlendFactor,(unsigned)d.colorAttachments[0].destinationRGBBlendFactor);'''),
        (' NmbRenderPassDescriptor pass={};',
         r''' {auto c=d.colorAttachments[0];Z20_NOTE("pass=%lux%lu fmt=%u load=%u store=%u depth=%u stencil=%u\n",(unsigned long)c.texture.width,(unsigned long)c.texture.height,(unsigned)c.texture.pixelFormat,(unsigned)c.loadAction,(unsigned)c.storeAction,(unsigned)d.depthAttachment.texture.pixelFormat,(unsigned)d.stencilAttachment.texture.pixelFormat);}'''),
        (' const std::array<double,6> values={v.originX,v.originY,v.width,v.height,v.znear,v.zfar};',
         r''' Z20_NOTE("viewport=%.0f,%.0f,%.0f,%.0f\n",v.originX,v.originY,v.width,v.height);'''),
        (' const std::array<uint64_t,4> values={r.x,r.y,r.width,r.height};',
         r''' Z20_NOTE("clip=%lu,%lu,%lu,%lu\n",(unsigned long)r.x,(unsigned long)r.y,(unsigned long)r.width,(unsigned long)r.height);'''),
        (' const uint32_t su=(uint32_t)s,nu=(uint32_t)n,iu=(uint32_t)i,bu=(uint32_t)b;',
         r''' Z20_NOTE("draw=%u start=%lu count=%lu instances=%lu base=%lu\n",(unsigned)t,(unsigned long)s,(unsigned long)n,(unsigned long)i,(unsigned long)b);'''),
        (' if(![(id)b isKindOfClass:[NBBuffer class]]){[self.commandBuffer refuse:@"foreign index buffer"];return;}',
         r''' Z20_NOTE("indexed=%u index=%u count=%lu instances=%lu base=%ld\n",(unsigned)t,(unsigned)k,(unsigned long)n,(unsigned long)i,(long)v);'''),
    ]
    for key, note in hooks:
        if 'new NBRenderDescriptor' in key:key+='\n if(!renderDescriptor(d,p,error)) {'
        if 'foreign index buffer' in key:key+='\n [self.commandBuffer own:b];\n if([self skipDraw])return;'
        front = change(front,key,note+'\n'+key)
    for method, note in [
        ('buffer:(id<MTLBuffer>)buffer offset:(NSUInteger)offset',r'Z20_NOTE("buffer=%u,%lu offset=%lu length=%lu\n",stage,(unsigned long)index,(unsigned long)offset,(unsigned long)buffer.length);'),
        ('bytes:(const void *)bytes length:(NSUInteger)length',r'Z20_NOTE("inline=%u,%lu length=%lu\n",stage,(unsigned long)index,(unsigned long)length);'),
        ('texture:(id<MTLTexture>)texture',r'Z20_NOTE("texture=%u,%lu size=%lux%lu\n",stage,(unsigned long)index,(unsigned long)texture.width,(unsigned long)texture.height);'),
    ]:
        key='- (void)'+method+' index:(NSUInteger)index stage:(uint32_t)stage {'
        front=change(front,key,key+'\n '+note)
    ca=change(ca,'enum { Width',r'''#include <stdbool.h>
#include <unistd.h>
extern bool z20_ready(uint64_t *,unsigned *);
extern void z20_trace(Log);
// Rust returns idle dedicated blocks asynchronously. The allocation gauge
// drops after vkFreeMemory. Waiting for Metal completion alone is too early.
static bool retired20(id<MTLDevice> dev,Log log) {
    CFTimeInterval begin=CACurrentMediaTime();
    uint64_t base=0;
    unsigned gone=0;
    for(unsigned poll=0;;poll++) {
        bool released=z20_ready(&base,&gone);
        uint64_t live=dev.currentAllocatedSize;
        CFTimeInterval elapsed=CACurrentMediaTime()-begin;
        bool ready=released && live<=base;
        if(ready || elapsed>=2.0 || poll>=1000) {
            log("manet-z20g: retired=%u objects=%u base=%llu live=%llu us=%llu\n",
                ready,gone,(unsigned long long)base,(unsigned long long)live,
                (unsigned long long)(elapsed*1000000.0));
            return ready;
        }
        usleep(2000);
    }
}
enum { Width''')
    key='        id<MTLDevice> device=queue.device;'
    ca=change(ca,key,key+'\n        if(!retired20(device,log))return;\n        z20_trace(log);')
    ca=change(ca,'@finally { report(log,"end"); }','@finally { z20_trace(NULL);report(log,"end"); }')
    return front,ca

if __name__=='__main__':
    front,ca=generate(Path(sys.argv[1]))
    for name,data in [('front.mm',front),('ca.m',ca)]:
        path=Path(name)
        if path.exists() and path.read_bytes()!=data.encode():raise ValueError(path)
        path.write_bytes(data.encode())
