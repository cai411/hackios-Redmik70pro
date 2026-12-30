#include "manet-z18-layout.h"
#include <stdlib.h>
#include <string.h>
static Log z19_log;
#ifdef MANET_Z20A
static id<MTLCommandQueue> z20_queue;
static void (*z20_layers)(id<MTLCommandQueue>,Log);
#endif
static void z19_missing(const char *cls,const char *sel) {
    if(z19_log)z19_log("manet-z19: missing %.64s %.96s\n",cls,sel);
}
static int z19_metal(Log log) {
    const uint64_t start=manet_zf1_now();
    log("manet-z19: start=%llu\n",(unsigned long long)start);
    void *bundle=dlopen("/hakios/hakios/ManetMetal19",RTLD_NOW|RTLD_LOCAL);
    if(!bundle){log("manet-z19: load failed %.220s\n",dlerror());return 0;}
    typedef id (*Open)(const char*,const char*,uint64_t,void (*)(const char*,const char*));
    Open create=dlsym(bundle,"native_bridge_metal_open");
    const char *(*last)(void)=dlsym(bundle,"nmb_last_error");
    const char *(*runtime)(void)=dlsym(bundle,"nmb_runtime_build");
    size_t (*status)(char*,size_t)=dlsym(bundle,"native_bridge_metal_status");
    if(!create || !last || !runtime || !status){log("manet-z19: no exports\n");return 0;}
    io_service_t svc=IOServiceGetMatchingService(0,IOServiceMatching("AGXAccelerator"));
    uint64_t registry=0;
    if(!svc)return 0;
    kern_return_t rc=IORegistryEntryGetRegistryEntryID(svc,&registry);
    IOObjectRelease(svc);
    if(rc || !registry){log("manet-z19: service rc=%d\n",rc);return 0;}
    char cache[]="/private/var/tmp/manet19.XXXXXX";
    if(!mkdtemp(cache)){log("manet-z19: temp errno=%d\n",errno);return 0;}
    z19_log=log;
    log("manet-z19: loaded=1 runtime=%.48s at=%llu\n",runtime(),(unsigned long long)manet_zf1_now());
    id<MTLDevice> device=create("/hakios/hakios/libmanetTurnip.dylib",cache,registry,z19_missing);
    if(!device){
        const char *err=last();
        log("manet-z19: device failed %.240s\n",err?err:"unknown");
#ifdef MANET_Z19B
        size_t n=err?strnlen(err,1920):0;
        for(unsigned i=240;i<n;i+=240)log("manet-z19: detail offset=%u %.240s\n",i,err+i);
#endif
        return 0;
    }
    log("manet-z19: device=%.80s class=%.80s at=%llu\n",device.name.UTF8String,object_getClassName(device),
        (unsigned long long)manet_zf1_now());
    id<MTLCommandQueue> queue=[device newCommandQueue];
    if(!queue || queue.device!=device){log("manet-z19: no queue\n");return 0;}
#ifdef MANET_Z19B
    log("manet-z19: queue ready at=%llu\n",(unsigned long long)manet_zf1_now());
#endif
    id<MTLBuffer> src=[device newBufferWithLength:Z18_STORAGE options:MTLResourceStorageModeShared];
    id<MTLBuffer> dst=[device newBufferWithLength:Z18_STORAGE options:MTLResourceStorageModeShared];
    volatile uint32_t *a=src.contents,*b=dst.contents;
    if(!a || !b || a==b || src.length!=Z18_STORAGE || dst.length!=Z18_STORAGE){
        log("manet-z19: buffers failed %.160s\n",last());return 0;
    }
    for(unsigned k=0;k<Z18_STORAGE/4;k++){
        unsigned j=k-Z18_GUARD/4;
        a[k]=j<Z18_PAYLOAD/4?z18_pixel(j):z18_sentinel(k,0);
        b[k]=j<Z18_PAYLOAD/4?~z18_pixel(j):z18_sentinel(k,1);
    }
    __atomic_thread_fence(__ATOMIC_SEQ_CST);
    id<MTLCommandBuffer> cmd=[queue commandBuffer];
    id<MTLBlitCommandEncoder> blit=[cmd blitCommandEncoder];
    if(!blit){log("manet-z19: no encoder\n");return 0;}
    [blit copyFromBuffer:src sourceOffset:Z18_GUARD toBuffer:dst destinationOffset:Z18_GUARD size:Z18_PAYLOAD];
    [blit endEncoding];
    const uint64_t before=manet_zf1_now();
    log("manet-z19: blit=%u before=%u\n",Z18_PAYLOAD,(unsigned)cmd.status);
    [cmd commit];
#ifdef MANET_Z19B
    log("manet-z19: committed status=%u at=%llu\n",(unsigned)cmd.status,(unsigned long long)manet_zf1_now());
#endif
    [cmd waitUntilCompleted];
    const uint64_t done=manet_zf1_now();
    char info[192]={0};
    status(info,sizeof(info));
    log("manet-z19: after=%u elapsed_us=%llu status=%.180s\n",(unsigned)cmd.status,(unsigned long long)(done-before),info);
    if(cmd.status!=MTLCommandBufferStatusCompleted || cmd.error){
        log("manet-z19: command failed %.150s\n",cmd.error.localizedDescription.UTF8String);return 0;
    }
    __atomic_thread_fence(__ATOMIC_SEQ_CST);
    unsigned bad=0,guard=0;
    uint32_t hash=2166136261u;
    for(unsigned k=0;k<Z18_STORAGE/4;k++){
        unsigned j=k-Z18_GUARD/4;
        if(j<Z18_PAYLOAD/4){
            uint32_t px=b[k];
            bad+=a[k]!=z18_pixel(j) || px!=a[k];
            hash=(hash^px)*16777619u;
        }else guard+=a[k]!=z18_sentinel(k,0) || b[k]!=z18_sentinel(k,1);
    }
    log("manet-z19: readback=%u bad=%u guard=%u hash=%08x\n",Z18_PAYLOAD/4,bad,guard,hash);
#ifdef MANET_Z20A
    if(!bad && !guard && hash==0xe33359c5u){
        z20_layers=dlsym(bundle,"manet_z20_layers");
        z20_queue=queue;
    }
#endif
    return !bad && !guard && hash==0xe33359c5u && src.length==dst.length;
}
void z6_probe(Log log){
    prior_probe(log);
    @autoreleasepool {
        @try {
            int result=z19_metal(log);
            log("manet-z19: finished=%d\n",result);
#ifdef MANET_Z20A
            if(!result){z20_queue=nil;z20_layers=NULL;}
#endif
        } @catch(NSException *ex){
            log("manet-z19: exception=%.64s reason=%.150s\n",ex.name.UTF8String,ex.reason.UTF8String);
        }
    }
#ifdef MANET_Z20A
    // Drain the copy's autorelease pool before allocating a full-size target.
    if(z20_layers && z20_queue)z20_layers(z20_queue,log);
    z20_queue=nil;
    z20_layers=NULL;
#endif
}
