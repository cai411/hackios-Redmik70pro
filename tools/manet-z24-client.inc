/* Swap-scoped BGRA source-over. Only numeric identities and owned
 * snapshots survive callbacks. A swap is not proof of presentation. */
static unsigned c24_epoch,c24_serial,c24_begins,c24_invalid,c24_disabled;
static uintptr_t c24_fb;
static unsigned c24_samples,c24_exact,c24_pairs,c24_complete,c24_sent,c24_conflict;
static unsigned c24_audited,c24_rows,c24_pixels,c24_first,c24_reuse,c24_chains,c24_chain_ok;
static unsigned c24_skipped,c24_nomem,c24_depth;
static unsigned c24_linked,c24_chain_first,c24_chain_reuse;
static uint64_t c24_next;
struct c24_row {
    uintptr_t dst,src;
    unsigned epoch,x,y,n,w,h,stride,depth;
    uint32_t data[CA23_WIDTH];
};
static _Thread_local struct c24_row c24_recent[2];
static _Thread_local unsigned c24_pos;
struct c24_plane {
    uint32_t *f,*b,*o;
    unsigned w,h,pitch,depth;
    uint64_t marks[(C23_CAP+63)/64];
};
static struct c24_plane c24_work,c24_cache[2];
static struct {
    unsigned epoch,group,n,blocked,overlap,fs,bs;
    uintptr_t front,back;
} c24;
static void c24_init(void){
    /* Reserve once, before the first render callback. Pages are touched
     * only up to the observed dimensions. Keep the old fallback on OOM. */
    uint32_t *p=calloc(8*C23_CAP,sizeof(*p));
    if(!p){ZB_SET(c24_nomem,1);ZB_SET(c24_disabled,1);return;}
    c24_work.f=p;c24_work.b=p+C23_CAP;
    for(unsigned i=0;i<2;i++){
        c24_cache[i].f=p+(2+3*i)*C23_CAP;
        c24_cache[i].b=p+(3+3*i)*C23_CAP;
        c24_cache[i].o=p+(4+3*i)*C23_CAP;
    }
}
static void c24_exchange(struct c24_plane *q){
    uint32_t *t=c23_src;c23_src=q->f;q->f=t;
    t=c23_base;c23_base=q->b;q->b=t;
    if(q->o){t=c23_dst;c23_dst=q->o;q->o=t;}
}
static void c24_publish(void){
    /* c23_ready acquire precedes this call. The worker no longer owns
     * these buffers. Never publish partial, failed or unaudited output. */
    struct c24_plane *q=&c24_cache[c24_depth-2];
    c24_exchange(q);
    q->w=c23_request.width;q->h=c23_request.height;q->pitch=c23_request.pitch;
    q->depth=c24_depth;
    memset(q->marks,0,((q->w*q->h+63)/64)*8);
    ZB_ADD(c24_audited);
    if(q->depth>2)ZB_ADD(c24_chain_ok);
    __atomic_fetch_add(&c24_rows,q->h,__ATOMIC_RELAXED);
    __atomic_fetch_add(&c24_pixels,q->w*q->h,__ATOMIC_RELAXED);
}
/* Count new visible pixels, never pitch padding. */
static unsigned c24_mark(struct c24_plane *q,unsigned pos,unsigned n){
    unsigned added=0;
    while(n){
        unsigned bit=pos&63,take=n<64-bit?n:64-bit;
        uint64_t mask=(~(uint64_t)0>>(64-take))<<bit;
        uint64_t *word=q->marks+(pos>>6);
        added+=__builtin_popcountll(mask & ~*word);
        *word|=mask;pos+=take;n-=take;
    }
    return added;
}
/* Fail closed on overlapping or unbalanced swaps. The epoch is
 * published only after a successful begin and cleared before end. */
static void c24_stop(void){
    ZB_SET(c24_disabled,1);ZB_SET(c24_epoch,0);ZB_ADD(c24_invalid);
}
static void c24_begin(uintptr_t fb){
    if(!ZB_GET(c23_active) || ZB_GET(c24_disabled))return;
    /* Leave the first touch interval free of capture and snapshot work.
     * An end without a tracked begin is ignored by c24_end. */
    if(!ZB_GET(c24_fb) && c23_time()<ZB_GET(c24_touch_until))return;
    uintptr_t empty=0;
    if(!fb || !__atomic_compare_exchange_n(&c24_fb,&empty,fb,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE)){
        c24_stop();return;
    }
    ZB_ADD(c24_begins);
    ZB_SET(c24_epoch,ZB_ADD(c24_serial)+1);
}
static void c24_end(uintptr_t fb){
    if(!ZB_GET(c23_active) || ZB_GET(c24_disabled))return;
    if(!ZB_GET(c24_fb))return; /* capture enabled inside an existing swap */
    if(!__atomic_exchange_n(&c24_epoch,0,__ATOMIC_ACQ_REL) ||
       !fb || !__atomic_compare_exchange_n(&c24_fb,&fb,0,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))
        c24_stop();
}
static unsigned c24_word(const uint8_t *p){
    unsigned v;memcpy(&v,p,4);return v;
}
static void c24_note(unsigned k,const uint8_t *sd,unsigned n,const uint32_t *d,unsigned epoch){
    if(!epoch || epoch!=ZB_GET(c24_epoch) || ZB_GET(c24_disabled) || !c23_window())return;
    struct c24_row *r=&c24_recent[c24_pos++&1];
    r->epoch=0;
    if((k!=1 && k!=2) || !sd || !d || !n || n>CA23_WIDTH)return;
    ZB_ADD(c24_samples);
    const uint8_t *info;
    memcpy(&info,sd,8);
    if(!info || c24_word(sd+56)!=65536)return;
    unsigned x=c24_word(sd+52),y=c24_word(sd+60),w=c24_word(info+24),h=c24_word(info+28);
    if((x&65535)!=32768 || (y&65535)!=32768 || !w || w>CA23_WIDTH ||
       h<2 || h>CA23_HEIGHT || w*h<512 || (x>>16)+n>w || (y>>16)>=h ||
       c24_word(info+32)!=(w<<16)-1 || c24_word(info+36)!=(h<<16)-1)return;
    uint64_t stride;
    memcpy(&stride,info+16,8);memcpy(&r->src,info,8);
    if(!r->src || stride<4*w || stride>65536 || (stride&3))return;
    r->stride=(unsigned)stride;r->dst=(uintptr_t)d;r->x=x>>16;r->y=y>>16;
    r->w=w;r->h=h;r->n=n;r->depth=1;
    memcpy(r->data,d,4*n);r->epoch=epoch;ZB_ADD(c24_exact);
}
static int c24_hit(struct c24_row *f,struct c24_row *b,uint32_t *dst,unsigned group,unsigned epoch){
    struct c24_plane *q=&c24_cache[f->depth+b->depth-2];
    unsigned n=f->n;
    if(q->w!=f->w || q->h!=f->h || q->depth!=f->depth+b->depth)return 0;
    unsigned off=f->y*q->pitch+f->x;
    if(memcmp(q->f+off,f->data,4*n) || memcmp(q->b+off,b->data,4*n))return 0;
    unsigned fresh=c24_mark(q,f->y*q->w+f->x,n);
    struct c23_group *g=c23_groups+group-1;
    __atomic_fetch_add(&g->first,fresh,__ATOMIC_RELAXED);
    __atomic_fetch_add(&g->reuse,n-fresh,__ATOMIC_RELAXED);
    __atomic_fetch_add(&c24_first,fresh,__ATOMIC_RELAXED);
    __atomic_fetch_add(&c24_reuse,n-fresh,__ATOMIC_RELAXED);
    if(q->depth==3){
        __atomic_fetch_add(&c24_chain_first,fresh,__ATOMIC_RELAXED);
        __atomic_fetch_add(&c24_chain_reuse,n-fresh,__ATOMIC_RELAXED);
    }
    memcpy(dst,q->o+off,4*n);
    /* Carry only a byte-checked intermediate to the next source-over.
     * It must be consumed at identical coordinates on this thread. */
    if(q->depth<3){
        struct c24_row *r=&c24_recent[c24_pos++&1];
        r->x=f->x;r->y=f->y;r->n=n;r->w=q->w;r->h=q->h;
        r->src=(uintptr_t)q->o;r->dst=(uintptr_t)dst;r->stride=q->pitch*4;
        r->depth=q->depth;memcpy(r->data,dst,4*n);r->epoch=epoch;
    }
    return 1;
}
static void c24_capture(const struct c24_row *f,const struct c24_row *b,unsigned g,unsigned epoch){
    struct c24_plane *q=&c24_work;
    unsigned w=f->w,h=f->h,n=f->n,depth=f->depth+b->depth;
    if(c24.epoch!=epoch){
        c24.epoch=epoch;c24.group=g;c24.front=f->src;c24.back=b->src;
        c24.fs=f->stride;c24.bs=b->stride;c24.n=c24.blocked=c24.overlap=0;
        q->w=w;q->h=h;q->pitch=(w+15)&~15u;q->depth=depth;
        memset(q->marks,0,((w*h+63)/64)*8);
    }
    if(c24.blocked || c24.group!=g || q->w!=w || q->h!=h || q->depth!=depth ||
       c24.front!=f->src || c24.back!=b->src || c24.fs!=f->stride || c24.bs!=b->stride)return;
    unsigned off=f->y*q->pitch+f->x,added=c24_mark(q,f->y*w+f->x,n);
    if(added!=n){
        if(added || memcmp(q->f+off,f->data,4*n) || memcmp(q->b+off,b->data,4*n)){
            c24.blocked=1;ZB_ADD(c24_conflict);
        }
        return;
    }
    memcpy(q->f+off,f->data,4*n);memcpy(q->b+off,b->data,4*n);
    if(f->x+n==w && q->pitch>w){
        memset(q->f+off+n,0,4*(q->pitch-w));memset(q->b+off+n,0,4*(q->pitch-w));
    }
    if(!c24.overlap)c24.overlap=c23_overlap(f->data,b->data,n);
    c24.n+=added;
    if(c24.n!=w*h)return;
    c24.blocked=1;ZB_ADD(c24_complete);
    uint64_t now=c23_time();
    if(!c24.overlap || now<c24_next || now<ZB_GET(c24_touch_until) || ZB_GET(c24_sent)>=24 ||
       epoch!=ZB_GET(c24_epoch) || ZB_GET(c24_disabled) || c23_pending){
        ZB_ADD(c24_skipped);return;
    }
    c24_exchange(q);
    if(!c23_begin(g-1,w,h)){
        c24_exchange(q);ZB_ADD(c24_skipped);return;
    }
    c23_groups[g-1].sources+=2;c23_groups[g-1].pairs++;
    c24_depth=depth;c23_count=0;c23_pending=2;ZB_SET(c23_ready,0);
    c24_next=now+16667;c23_next=c23_next>c24_next?c23_next:c24_next;
    ZB_ADD(c24_sent);
    if(depth==3)ZB_ADD(c24_chains);
    dispatch_async_f(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0),NULL,c23_issue);
}
static int c24_pair(const uint32_t *fg,const uint32_t *bg,uint32_t *dst,unsigned n){
    unsigned epoch=ZB_GET(c24_epoch);
    if(!epoch || !fg || !bg || !dst || fg==bg || ZB_GET(c24_disabled) || !c23_window())return 0;
    struct c24_row *f=c24_recent,*b=f+1;
    if(f->dst!=(uintptr_t)fg){f=c24_recent+1;b=c24_recent;}
    if(f->epoch!=epoch || b->epoch!=epoch || f->dst!=(uintptr_t)fg || b->dst!=(uintptr_t)bg)return 0;
    f->epoch=b->epoch=0;
    unsigned g=ZB_GET(zc_group);
    if(!g || g>2 || f->n!=n || b->n!=n || f->w!=b->w || f->h!=b->h ||
       f->x!=b->x || f->y!=b->y || f->src==b->src || f->depth+b->depth>3 ||
       zb_partial(fg,bg,4*n) || zb_partial(fg,dst,4*n) || zb_partial(bg,dst,4*n) ||
       memcmp(fg,f->data,4*n) || memcmp(bg,b->data,4*n) || !zb_lock(&c23_gate))return 0;
    int hit=0;
    if(c23_pending)c23_collect();
    if(epoch==ZB_GET(c24_epoch) && c23_window() && !ZB_GET(c24_disabled)){
        ZB_ADD(c24_pairs);
        if(f->depth+b->depth==3)ZB_ADD(c24_linked);
        hit=c24_hit(f,b,dst,g,epoch);
        if(!hit)c24_capture(f,b,g,epoch);
    }
    ZB_SET(c23_gate,0);
    return hit;
}
static void c24_dump(void){
    say("manet-ca24: begins=%u invalid=%u samples=%u exact=%u pairs=%u conflicts=%u complete=%u sent=%u audited=%u rows=%u first=%u reuse=%u pixels=%u chains=%u chain_ok=%u skipped=%u nomem=%u linked=%u chain_first=%u chain_reuse=%u\n",
        ZB_GET(c24_begins),ZB_GET(c24_invalid),ZB_GET(c24_samples),ZB_GET(c24_exact),ZB_GET(c24_pairs),
        ZB_GET(c24_conflict),ZB_GET(c24_complete),ZB_GET(c24_sent),ZB_GET(c24_audited),ZB_GET(c24_rows),
        ZB_GET(c24_first),ZB_GET(c24_reuse),ZB_GET(c24_pixels),ZB_GET(c24_chains),ZB_GET(c24_chain_ok),
        ZB_GET(c24_skipped),ZB_GET(c24_nomem),ZB_GET(c24_linked),ZB_GET(c24_chain_first),ZB_GET(c24_chain_reuse));
}
