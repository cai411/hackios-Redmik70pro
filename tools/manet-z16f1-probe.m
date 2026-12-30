// Keep the existing private discovery and FFI lifetime. Report absolute
// microseconds on the display clock, including the synchronous present call.
#include <stdint.h>
extern int manet_zf1_queue_ready(void);
extern uint64_t manet_zf1_now(void);
static uint64_t begin_probe,begin_load,end_load,begin_device,end_device,end_queue,commit,retired;
#define z6_probe system_metal_check
#include "manet-var53c37z6.m"
#undef z6_probe
#include "NativeMetalV2FFI.h"
#ifdef MANET_Z10
#ifdef MANET_Z15
#include "manet-z15.inc"
#elif defined(MANET_Z14)
#include "manet-z14.inc"
#else
#include "manet-var53c37z10.inc"
#endif
#define EXPECT_BO 262144
#else
#define EXPECT_BO 0
#endif

@protocol ManetNativeInit
- (instancetype)initWithAcceleratorPort:(io_service_t)port;
@end

static void inspect_native(io_service_t service, Log log) {
#ifdef MANET_Z9A
    // XNU attaches the APFS root at /hakios. The plugin directory is below
    // the volume's own hakios/ alongside the injected dylib's lib/ directory.
    const char *path="/hakios/hakios/NativeAdrenoMetal.bundle/NativeAdrenoMetal";
    if (access("/hakios/hakios/NativeAdrenoMetal.publish",F_OK)) {
        log("manet-z9: marker errno=%d\n",errno);
        return;
    }
    if (access(path,R_OK)) {
        log("manet-z9: bundle errno=%d\n",errno);
        return;
    }
#else
    const char *path="/hakios/NativeAdrenoMetal.bundle/NativeAdrenoMetal";
    if (access("/hakios/NativeAdrenoMetal.publish",F_OK) || access(path,R_OK)) {
        log("manet-z9: missing file errno=%d\n",errno);
        return;
    }
#endif
    log("manet-z9: loading\n");
    // Objective-C classes are process-wide. Keep the image mapped until reboot.
    begin_load=manet_zf1_now();
    void *h=dlopen(path,RTLD_NOW|RTLD_LOCAL);
    end_load=manet_zf1_now();
    if (!h) { log("manet-z9: dlerror=%.200s\n",dlerror()); return; }
    __typeof__(&nm_v2_device_create) make=dlsym(h,"nm_v2_device_create");
    __typeof__(&nm_v2_device_get_info) read_info=dlsym(h,"nm_v2_device_get_info");
    __typeof__(&nm_v2_device_destroy) destroy=dlsym(h,"nm_v2_device_destroy");
    Class cls=objc_getClass("NativeAdrenoMetalDevice");
    int ok=make && read_info && destroy && cls &&
        [cls instancesRespondToSelector:@selector(initWithAcceleratorPort:)];
    log("manet-z9: loaded=1 api=%d class=%d\n",ok,!!cls);
    if(!ok)return;
    NmV2Device *device=NULL;
    NmV2DeviceInfo i={0};
    int rc=make(service,&device);
    int info=(!rc && device)?read_info(device,&i):-1;
    log("manet-z9: ffi=%d info=%d chip=%08x gmem=%u va=%llx size=%llx bo=%llu\n",
        rc,info,i.chip_id,i.gmem_bytes,i.va_start,i.va_size,i.max_bo_bytes);
    if(device)destroy(device);
    if(rc || info || i.chip_id!=0x43051401 || i.gmem_bytes!=0x300000 ||
       i.va_start!=0x100000000ULL || i.va_size!=0x200000 || i.max_bo_bytes!=EXPECT_BO) return;
    log("manet-z9: ffi_closed=1 init\n");
    __weak id weakDev=nil, weakQueue=nil;
    @autoreleasepool {
        begin_device=manet_zf1_now();
        id<MTLDevice> d=(id<MTLDevice>)[(id<ManetNativeInit>)[cls alloc] initWithAcceleratorPort:service];
        end_device=manet_zf1_now();
        weakDev=d;
        if(!d){log("manet-z9: init=nil\n");return;}
        uint64_t registry=0;
        int haveID=IORegistryEntryGetRegistryEntryID(service,&registry)==KERN_SUCCESS && registry;
        log("manet-z9: device=%s registry=%llu port_id=%llu name=%s\n",
            object_getClassName(d),d.registryID,haveID?registry:0ULL,d.name.UTF8String);
        if(strcmp(object_getClassName(d),"NMV2MetalDevice") ||
           ![d.name isEqualToString:@"Qualcomm Adreno 750 (NativeMetal V2)"] ||
           (haveID && d.registryID!=registry))return;
        id<MTLCommandQueue> q=[d newCommandQueue];
        end_queue=manet_zf1_now();
        weakQueue=q;
        log("manet-z9: queue=%s same=%d submitted=0\n",q?object_getClassName(q):"-",q && q.device==d);
#ifdef MANET_Z10
#ifdef MANET_Z15
#ifdef MANET_Z16
        if(q && q.device==d) {
            unsigned (*present)(id<MTLCommandQueue>,uint32_t *)=dlsym(h,"manet_z16_present");
            uint32_t result[4]={};
            if(!present || !manet_zf1_queue_ready()){
                log("manet-z16f1: no open presenter\n");
                return;
            }
            commit=manet_zf1_now();
            log("manet-z16u: commit api=%u queue=%s\n",!!present,object_getClassName(q));
            unsigned status=present(q,result);
            retired=manet_zf1_now();
            log("manet-z16u: status=%u state=%u jobs=%u fence=%u surface=%u\n",
                status,result[0],result[1],result[2],result[3]);
        }
#endif
        if(q && q.device==d)z15_draw(d,q,h,log);
#elif defined(MANET_Z14)
        if(q && q.device==d)z14_draw(d,q,h,log);
#elif defined(MANET_Z13)
        if(q && q.device==d)z10_buffers(d,log,q,h);
#else
        if(q && q.device==d)z10_buffers(d,log);
#endif
#endif
    }
    log("manet-z9: freed_device=%d freed_queue=%d\n",!weakDev,!weakQueue);
}

void z6_probe(Log log) {
    begin_probe=manet_zf1_now();
    system_metal_check(log);
    io_service_t s=IOServiceGetMatchingService(0,IOServiceMatching("AGXAccelerator"));
    if(!s){log("manet-z9: service missing\n");return;}
    @autoreleasepool {
        @try { inspect_native(s,log); }
        @catch(NSException *ex){log("manet-z9: exception=%s reason=%.120s\n",
                                 ex.name.UTF8String,ex.reason.UTF8String);}
        @finally {IOObjectRelease(s);}
    }
    log("manet-z16f1: probe start=%llu load=%llu loaded=%llu init=%llu device=%llu queue=%llu commit=%llu returned=%llu\n",
        begin_probe,begin_load,end_load,begin_device,end_device,end_queue,commit,retired);
    log("manet-z9: done\n");
}
