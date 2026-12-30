#include <dlfcn.h>
#include "manet-z20a4-layers.m"
// Private offscreen test only. No CARenderer success is inferred here.
static void draw27(CALayer *tree,IOSurfaceRef surface,id<MTLTexture> texture,Log log) {
    __attribute__((objc_precise_lifetime)) id<MTLTexture> hold=texture;
    if(!surface || !hold || hold.width!=Width || hold.height!=Height ||
       IOSurfaceGetAllocSize(surface)!=Row*Height || IOSurfaceGetBytesPerRow(surface)!=Row)
        return;
    struct z20_request request={.queue=3,.sid=IOSurfaceGetID(surface)};
    if(!manet_z20_snapshot(tree,&request.scene)){
        log("manet-z27: rejected layer tree\n");
        return;
    }
    void *lib=dlopen("/hakios/hakios/libmanetTurnip.dylib",RTLD_NOW|RTLD_NOLOAD);
    int (*draw)(const struct z20_request *,Log)=lib?dlsym(lib,"manet_draw27"):NULL;
    if(!draw){if(lib)dlclose(lib);log("manet-z27: missing draw hook\n");return;}
    uint8_t *bytes=IOSurfaceGetBaseAddress(surface);
    if(!bytes || IOSurfaceLock(surface,0,NULL)){dlclose(lib);return;}
    memset(bytes,0xa7,Row*Height);
    if(IOSurfaceUnlock(surface,0,NULL)){dlclose(lib);return;}
    CFTimeInterval begin=CACurrentMediaTime();
    int rc=draw(&request,log);
    CFTimeInterval elapsed=CACurrentMediaTime()-begin;
    dlclose(lib);
    log("manet-z27: sid=%u layers=%u submit=%d us=%llu\n",request.sid,request.scene.count,
        rc,(unsigned long long)(elapsed*1000000.0));
    if(rc || IOSurfaceLock(surface,kIOSurfaceLockReadOnly,NULL))return;
    unsigned bad=0,pad=0,hash=2166136261u;
    for(unsigned y=0;y<Height;y++){
        for(unsigned x=0;x<Width;x++){
            const uint8_t *p=bytes+y*Row+x*4;
            int red=x<Width/2,blend=y>=Height/4 && y<Height*3/4;
            int v=blend?127:255;
            bad+=abs(p[0]-(red?0:v))>2 || abs(p[1]-(blend?128:0))>2 ||
                 abs(p[2]-(red?v:0))>2 || p[3]!=255;
            for(unsigned k=0;k<4;k++)hash=(hash^p[k])*16777619u;
        }
        for(unsigned x=Width*4;x<Row;x++)pad+=bytes[y*Row+x]!=0xa7;
    }
    if(IOSurfaceUnlock(surface,kIOSurfaceLockReadOnly,NULL))return;
    log("manet-z27: pixels=%u bad=%u padding=%u hash=%08x\n",Width*Height,bad,pad,hash);
}
