/* Independent Sover spans. One A2D row per call, zero tail. No live
 * pointers cross the async boundary. Publish only audited, mixed pairs. */
static unsigned c48_width[C23_ROWS],c48_overlap[C23_ROWS];
static unsigned c48_saved,c48_unique,c48_hits,c48_pixels,c48_alpha,c48_down,c48_start,c48_end;
static _Thread_local unsigned c48_ticket;
static unsigned c48_key(const uint32_t *a,const uint32_t *b,unsigned n){
    unsigned mid=n/2;
    unsigned h=(n*131u+a[0])*2654435761u+(b[0]+a[mid]*257u)*2246822519u;
    h^=(b[mid]+a[n-1]*53u+b[n-1]*13u)*0x85ebca77u;
    return (h^(h>>16))|1;
}
static void c48_store(unsigned i){
    unsigned n=c48_width[i];
    const uint32_t *a=c23_src+i*256,*b=c23_base+i*256;
    unsigned key=c48_key(a,b,n);
    struct c23_cached *s=c23_cache+C23_SETS+(key>>21);
    if(!zb_lock(&s->lock))return;
    memcpy(s->fg,a,4*n);memcpy(s->bg,b,4*n);
    memcpy(s->out,c23_dst+i*256,4*n);
    s->used=0;s->width=n;s->alpha=c48_overlap[i];
    ZB_SET(s->key,key);ZB_SET(s->lock,0);
    ZB_ADD(c48_saved);
}
static int c48_span(const uint32_t *a,const uint32_t *b,uint32_t *d,unsigned n,unsigned g){
    if(n<96 || n>=256 || !g || g>2 || !a || !b || !d || a==b || !c23_cache ||
       !c23_window() || zb_partial(a,d,4*n) || zb_partial(b,d,4*n) ||
       (((uintptr_t)a|(uintptr_t)b)&3))return 0;
    unsigned key=c48_key(a,b,n);
    struct c23_cached *s=c23_cache+C23_SETS+(key>>21);
    if(ZB_GET(s->key)==key && zb_lock(&s->lock)){
        int match=s->width==n && !memcmp(a,s->fg,4*n) && !memcmp(b,s->bg,4*n);
        if(match){
            memcpy(d,s->out,4*n);
            struct c23_group *q=c23_groups+g-1;
            __atomic_fetch_add(s->used?&q->reuse:&q->first,n,__ATOMIC_RELAXED);
            if(!s->used)ZB_ADD(c48_unique);
            s->used=1;
            __atomic_fetch_add(&c48_pixels,n,__ATOMIC_RELAXED);
            __atomic_fetch_add(&c48_alpha,s->alpha,__ATOMIC_RELAXED);
            if(g==2)ZB_ADD(c48_down);
            unsigned seq=ZB_ADD(c48_hits);
            if(!seq)ZB_SET(c48_start,(unsigned)c23_time());
            ZB_SET(c48_end,(unsigned)c23_time());
        }
        ZB_SET(s->lock,0);
        if(match)return 1;
    }
    if((c48_ticket++&7) || !zb_lock(&c23_gate))return 0;
    uint64_t now=c23_time();
    if(now<c23_next || now<ZB_GET(c24_touch_until) || !c23_collect() || !c23_window() ||
       c23_slow || c23_failed || c23_sent>=(g==1?32:72) || c23_count>=128)goto done;
    unsigned alpha=c23_overlap(a,b,n);
    if(!alpha)goto done;
    if(c23_batch_group!=g){c23_count=0;c23_batch_group=g;}
    unsigned i=c23_count++;
    c48_width[i]=n;c48_overlap[i]=alpha;
    memcpy(c23_src+256*i,a,n*4);memset(c23_src+256*i+n,0,(256-n)*4);
    memcpy(c23_base+256*i,b,n*4);memset(c23_base+256*i+n,0,(256-n)*4);
    if(c23_count==128){
        if(c23_begin(g-1,256,128)){
            c23_groups[g-1].pairs++;c23_groups[g-1].sources+=2;
            ZB_SET(c23_ready,0);c23_pending=1;
            c23_next=now+(g==1?100000:45000);
            dispatch_async_f(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0),NULL,c23_issue);
        }else c23_count=0;
    }
done:
    ZB_SET(c23_gate,0);return 0;
}
