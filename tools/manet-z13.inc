// z13 sends only the Metal blit. The plugin owns packet construction and IOKit.
static int z13_commit(id<MTLDevice> device, id<MTLCommandQueue> queue, id<MTLBuffer> src,
                      id<MTLBuffer> dst, void *plugin, Log log) {
    uint64_t (*receipt)(void)=dlsym(plugin,"manet_z13_receipt");
    if(!receipt || receipt()!=0)return 1;
    __attribute__((objc_precise_lifetime)) id<MTLBuffer> ib =
        [device newBufferWithLength:131072 options:MTLResourceStorageModeShared];
    if(!ib || !ib.contents || ib.gpuAddress!=0x1001a0000ULL)return 2;
    @autoreleasepool {
        id<MTLCommandBuffer> cb=[queue commandBuffer];
        id<MTLBlitCommandEncoder> enc=[cb blitCommandEncoder];
        if(!cb || !enc || cb.commandQueue!=queue)return 3;
        log("manet-z13: cb=%s encoder=%s ib=%llx\n",object_getClassName(cb),object_getClassName(enc),ib.gpuAddress);
        [enc copyFromBuffer:src sourceOffset:16384 toBuffer:dst destinationOffset:16384 size:98304];
        [enc endEncoding];
        if(cb.error || cb.status!=MTLCommandBufferStatusNotEnqueued || receipt()!=0)return 4;
        log("manet-z13: commit bytes=98304 offset=16384 before=0\n");
        [cb commit];
        [cb waitUntilCompleted];
        uint64_t value=receipt();
        log("manet-z13: completed=%u error=%d rust_fence=%llu\n",(unsigned)cb.status,!!cb.error,value);
        if(cb.status!=MTLCommandBufferStatusCompleted || cb.error || value!=5)return 5;
    }
    // Allow the submit thread to drop its final retained references.
    usleep(100000);
    return 0;
}
