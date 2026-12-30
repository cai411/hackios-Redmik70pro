/* A complete, post-filter source-over layer on the contiguous 828-wide
 * intermediate. The CA23 surfaces have a different (832 pixel) pitch.
 * Borrow the live target only through the synchronous polygon join.
 * No prior frame, opacity guess, or untouched pixel supplies coverage. */
struct c100_stats {
    unsigned candidates,armed,empty,peak,mixed,invalid,submitted,applied,replay,stale;
};
static struct c100_stats c100;
static unsigned c100_owner,c100_abort;
static struct c75_row c100_rows[CA23_HEIGHT];
/* The first failure survives any subsequent cancellation on other workers. */
enum { R101_APPLIED, R101_DIRECT, R101_EMPTY, R101_RANGE, R101_LOCK,
       R101_ALIAS, R101_CAP, R101_DUP, R101_DISABLED, R101_PARTIAL,
       R101_RELEASE, R101_CHANGED, R101_CLOSED, R101_QUOTA, R101_PENDING,
       R101_BEGIN, R101_FENCE, R101_CHANGED_AFTER };
struct c101_trace {
    uint64_t start;
    unsigned task,poly,reason,covered,overlap,clear,opaque,blank,other,external;
    unsigned join,issue,replay,elapsed,held;
};
static struct c101_trace c101_trace[6],*c101_now;
static unsigned c101_direct;
static void c101_fail(unsigned reason){
    unsigned expected=0;
    __atomic_compare_exchange_n(&c100_abort,&expected,reason,0,__ATOMIC_RELAXED,__ATOMIC_RELAXED);
}
static void c101_dump(void){
    say("manet-z101: direct=%u\n",c101_direct);
    for(unsigned i=0;i<c100.armed && i<6;i++){
        struct c101_trace a=c101_trace[i];
        say("manet-z101r: i=%u task=%u poly=%u reason=%u covered=%u overlap=%u clear=%u opaque=%u blank=%u other=%u external=%u\n",
            i,a.task,a.poly,a.reason,a.covered,a.overlap,a.clear,a.opaque,a.blank,a.other,a.external);
        say("manet-z101t: i=%u start=%llu join=%u held=%u issue=%u replay=%u elapsed=%u\n",
            i,(unsigned long long)a.start,a.join,a.held,a.issue,a.replay,a.elapsed);
    }
}
static int c100_open(struct c50_tag *t,const struct c40_vertex *v,unsigned n){
    if(ZB_GET(c76_held)!=4 || !c90_target(t) || t->height!=CA23_HEIGHT ||
       !c87_bounds(v,n) || !c23_window() || ZB_GET(c41_on))return 0;
    ZB_ADD(c100.candidates);
    if(!zb_lock(&c23_gate))return 0;
    if(c100.armed>=6 || c100.submitted>=2 || c23_time()<ZB_GET(c24_touch_until) ||
       !c23_collect() || !c72_allowed(1) || ZB_GET(c76_held)!=4){
        ZB_SET(c23_gate,0);return 0;
    }
    c101_now=c101_trace+c100.armed;
    *c101_now=(struct c101_trace){.start=c23_time(),.task=t->task,.poly=t->polygon};
    if(!c88_old)c88_old=calloc(C23_CAP,sizeof(*c88_old));
    c74_saved=0;c23_count=0;c100.armed++;
    memset(c100_rows,0,sizeof(c100_rows));
    ZB_SET(c100_abort,0);
    t->phase76=4;
    ZB_SET(c100_owner,t->polygon);
    return 1;
}
static void c100_replay(struct c75_row *row,uint32_t *d,unsigned y){
    for(unsigned i=0;i<row->count;i++){
        struct c75_run r=row->run[i];
        if(r.mixed&C88_COPY)continue;
        unsigned pos=y*CA23_PITCH+r.x;
        if(memcmp(d+r.x,c88_saved(r.mixed,pos),r.n*4)){ZB_ADD(c100.stale);continue;}
        zf_over((const void *)(c23_src+pos),(const void *)(c23_base+pos),(void *)(d+r.x),r.n);
        C76_ADD(c100.replay,r.n);
    }
    row->count=0;
}
static int c101_external(uintptr_t image,const uint32_t *p,unsigned n){
    uintptr_t a=(uintptr_t)p,b=a+4*n;
    return p && !(a&3) && b>=a && (b<=image || a>=image+3312u*1792);
}
static int c100_span(struct c50_tag t,uint32_t *d,const uint32_t *bg,const uint32_t *fg,unsigned long n){
    uintptr_t off=(uintptr_t)d-t.image;
    if(!n || n>828 || !d || (off&3) || off>=3312u*CA23_HEIGHT || off%3312+4*n>3312){
        c101_fail(R101_RANGE);return 0;
    }
    unsigned y=off/3312,x=off%3312/4;
    struct c75_row *row=c100_rows+y;
    if(!zb_lock(&row->lock)){c101_fail(R101_LOCK);return 0;}
    int ok=0;
    unsigned why=R101_ALIAS;
    if(ZB_GET(c100_abort) || !c101_external(t.image,fg,n) ||
       (d!=bg && !c101_external(t.image,bg,n)))goto fail;
    if(row->count>=8){why=R101_CAP;goto fail;}
    for(unsigned j=0;j<row->count;j++){
        struct c75_run r=row->run[j];
        if(x<r.x+r.n && x+n>r.x){why=R101_DUP;goto fail;}
    }
    unsigned pos=y*CA23_PITCH+x,kind=C88_COPY;
    /* Only exact identities can skip the blend. No row is estimated from samples. */
    if(!fg[0] && !memcmp(fg,c77_blank,4*n)){
        if(d!=bg)memcpy(d,bg,n*4);
        C76_ADD(c101_now->blank,n);
    }else if(!bg[0] && !memcmp(bg,c77_blank,4*n)){
        memcpy(d,fg,n*4);C76_ADD(c101_now->clear,n);
    }else if(c77_opaque(fg,n)){
        memcpy(d,fg,n*4);C76_ADD(c101_now->opaque,n);
    }else{
        unsigned mixed=c23_overlap(fg,bg,n);
        if(!mixed){
            zf_over((const void *)fg,(const void *)bg,(void *)d,n);
            C76_ADD(c101_now->other,n);
        }else{
            kind=mixed;
            if(d!=bg){
                if(!c88_old)goto fail;
                memcpy(c88_old+pos,d,n*4);kind|=C88_OUT;
                C76_ADD(c101_now->external,n);
            }
            memcpy(c23_src+pos,fg,n*4);memcpy(c23_base+pos,bg,n*4);
            C76_ADD(c101_now->overlap,mixed);
        }
    }
    row->run[row->count++]=(struct c75_run){x,n,kind};
    C76_ADD(c101_now->covered,n);
    ok=1;goto done;
fail:
    c101_fail(why);c100_replay(row,d-x,y);
done:
    ZB_SET(row->lock,0);return ok;
}
/* Resolved spans are already final. Insert them as identity pairs only if a
 * real blend shares this layer. Never replay or overwrite those spans. */
static int c101_check(uint32_t *base,unsigned prepare){
    for(unsigned y=0;y<1792;y++){
        const struct c75_row *row=c100_rows+y;
        for(unsigned j=0;j<row->count;j++){
            struct c75_run r=row->run[j];
            unsigned pos=y*832+r.x;
            uint32_t *p=base+828*y+r.x;
            if(prepare && (r.mixed&C88_COPY)){
                memcpy(c23_src+pos,p,4*r.n);memset(c23_base+pos,0,4*r.n);
            }else if(memcmp(p,c88_saved(r.mixed,pos),4*r.n))return 0;
        }
        if(prepare){
            memset(c23_src+832*y+828,0,16);memset(c23_base+832*y+828,0,16);
        }
    }
    return 1;
}
static int c100_finish(struct c50_tag t){
    ZB_SET(c100_owner,0);
    uint32_t *base=(uint32_t *)t.image;
    struct c101_trace *a=c101_now;
    a->join=(unsigned)(c23_time()-a->start);a->held=ZB_GET(c76_held);
    unsigned why=ZB_GET(c100_abort);
    if(a->covered>c100.peak)c100.peak=a->covered;
    if(why)goto replay;
    if(!a->covered){why=R101_EMPTY;c100.empty++;goto done;}
    if(a->covered!=828u*1792){why=R101_PARTIAL;goto replay;}
    if(!a->overlap){why=R101_DIRECT;c101_direct++;goto done;}
    if(a->held!=4){why=R101_RELEASE;goto replay;}
    if(!c101_check(base,1)){why=R101_CHANGED;goto replay;}
    if(!c23_window()){why=R101_CLOSED;goto replay;}
    if(!c72_allowed(1)){why=R101_QUOTA;goto replay;}
    if(c23_pending){why=R101_PENDING;goto replay;}
    if(!c72_begin(1,828,1792,1)){why=R101_BEGIN;goto replay;}
    c100.submitted++;c23_groups[1].sources+=2;c23_groups[1].pairs++;
    c23_issue(NULL);a->issue=c23_elapsed;
    if(!c23_accept()){why=R101_FENCE;goto replay;}
    if(!c101_check(base,0)){why=R101_CHANGED_AFTER;goto replay;}
    /* The join still owns the target even if touch-up arrived during the fence. */
    for(unsigned y=0;y<1792;y++){
        const struct c75_row *row=c100_rows+y;
        for(unsigned j=0;j<row->count;j++){
            struct c75_run r=row->run[j];
            if(!(r.mixed&C88_COPY))memcpy(base+828*y+r.x,c23_dst+832*y+r.x,4*r.n);
        }
    }
    c100.applied++;c100.mixed+=a->overlap;goto done;
replay:
    c100.invalid++;
    {
        uint64_t start=c23_time();
        for(unsigned y=0;y<1792;y++)c100_replay(c100_rows+y,base+828*y,y);
        a->replay=(unsigned)(c23_time()-start);
    }
done:
    a->reason=why;a->elapsed=(unsigned)(c23_time()-a->start);
    ZB_SET(c23_gate,0);return why==R101_APPLIED;
}
