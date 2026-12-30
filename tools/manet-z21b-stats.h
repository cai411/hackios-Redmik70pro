/* A slot is private to a drawing thread until process exit. The last slot
 * can also be used by excess workers. Relaxed increments make that safe.
 * Audit results and rejection flags remain global. Only accounting moves. */
enum { ZP_LANES=32, ZP_D=12*8, ZP_F=4*4, ZP_STRIDE=ZP_D+ZP_F, ZP_OPS=11 };
struct zp_count { uint64_t fast,skipped; unsigned calls; };
struct zp_time { uint64_t ticks,peak; unsigned calls,samples; };
struct __attribute__((aligned(128))) zp_lane {
    struct zp_count count[3*ZP_STRIDE];
    struct zp_time timing[ZP_OPS];
    unsigned fixed;
};
static struct zp_lane zp_workers[ZP_LANES];
static unsigned zp_assigned;
static _Thread_local struct zp_lane *zp_self;
static inline struct zp_lane *zp_worker(void){
    if(__builtin_expect(zp_self==NULL,0)){
        unsigned i=ZB_ADD(zp_assigned);
        zp_self=&zp_workers[i<ZP_LANES?i:ZP_LANES-1];
    }
    return zp_self;
}
struct zp_scope {
    struct zp_count *count;
    struct zp_time *time;
    uint64_t start;
    unsigned ticket;
};
static inline struct zp_scope zp_start(unsigned group,unsigned bin,unsigned op){
    struct zp_lane *w=zp_worker();
    struct zp_scope q={0};
    if(bin<ZP_STRIDE){
        q.count=&w->count[(group-1)*ZP_STRIDE+bin];
        q.ticket=ZB_ADD(q.count->calls);
    }
    /* Multiplicative sampling avoids the power-of-two audit period.
     * Measure the held downward gesture only. No locks or logging here. */
    if(group==2){
        struct zp_time *m=&w->timing[op];
        unsigned i=ZB_ADD(m->calls);
        if(((i*2654435761u+(unsigned)(w-zp_workers)*2246822519u+
             op*0x7feb352du)>>26)==13){
            q.time=m;
            q.start=mach_absolute_time();
        }
    }
    return q;
}
static inline void zp_end(struct zp_scope *q){
    if(__builtin_expect(q->time!=NULL,0)){
        uint64_t ticks=mach_absolute_time()-q->start;
        struct zp_time *m=q->time;
        __atomic_fetch_add(&m->ticks,ticks,__ATOMIC_RELAXED);
        ZB_ADD(m->samples);
        uint64_t old=__atomic_load_n(&m->peak,__ATOMIC_RELAXED);
        while(old<ticks && !__atomic_compare_exchange_n(&m->peak,&old,ticks,0,
              __ATOMIC_RELAXED,__ATOMIC_RELAXED)){}
    }
}
#define ZP_SCOPE(g,b,k) struct zp_scope profile __attribute__((cleanup(zp_end)))=zp_start(g,b,k)
static struct zp_count zp_sum(unsigned g,unsigned bin){
    struct zp_count all={0};
    for(unsigned i=0;i<ZP_LANES;i++){
        struct zp_count *p=&zp_workers[i].count[g*ZP_STRIDE+bin];
        all.calls+=ZB_GET(p->calls);
        all.fast+=ZB_GET(p->fast);
        all.skipped+=ZB_GET(p->skipped);
    }
    return all;
}
static unsigned zp_fixed(void){
    unsigned n=0;
    for(unsigned i=0;i<ZP_LANES;i++)n+=ZB_GET(zp_workers[i].fixed);
    return n;
}
static void zp_dump(unsigned armed,unsigned packed){
    unsigned workers=0;
    for(unsigned k=0;k<ZP_OPS;k++){
        uint64_t ticks=0,peak=0;
        unsigned rows=0,samples=0;
        for(unsigned i=0;i<ZP_LANES;i++){
            struct zp_time *t=&zp_workers[i].timing[k];
            unsigned n=ZB_GET(t->calls);
            if(n)workers|=1u<<i;
            rows+=n;samples+=ZB_GET(t->samples);
            ticks+=ZB_GET(t->ticks);
            uint64_t p=ZB_GET(t->peak);
            if(p>peak)peak=p;
        }
        say("manet-z21b: drag %u %u %u %llu %llu\n",k,rows,samples,
            (unsigned long long)ticks,(unsigned long long)peak);
    }
    say("manet-z21b: totals %u %u %u %u %u %u\n",ZB_GET(zp_assigned),
        __builtin_popcount(workers),timebase.numer,timebase.denom,armed,packed);
}
