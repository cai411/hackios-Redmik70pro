// Two live buffers. Check zero fill and every word through both aliases.
#ifdef MANET_Z12
#include "manet-var53c37z12.inc"
#endif
#ifdef MANET_Z13
#include "manet-z13.inc"
static void z10_buffers(id<MTLDevice> d, Log log, id<MTLCommandQueue> queue, void *plugin) {
#else
static void z10_buffers(id<MTLDevice> d, Log log) {
#endif
    __weak id weakA=nil,weakB=nil;
    @autoreleasepool {
        enum { bytes=131072, words=bytes/4 };
        log("manet-z10: begin bytes=%u\n",bytes);
        id<MTLBuffer> a=[d newBufferWithLength:bytes options:MTLResourceStorageModeShared];
        id<MTLBuffer> b=[d newBufferWithLength:bytes options:MTLResourceStorageModeShared];
        weakA=a;weakB=b;
        volatile uint32_t *p=a.contents,*q=b.contents;
        uint64_t x=a.gpuAddress,y=b.gpuAddress;
        log("manet-z10: a=%d b=%d cpu=%d va=%llx,%llx\n",!!a,!!b,!!p && !!q,x,y);
        if(!p || !q || p==q || a.length!=bytes || b.length!=bytes ||
           a.device!=d || b.device!=d || x<0x100000000ULL || y<0x100000000ULL ||
           x>0x100200000ULL-bytes || y>0x100200000ULL-bytes ||
           (x<y+bytes && y<x+bytes) || ((x|y)&4095))return;
        unsigned dirty=0,bad=0;
        for(unsigned j=0;j<words;j++){
            dirty+=(p[j]!=0)+(q[j]!=0);
            p[j]=0x53100000u^j;
            q[j]=0x75100000u^j;
        }
        uint32_t h=2166136261u,k=h;
        for(unsigned j=0;j<words;j++){
            uint32_t u=p[j],v=q[j];
            bad+=(u!=(0x53100000u^j))+(v!=(0x75100000u^j));
            h=(h^u)*16777619u;
            k=(k^v)*16777619u;
        }
        log("manet-z10: words=%u dirty=%u bad=%u hash=%08x,%08x\n",2*words,dirty,bad,h,k);
#ifdef MANET_Z11
        if(dirty || bad || x!=0x1001e0000ULL || y!=0x1001c0000ULL)return;
#ifdef MANET_Z13
        int rc=z13_commit(d,queue,a,b,plugin,log);
#else
        io_service_t s=IOServiceGetMatchingService(0,IOServiceMatching("AGXAccelerator"));
        io_connect_t conn=0;
        kern_return_t rc=s?IOServiceOpen(s,mach_task_self(),0x4147,&conn):KERN_FAILURE;
        if(s)IOObjectRelease(s);
        if(rc){log("manet-z11u: open=%x\n",rc);return;}
#ifdef MANET_Z12
        rc=z12_submit(conn,d,log);
#else
        const uint32_t request[]={0x4e544e4c,0x5a110001};
        __atomic_thread_fence(__ATOMIC_SEQ_CST);
        rc=IOConnectCallStructMethod(conn,0,request,sizeof(request),NULL,NULL);
#endif
        __atomic_thread_fence(__ATOMIC_SEQ_CST);
        kern_return_t closed=IOServiceClose(conn);
#endif
        unsigned srcBad=0,dstBad=0,guardBad=0;
        uint32_t digest=2166136261u;
        for(unsigned j=0;j<words;j++){
            uint32_t orig=0x53100000u^j,val=q[j];
            srcBad+=p[j]!=orig;
            if(j>=4096 && j<28672)dstBad+=val!=orig;
            else guardBad+=val!=(0x75100000u^j);
            digest=(digest^val)*16777619u;
        }
#ifdef MANET_Z13
        log("manet-z13: rc=%x src_bad=%u dst_bad=%u guard_bad=%u hash=%08x\n",
            rc,srcBad,dstBad,guardBad,digest);
#else
        log("manet-z11u: rc=%x close=%x src_bad=%u dst_bad=%u guard_bad=%u hash=%08x\n",
            rc,closed,srcBad,dstBad,guardBad,digest);
#endif
#endif
        // Keep both objects alive for every read through the non-owning pointers.
        if(a.contents!=(void *)p || b.contents!=(void *)q)log("manet-z10: pointer changed\n");
    }
    log("manet-z10: objects_released=%u,%u\n",!weakA,!weakB);
}
