/* Diagnostic on the existing probe worker only. Exercise QuartzCore's actual
 * metallib with a BGRA8 attachment. Do not substitute a test command on screen. */
static void c64_pipeline(id<MTLCommandQueue> queue, const char *route, Log log) {
    @autoreleasepool { @try {
        id<MTLDevice> device=queue.device;
        if(!device)return;
        BOOL data=[device respondsToSelector:@selector(newLibraryWithData:error:)];
        BOOL state=[device respondsToSelector:@selector(newRenderPipelineStateWithDescriptor:error:)];
        BOOL surface=[device respondsToSelector:@selector(newTextureWithDescriptor:iosurface:plane:)];
        log("manet-z64: route=%s device=%s data=%d pso=%d iosurface=%d\n",
            route,object_getClassName(device),data,state,surface);
        if(!data || !state)return;
        NSError *error=nil;
        NSData *fat=[NSData dataWithContentsOfFile:@"/System/Library/Frameworks/QuartzCore.framework/default.metallib"
                        options:NSDataReadingMappedIfSafe error:&error];
        const unsigned char *p=fat.bytes;
        // Verified 24B119 universal header and AIR64 slice bounds, big endian.
        const unsigned off=48, size=2711492;
        if(fat.length<off+size || memcmp(p,"\xca\xfe\xba\xbe",4) ||
           memcmp(p+8,"\x01\x00\x00\x17\x00\x00\x00\x0d",8) ||
           CFSwapInt32BigToHost(((const uint32_t *)p)[4])!=off ||
           CFSwapInt32BigToHost(((const uint32_t *)p)[5])!=size ||
           memcmp(p+off,"MTLB",4)){
            log("manet-z64: route=%s invalid AIR64 bytes=%lu error=%ld\n",
                route,(unsigned long)fat.length,(long)error.code);
            return;
        }
        dispatch_data_t air=dispatch_data_create(p+off,size,
            dispatch_get_global_queue(QOS_CLASS_UTILITY,0),^{ (void)fat.length; });
        if(!air)return;
        id<MTLLibrary> lib=[device newLibraryWithData:air error:&error];
        if(!lib){
            log("manet-z64: route=%s library=0 code=%ld reason=%.150s\n",
                route,(long)error.code,error.localizedDescription.UTF8String?:"-");
            return;
        }
        MTLRenderPipelineDescriptor *pd=[NSClassFromString(@"MTLRenderPipelineDescriptor") new];
        pd.vertexFunction=[lib newFunctionWithName:@"image_rect_blit_vert_lpf"];
        pd.fragmentFunction=[lib newFunctionWithName:@"image_rect_blit_frag_lpf"];
        pd.colorAttachments[0].pixelFormat=MTLPixelFormatBGRA8Unorm;
        BOOL ready=pd.vertexFunction && pd.fragmentFunction &&
            pd.colorAttachments[0].pixelFormat==MTLPixelFormatBGRA8Unorm;
        error=nil;
        id<MTLRenderPipelineState> ps=ready?[device newRenderPipelineStateWithDescriptor:pd error:&error]:nil;
        log("manet-z64: route=%s library=1 image_rect_blit_lpf vs=%d fs=%d format=%u pipeline=%d code=%ld reason=%.120s\n",
            route,!!pd.vertexFunction,!!pd.fragmentFunction,(unsigned)pd.colorAttachments[0].pixelFormat,
            ps && ps.device==device,(long)error.code,error.localizedDescription.UTF8String?:"-");
    } @catch(NSException *ex) {
        log("manet-z64: route=%s exception=%.48s reason=%.120s\n",
            route,ex.name.UTF8String,ex.reason.UTF8String?:"-");
    } }
}
