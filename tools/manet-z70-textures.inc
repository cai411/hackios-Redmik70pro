// Shared only with the synchronous C23 image owner. The binding stays live
// for the process lifetime because the CA caches exchange individual planes.
extern "C" int32_t manet_z70_pair_over(NmV2Device *, const NmV2ResourceInfo *, uint64_t *);
namespace pair70 {
static NmV2Device *dev;
static NmV2ResourceInfo res[4];
static id<MTLCommandQueue> owner;
static std::atomic<unsigned> ready{0};
static std::atomic_flag busy=ATOMIC_FLAG_INIT;
}
extern "C" __attribute__((visibility("default"))) int32_t manet_z70_bind(
    id<MTLCommandQueue> q,uint32_t **images) {
    using namespace pair70;
    if(!images || ![q isKindOfClass:[NMV2CommandQueue class]])return -1;
    NMV2DeviceState *st=nm_v2_state(q.device);
    if(!st || !st->_dev || !st->_backendBox || !st->_backendBox->_manetDisplay ||
       st->_backendBox->_manetDisplay==st->_dev)return -2;
    unsigned idle=0;
    if(!ready.compare_exchange_strong(idle,1))return -3;
    NmV2ResourceInfo tmp[4]={};
    for(unsigned i=0;i<4;i++){
        const uint32_t size=i?3328u*1792:16384;
        int32_t rc=nm_v2_resource_alloc(st->_dev,i?NM_RES_TEXTURE_2D:NM_RES_BUFFER,
            size,16384,i?NM_FMT_BGRA8_UNORM:NM_FMT_NONE,i?828:16384,i?1792:1,
            i?3328:16384,0,&tmp[i]);
        if(rc || !tmp[i].token_id || tmp[i].size_bytes!=size || !tmp[i].cpu_ptr ||
           ((uintptr_t)tmp[i].cpu_ptr & 3u)){
            for(auto &b:tmp)if(b.token_id)
                nm_v2_resource_destroy(st->_dev,b.token_id,b.token_generation,b.token_kind,b.token_flags);
            ready.store(3,std::memory_order_release);
            return -10-(int)i;
        }
    }
    owner=q;
    dev=st->_dev;
    memcpy(res,tmp,sizeof(res));
    for(unsigned i=0;i<3;i++)images[i]=(uint32_t*)res[i+1].cpu_ptr;
    ready.store(2,std::memory_order_release);
    return 0;
}
extern "C" __attribute__((visibility("default"))) uint32_t manet_z70_submit(
    const uint32_t *front,const uint32_t *back,uint32_t *out) {
    using namespace pair70;
    if(ready.load(std::memory_order_acquire)!=2 || front!=res[1].cpu_ptr ||
       back!=res[2].cpu_ptr || out!=res[3].cpu_ptr ||
       busy.test_and_set(std::memory_order_acquire))return 0;
    uint64_t fence=0;
    int32_t rc=manet_z70_pair_over(dev,res,&fence);
    if(rc || fence<=0x5300 || fence>0x5360){
        ready.store(3,std::memory_order_release);
        fence=0;
    }
    busy.clear(std::memory_order_release);
    return (uint32_t)fence;
}
