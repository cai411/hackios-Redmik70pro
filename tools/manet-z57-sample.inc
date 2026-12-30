/* Compare the original point sampler with the exact contiguous source.
 * Never read outside the row or alter shared dispatch tables. */
static unsigned c57_candidates,c57_checked[4],c57_calls[4],c57_bad,c57_rows,c57_pixels,c57_fallback;
static void c57_sample(const struct c46_draw *draw,const uint8_t *info,const uint8_t *sd,
                       unsigned n,uint32_t *d,unsigned flags){
    unsigned k=flags&3;
    const uint32_t *p=c57_source(info,sd,k,n,d);
    if(!p || n<32 || ZB_GET(c57_bad)){
        ZB_ADD(c57_fallback);draw->original[k](sd,n,d,flags);return;
    }
    unsigned seq=ZB_ADD(c57_calls[k]);
    if(ZB_GET(c57_checked[k])<32 || !(seq&255)){
        draw->original[k](sd,n,d,flags);
        if(memcmp(p,d,4*n))ZB_SET(c57_bad,1);
        else ZB_ADD(c57_checked[k]);
        return;
    }
    memcpy(d,p,4*n);ZB_ADD(c57_rows);
    __atomic_fetch_add(&c57_pixels,n,__ATOMIC_RELAXED);
}
/* Index zero is a single sampled worker, not a barrier or a measure of
 * thread idleness. Read its timestamps after synchronous dispatch returns. */
struct c57_bin {unsigned calls,observed,elapsed,lead,body,tail,peak,slow;};
static struct c57_bin c57_bins[2];
static void c57_elapsed(struct c50_slot *slot,uint64_t start,uint64_t end){
    struct c57_bin *b=c57_bins+!!slot->tag.desktop;
    if(end<start || end-start>10000000)return;
    unsigned us=end-start;
    ZB_ADD(b->calls);if(us>=1000)ZB_ADD(b->slow);
    unsigned peak=ZB_GET(b->peak);
    while(peak<us && !__atomic_compare_exchange_n(&b->peak,&peak,us,0,__ATOMIC_RELAXED,__ATOMIC_RELAXED)){}
    if(start>slot->entered || slot->entered>slot->left || slot->left>end)return;
    ZB_ADD(b->observed);
    __atomic_fetch_add(&b->elapsed,us,__ATOMIC_RELAXED);
    __atomic_fetch_add(&b->lead,slot->entered-start,__ATOMIC_RELAXED);
    __atomic_fetch_add(&b->body,slot->left-slot->entered,__ATOMIC_RELAXED);
    __atomic_fetch_add(&b->tail,end-slot->left,__ATOMIC_RELAXED);
}
static void c57_dump(void){
    say("manet-z57: candidates=%u checked=%u bad=%u rows=%u pixels=%u fallback=%u\n",
        c57_candidates,c57_checked[0]+c57_checked[1]+c57_checked[2]+c57_checked[3],
        c57_bad,c57_rows,c57_pixels,c57_fallback);
    for(unsigned i=0;i<2;i++){
        struct c57_bin *b=c57_bins+i;
        say("manet-z57: desktop=%u calls=%u observed=%u elapsed=%u lead=%u body=%u tail=%u peak=%u slow=%u\n",
            i,b->calls,b->observed,b->elapsed,b->lead,b->body,b->tail,b->peak,b->slow);
    }
}
