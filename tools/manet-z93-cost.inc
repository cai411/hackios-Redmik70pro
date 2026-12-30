/* Every eighth bound polygon: all worker endpoints, operator time for
 * index zero only. No blocking. Never add per-worker durations to wall time. */
struct c93_probe {
    uint64_t first,last,op[4];
    unsigned calls[4],busy;
};
static struct c93_probe c93_probe[256];
static _Thread_local struct c93_probe *c93_active;
struct c93_totals {
    uint64_t lead,span,tail,op[4];
    unsigned jobs,calls[4];
};
static struct c93_totals c93_totals[5];
static inline uint64_t c93_begin(void){
    struct c93_probe *q=c93_active;
    if(!q || q->busy)return 0;
    uint64_t t=mach_absolute_time();
    q->busy=t!=0;return t;
}
static inline void c93_end(uint64_t t,unsigned k){
    if(!t)return;
    struct c93_probe *q=c93_active;
    unsigned j=k<=2 || k==7?0:k==5?2:k==6?3:1;
    q->op[j]+=mach_absolute_time()-t;q->calls[j]++;q->busy=0;
}
static int c93_selected(struct c50_tag t){
    return t.phase76>=2 && t.phase76<=4 && t.polygon && !(t.polygon&7);
}
static void c93_enter(struct c93_probe *q,uint64_t t){
    uint64_t old=__atomic_load_n(&q->first,__ATOMIC_RELAXED);
    while(old>t && !__atomic_compare_exchange_n(&q->first,&old,t,0,__ATOMIC_RELAXED,__ATOMIC_RELAXED)){}
}
static void c93_leave(struct c93_probe *q,uint64_t t){
    uint64_t old=__atomic_load_n(&q->last,__ATOMIC_RELAXED);
    while(old<t && !__atomic_compare_exchange_n(&q->last,&old,t,0,__ATOMIC_RELAXED,__ATOMIC_RELAXED)){}
}
static void c93_join(struct c93_probe *q,unsigned p,uint64_t a,uint64_t b){
    if(a>q->first || q->first>q->last || q->last>b || q->busy)return;
    struct c93_totals *s=c93_totals+p;
    ZB_ADD(s->jobs);
    __atomic_fetch_add(&s->lead,q->first-a,__ATOMIC_RELAXED);
    __atomic_fetch_add(&s->span,q->last-q->first,__ATOMIC_RELAXED);
    __atomic_fetch_add(&s->tail,b-q->last,__ATOMIC_RELAXED);
    for(unsigned j=0;j<4;j++)if(q->calls[j]){
        __atomic_fetch_add(&s->op[j],q->op[j],__ATOMIC_RELAXED);
        __atomic_fetch_add(&s->calls[j],q->calls[j],__ATOMIC_RELAXED);
    }
}
static void c93_dump(void){
    for(unsigned p=2;p<=4;p++){
        struct c93_totals *s=c93_totals+p;
        say("manet-z93: p=%u jobs=%u lead=%llu span=%llu tail=%llu tex=%llu mask=%llu matrix=%llu over=%llu tc=%u mc=%u xc=%u bc=%u\n",
            p*2,s->jobs,micros(s->lead),micros(s->span),micros(s->tail),
            micros(s->op[0]),micros(s->op[1]),micros(s->op[2]),micros(s->op[3]),
            s->calls[0],s->calls[1],s->calls[2],s->calls[3]);
    }
}
