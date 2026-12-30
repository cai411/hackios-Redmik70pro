typedef struct NativeAdrenoAbiSubmitBuffer NativeAdrenoAbiSubmitBuffer;
#include "NativeAdrenoABI.h"
struct Z12Submit {
    uint32_t magic,method;
    struct NativeAdrenoAbiSubmitManifestFlexHdr header;
    struct NativeAdrenoAbiSubmitBuffer ib;
    struct NativeAdrenoAbiSubmitAccess access[2];
};
_Static_assert(sizeof(struct Z12Submit)==128,"tunnel + ABI v2 Method 21");
static kern_return_t z12_wait(io_connect_t conn,uint64_t fence,uint64_t timeout) {
    const struct {
        uint32_t magic,method;
        struct NativeAdrenoAbiWaitFence wait;
    } req={0x4e544e4c,NativeAdrenoMethodWaitFence,{fence,timeout}};
    return IOConnectCallStructMethod(conn,0,&req,sizeof(req),NULL,NULL);
}
static kern_return_t z12_submit(io_connect_t conn,id<MTLDevice> d,Log log) {
#ifdef MANET_Z12A
    enum { ibCapacity=131072 };
#else
    enum { ibCapacity=16384 };
#endif
    __attribute__((objc_precise_lifetime)) id<MTLBuffer> ib=
        [d newBufferWithLength:ibCapacity options:MTLResourceStorageModeShared];
    volatile uint32_t *p=ib.contents;
    if(!p || ib.length!=ibCapacity || ib.device!=d || !ib.gpuAddress)return KERN_FAILURE;
    for(unsigned j=0;j<24;j++){
        unsigned k=6*j;
        p[k]=0x70758005u; p[k+1]=1024;
        p[k+2]=0x1e4000+j*4096; p[k+3]=1;
        p[k+4]=0x1c4000+j*4096; p[k+5]=1;
    }
    struct Z12Submit wire={
        0x4e544e4c,NativeAdrenoMethodSubmitManifestFlex,
        {1,2,NativeAdrenoManifestFlagHasManifest|NativeAdrenoManifestFlagComplete|
             NativeAdrenoManifestFlagHasCpuTags,0,2,0,0,1},
        {3,ib.gpuAddress,576},
        {{1,4,NativeAdrenoAccessFlagRead|24,0},{2,4,NativeAdrenoAccessFlagWrite|24,0}}
    };
    struct NativeAdrenoAbiSubmitReply rep={0};
    size_t n=sizeof(rep);
    int before=z12_wait(conn,5,0)!=0;
    p[1]=1023;
    __atomic_thread_fence(__ATOMIC_SEQ_CST);
    int reject=IOConnectCallStructMethod(conn,0,&wire,sizeof(wire),&rep,&n)==kIOReturnBadArgument;
    p[1]=1024;
    __atomic_thread_fence(__ATOMIC_SEQ_CST);
    log("manet-z12u: ib=%llx bytes=576 before_reject=%d invalid_reject=%d\n",
        wire.ib.iova,before,reject);
    if(!before || !reject)return KERN_FAILURE;
    n=sizeof(rep);
    rep.fence=0;
    kern_return_t rc=IOConnectCallStructMethod(conn,0,&wire,sizeof(wire),&rep,&n);
    log("manet-z12u: submit=%x reply=%u fence=%llu\n",rc,(unsigned)n,rep.fence);
    if(rc || n!=8 || rep.fence!=5)return KERN_FAILURE;
    kern_return_t poll=z12_wait(conn,rep.fence,0);
    kern_return_t wait=z12_wait(conn,rep.fence,1000000000);
    int future=z12_wait(conn,rep.fence+1,0)!=0;
    int replay=IOConnectCallStructMethod(conn,0,&wire,sizeof(wire),&rep,&n)==kIOReturnNotReady;
    log("manet-z12u: poll=%x wait=%x future_reject=%d replay_reject=%d\n",poll,wait,future,replay);
    return !poll && !wait && future && replay ? KERN_SUCCESS : KERN_FAILURE;
}
