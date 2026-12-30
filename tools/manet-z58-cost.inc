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
/* Sample only callback zero. Inclusive of wrapper and validation work.
 * Suppress nested operations, preserve the enclosing TLS state. */
static _Thread_local unsigned c58_active;
struct c58_stat {uint64_t ticks;unsigned calls,pixels;};
static struct c58_stat c58_stats[2][10][2];
static inline uint64_t c58_begin(void){
    if(!c58_active || c58_active>2)return 0;
    uint64_t at=mach_absolute_time();
    if(at)c58_active+=2;
    return at;
}
static inline void c58_end(uint64_t at,unsigned op,unsigned long n){
    if(!at)return;
    uint64_t delta=mach_absolute_time()-at;
    c58_active-=2;
    struct c58_stat *s=&c58_stats[c58_active-1][op][n>=96];
    __atomic_fetch_add(&s->ticks,delta,__ATOMIC_RELAXED);
    __atomic_fetch_add(&s->pixels,(unsigned)n,__ATOMIC_RELAXED);ZB_ADD(s->calls);
}
static void c58_dump(void){
    for(unsigned d=0;d<2;d++){
        struct c57_bin *b=c57_bins+d;
        say("manet-z58: desktop=%u calls=%u observed=%u elapsed=%u lead=%u body=%u tail=%u peak=%u slow=%u\n",
            d,b->calls,b->observed,b->elapsed,b->lead,b->body,b->tail,b->peak,b->slow);
        for(unsigned k=0;k<10;k++)for(unsigned w=0;w<2;w++){
            struct c58_stat *s=&c58_stats[d][k][w];
            if(ZB_GET(s->calls))say("manet-z58: target=%u op=%u wide=%u calls=%u pixels=%u us=%llu\n",
                d,k,w,ZB_GET(s->calls),ZB_GET(s->pixels),(unsigned long long)micros(ZB_GET(s->ticks)));
        }
    }
}
