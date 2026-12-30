static void z15_draw(id<MTLDevice> device,id<MTLCommandQueue> queue,void *plugin,Log log) {
    uint64_t (*receipt)(void)=dlsym(plugin,"manet_z15_receipt");
    id<MTLRenderPipelineState> (*pipeline)(id<MTLDevice>,unsigned)=dlsym(plugin,"manet_z15_pipeline");
    if(!receipt || !pipeline || receipt()!=0){log("manet-z15u: missing exports\n");return;}
    __weak id weakV=nil,weakD=nil,weakIB=nil,weakT=nil;
    @autoreleasepool {
        enum { bytes=131072, words=32768, offset=16384 };
        id<MTLBuffer> vb=[device newBufferWithLength:bytes options:MTLResourceStorageModeShared];
        id<MTLBuffer> dst=[device newBufferWithLength:bytes options:MTLResourceStorageModeShared];
        __attribute__((objc_precise_lifetime)) id<MTLBuffer> ib=[device newBufferWithLength:bytes options:MTLResourceStorageModeShared];
        weakV=vb;weakD=dst;weakIB=ib;
        volatile uint32_t *v=vb.contents,*d=dst.contents;
        log("manet-z15u: va=%llx,%llx,%llx\n",vb.gpuAddress,dst.gpuAddress,ib.gpuAddress);
        if(!v || !d || !ib.contents || vb.gpuAddress!=0x1001e0000ULL ||
           dst.gpuAddress!=0x1001c0000ULL || ib.gpuAddress!=0x1001a0000ULL)return;
        const float vertices[12]={0,.75,0,1, -.75,-.75,0,1, .75,-.75,0,1};
        uint32_t bits[12];
        memcpy(bits,vertices,sizeof(bits));
        for(unsigned i=0;i<words;i++){
            v[i]=(i>=4096 && i<4108)?bits[i-4096]:0x53100000u^i;
            d[i]=0x75100000u^i;
        }
        MTLTextureDescriptor *td=[NSClassFromString(@"MTLTextureDescriptor")
            texture2DDescriptorWithPixelFormat:MTLPixelFormatBGRA8Unorm width:64 height:64 mipmapped:NO];
        td.usage=MTLTextureUsageRenderTarget;
        td.storageMode=MTLStorageModeShared;
        id<MTLTexture> target=[dst newTextureWithDescriptor:td offset:offset bytesPerRow:256];
        weakT=target;
        if(!target || target.buffer!=dst)return;
        for(unsigned frame=1;frame<=2;frame++) @autoreleasepool {
            uint64_t prior=frame==1?0:5;
            id<MTLRenderPipelineState> ps=pipeline(device,frame);
            MTLRenderPassDescriptor *rp=[NSClassFromString(@"MTLRenderPassDescriptor") renderPassDescriptor];
            if(!target || !ps || !rp){log("manet-z15u: target=%d pso=%d pass=%d\n",!!target,!!ps,!!rp);return;}
            rp.renderTargetArrayLength=1;
            rp.colorAttachments[0].texture=target;
            rp.colorAttachments[0].loadAction=MTLLoadActionClear;
            rp.colorAttachments[0].storeAction=MTLStoreActionStore;
            rp.colorAttachments[0].clearColor=frame==1?(MTLClearColor){0,0,1,1}:(MTLClearColor){1,0,0,1};
            id<MTLCommandBuffer> cb=[queue commandBuffer];
            id<MTLRenderCommandEncoder> enc=[cb renderCommandEncoderWithDescriptor:rp];
            if(!enc){log("manet-z15u: encoder failed %s\n",cb.error.localizedDescription.UTF8String);return;}
            log("manet-z15u: cb=%s encoder=%s pso=%s\n",object_getClassName(cb),object_getClassName(enc),object_getClassName(ps));
            [enc setRenderPipelineState:ps];
            [enc setVertexBuffer:vb offset:offset atIndex:0];
            [enc drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:3];
            [enc endEncoding];
            if(cb.error || receipt()!=prior){log("manet-z15u: encode failed %s\n",cb.error.localizedDescription.UTF8String);return;}
            log("manet-z15u: commit frame=%u 64x64 bgra8 vertices=3 before=%llu\n",frame,receipt());
            [cb commit];
            [cb waitUntilCompleted];
            log("manet-z15u: status=%u error=%d rust_fence=%llu\n",(unsigned)cb.status,!!cb.error,receipt());
            if(cb.error)log("manet-z15u: failure %s\n",cb.error.localizedDescription.UTF8String);
            __atomic_thread_fence(__ATOMIC_SEQ_CST);
            unsigned red=0,blue=0,bad=0,guard=0,src=0;
            uint32_t hash=2166136261u;
            for(unsigned i=0;i<words;i++){
                src+=v[i]!=((i>=4096 && i<4108)?bits[i-4096]:0x53100000u^i);
                uint32_t pixel=d[i];
                if(i<4096 || i>=8192){guard+=pixel!=(0x75100000u^i);continue;}
                int x=i%64,y=(i-4096)/64;
                int inside=y<56 && 2*abs(2*x-63)<2*y-15;
                red+=pixel==0xffff0000u;
                blue+=pixel==0xff0000ffu;
                bad+=pixel!=((inside==(frame==1))?0xffff0000u:0xff0000ffu);
                hash=(hash^pixel)*16777619u;
            }
            log("manet-z15u: red=%u blue=%u bad=%u vertex_bad=%u guard_bad=%u hash=%08x\n",
                red,blue,bad,src,guard,hash);
            if(vb.contents!=(void *)v || dst.contents!=(void *)d ||
               target.buffer!=dst || cb.status!=MTLCommandBufferStatusCompleted || cb.error ||
               receipt()!=4+frame || src || guard || bad){
                log("manet-z15u: check failed frame=%u\n",frame);
                return;
            }
            log("manet-z15u: retired=%u same_buffers=1\n",frame);
        }
        usleep(100000);
    }
    log("manet-z15u: released=%d,%d,%d,%d\n",!weakV,!weakD,!weakIB,!weakT);
}
