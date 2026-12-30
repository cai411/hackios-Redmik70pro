/* One owner per polygon, one write per distinct dispatch_apply index.
 * Aggregate only after the synchronous join. All units below are raw ticks
 * until dump. Overlapping lifetimes include any scheduler preemption. */
enum { C109_N=16 };
struct c109_span {uint64_t a,b;unsigned pixels;};
struct c109_group {struct c109_span span[C109_N];unsigned overflow;};
static struct c109_group c109_groups[256];
struct c109_work {
    unsigned jobs,empty,overflow,invalid,callbacks,one,overlap,peak,covered,parts;
    uint64_t duration,active,multi;
};
static struct c109_work c109_work[3];
static int c109_track(struct c50_tag t){
    return t.phase76==4 && t.polygon && (t.polygon==ZB_GET(c100_owner) ||
          (!t.desktop && !(t.polygon&7)));
}
static void c109_join(struct c109_group *q,unsigned bin){
    struct c109_work *s=c109_work+bin;
    if(ZB_GET(q->overflow)){ZB_ADD(s->overflow);return;}
    uint64_t tick[2*C109_N],total=0,active=0,multi=0;
    int delta[2*C109_N];
    unsigned n=0,peak=0,covered=0,parts=0;
    for(unsigned j=0;j<C109_N;j++){
        struct c109_span r=q->span[j];
        if(!r.a && !r.b)continue;
        if(!r.a || r.b<r.a){ZB_ADD(s->invalid);return;}
        total+=r.b-r.a;covered+=r.pixels;parts+=!!r.pixels;
        for(unsigned end=0;end<2;end++){
            uint64_t t=end?r.b:r.a;
            unsigned pos=n++;
            while(pos && tick[pos-1]>t){
                tick[pos]=tick[pos-1];delta[pos]=delta[pos-1];pos--;
            }
            tick[pos]=t;delta[pos]=end?-1:1;
        }
    }
    if(!n){ZB_ADD(s->empty);return;}
    unsigned running=0;
    for(unsigned j=0;j<n;j++){
        if(j && tick[j]>tick[j-1] && running){
            uint64_t d=tick[j]-tick[j-1];
            active+=d;
            if(running>=2)multi+=d;
            if(running>peak)peak=running;
        }
        running+=delta[j];
    }
    ZB_ADD(s->jobs);if(n==2)ZB_ADD(s->one);if(multi)ZB_ADD(s->overlap);
    __atomic_fetch_add(&s->callbacks,n/2,__ATOMIC_RELAXED);
    __atomic_fetch_add(&s->duration,total,__ATOMIC_RELAXED);
    __atomic_fetch_add(&s->active,active,__ATOMIC_RELAXED);
    __atomic_fetch_add(&s->multi,multi,__ATOMIC_RELAXED);
    if(parts){
        __atomic_fetch_add(&s->parts,parts,__ATOMIC_RELAXED);
        __atomic_fetch_add(&s->covered,covered,__ATOMIC_RELAXED);
    }
    unsigned old=ZB_GET(s->peak);
    while(old<peak && !__atomic_compare_exchange_n(&s->peak,&old,peak,0,__ATOMIC_RELAXED,__ATOMIC_RELAXED)){}
}
static void c109_dump_workers(void){
    for(unsigned i=0;i<3;i++){
        struct c109_work *s=c109_work+i;
        say("manet-z109w: bin=%u jobs=%u empty=%u overflow=%u invalid=%u calls=%u one=%u overlap=%u peak=%u parts=%u pixels=%u total=%llu active=%llu multi=%llu\n",
            i,s->jobs,s->empty,s->overflow,s->invalid,s->callbacks,s->one,s->overlap,s->peak,
            s->parts,s->covered,micros(s->duration),micros(s->active),micros(s->multi));
    }
}
