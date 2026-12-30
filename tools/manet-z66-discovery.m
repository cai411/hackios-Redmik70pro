// The published IOAcceleratorES names this bundle. The actual manet
// user client belongs to AGXAccelerator, not to the ES discovery port.
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#import <IOKit/IOKitLib.h>
#import <objc/runtime.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <dlfcn.h>
#include <unistd.h>
#include "NativeMetalV2FFI.h"

@interface _MTLDevice : NSObject
@end
@interface HakiosMetalDevice : _MTLDevice
- (instancetype)initWithAcceleratorPort:(io_service_t)service;
@end
@protocol ManetDeviceFactory
- (instancetype)initWithAcceleratorPort:(io_service_t)service;
@end

static void report66(const char *stage, uint64_t reg) {
    char line[160];
    int n=snprintf(line,sizeof(line),"manet-c30: native66 stage=%s registry=%llu\n",
                   stage,(unsigned long long)reg);
    if(n>0 && n<(int)sizeof(line))write(STDERR_FILENO,line,(size_t)n);
}

@implementation HakiosMetalDevice
- (instancetype)initWithAcceleratorPort:(io_service_t)service {
    self=[super init];
    if(!self)return nil;
    const char *proc=getprogname();
    if(!proc || strcmp(proc,"backboardd"))return nil;
    if(!service || !IOObjectConformsTo(service,"IOAcceleratorES")){
        report66("wrong-service",0);
        return nil;
    }
    io_service_t gpu=IOServiceGetMatchingService(0,IOServiceMatching("AGXAccelerator"));
    if(!gpu){report66("no-accelerator",0);return nil;}
    @try {
        uint64_t reg=0;
        if(IORegistryEntryGetRegistryEntryID(gpu,&reg)!=KERN_SUCCESS || !reg)return nil;
        report66("matched",reg);
        // ObjC classes in the backend must stay mapped for the process lifetime.
        static void *backend;
        static dispatch_once_t once;
        dispatch_once(&once,^{
            backend=dlopen("/hakios/hakios/NativeAdrenoMetal.bundle/NativeAdrenoMetal",
                           RTLD_NOW|RTLD_LOCAL);
        });
        Class cls=objc_getClass("NativeAdrenoMetalDevice");
        if(!backend || !cls || ![cls isSubclassOfClass:[_MTLDevice class]] ||
           ![cls instancesRespondToSelector:@selector(initWithAcceleratorPort:)]){
            report66("missing-backend",reg);
            return nil;
        }
        // Preserve the existing ABI handshake. The z45 driver expects
        // discovery on queue 1 and the live presentation service on queue 2.
        __typeof__(&nm_v2_device_create) make=dlsym(backend,"nm_v2_device_create");
        __typeof__(&nm_v2_device_get_info) info=dlsym(backend,"nm_v2_device_get_info");
        __typeof__(&nm_v2_device_destroy) destroy=dlsym(backend,"nm_v2_device_destroy");
        if(!make || !info || !destroy)return nil;
        NmV2Device *temp=NULL;
        NmV2DeviceInfo caps={0};
        int status=make(gpu,&temp);
        int readback=(!status && temp)?info(temp,&caps):-1;
        if(temp)destroy(temp);
        if(status || readback || caps.chip_id!=0x43051401 || caps.gmem_bytes!=0x300000 ||
           caps.va_start!=0x100000000ULL || caps.va_size!=0x200000 || caps.max_bo_bytes!=262144){
            report66("caps-rejected",reg);
            return nil;
        }
        id<MTLDevice> device=(id<MTLDevice>)[(id<ManetDeviceFactory>)[cls alloc]
                                             initWithAcceleratorPort:gpu];
        if(!device || strcmp(object_getClassName(device),"NMV2MetalDevice") ||
           device.registryID!=reg || ![device conformsToProtocol:@protocol(MTLDevice)] ||
           ![device.name isEqualToString:@"Qualcomm Adreno 750 (NativeMetal V2)"]){
            report66("device-rejected",reg);
            return nil;
        }
        report66("returned",reg);
        return (HakiosMetalDevice *)device;
    } @catch(NSException *e) {
        report66("exception",0);
        return nil;
    } @finally { IOObjectRelease(gpu); }
}
@end
