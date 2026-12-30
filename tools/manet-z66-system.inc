// Call Metal itself before any explicit native open. Never replace or intercept its result.
static id<MTLDevice> system66(Log log) {
    io_service_t es=IOServiceGetMatchingService(0,IOServiceMatching("IOAcceleratorES"));
    int name=0,cls=0;
    if(es){
        CFTypeRef a=IORegistryEntryCreateCFProperty(es,CFSTR("MetalPluginName"),NULL,0);
        CFTypeRef b=IORegistryEntryCreateCFProperty(es,CFSTR("MetalPluginClassName"),NULL,0);
        name=a && CFEqual(a,CFSTR("HakiosMetal"));
        cls=b && CFEqual(b,CFSTR("HakiosMetalDevice"));
        if(a)CFRelease(a);
        if(b)CFRelease(b);
        IOObjectRelease(es);
    }
    log("manet-c30: discovery66 es=%u name=%d class=%d bundle=%d\n",
        !!es,name,cls,!access("/System/Library/Extensions/HakiosMetal.bundle/HakiosMetal",R_OK));
    id<MTLDevice> d=MTLCreateSystemDefaultDevice();
    log("manet-z6: device=%u class=%s name=%s\n",!!d,d?object_getClassName(d):"-",d?d.name.UTF8String:"-");
    if(d)log("manet-c30: default66 registry=%llu same=%u\n",
             (unsigned long long)d.registryID,d==MTLCreateSystemDefaultDevice());
    return d;
}

void early66(Log log) {
    @autoreleasepool { @try {
        id<MTLDevice> d=system66(log);
        log("manet-c30: early66 device=%d class=%s\n",!!d,d?object_getClassName(d):"-");
    } @catch(NSException *ex) {
        log("manet-c30: early66 exception=%.72s\n",ex.name.UTF8String);
    } }
}
