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
static int c100_open(struct c50_tag *t,const struct c40_vertex *v,unsigned n){
    if(ZB_GET(c76_held)!=4 || !c90_target(t) || t->height!=CA23_HEIGHT ||
       !c87_bounds(v,n) || !c23_window() || ZB_GET(c41_on))return 0;
    ZB_ADD(c100.candidates);
    if(!zb_lock(&c23_gate))return 0;
    if(c100.armed>=6 || c100.submitted>=2 || c23_time()<ZB_GET(c24_touch_until) ||
       !c23_collect() || !c72_allowed(1) || ZB_GET(c76_held)!=4){
        ZB_SET(c23_gate,0);return 0;
    }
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
        unsigned pos=y*CA23_PITCH+r.x;
        if(memcmp(d+r.x,c23_base+pos,r.n*4)){ZB_ADD(c100.stale);continue;}
        zf_over((const void *)(c23_src+pos),(const void *)(c23_base+pos),(void *)(d+r.x),r.n);
        C76_ADD(c100.replay,r.n);
    }
    row->count=0;
}
/* Only defer non-aliased in-place Sover. Consume worker scratch now. */
static int c100_span(struct c50_tag t,uint32_t *d,const uint32_t *bg,const uint32_t *fg,unsigned long n){
    uintptr_t off=(uintptr_t)d-t.image,end=t.image+3312u*CA23_HEIGHT,f=(uintptr_t)fg;
    if(!n || n>828 || !d || (off&3) || off>=3312u*CA23_HEIGHT || off%3312+4*n>3312){
        ZB_SET(c100_abort,1);return 0;
    }
    unsigned y=off/3312,x=off%3312/4;
    struct c75_row *row=c100_rows+y;
    if(!zb_lock(&row->lock)){ZB_SET(c100_abort,1);return 0;}
    int ok=0;
    if(ZB_GET(c100_abort) || !fg || d!=bg || (f&3) || f+4*n<f ||
       (f<end && f+4*n>t.image) || row->count>=8)goto fail;
    for(unsigned j=0;j<row->count;j++){
        struct c75_run r=row->run[j];
        if(x<r.x+r.n && x+n>r.x)goto fail;
    }
    unsigned pos=y*CA23_PITCH+x;
    memcpy(c23_src+pos,fg,n*4);memcpy(c23_base+pos,bg,n*4);
    row->run[row->count++]=(struct c75_run){x,n,c23_overlap(fg,bg,n)};
    ok=1;goto done;
fail:
    ZB_SET(c100_abort,1);c100_replay(row,d-x,y);
done:
    ZB_SET(row->lock,0);return ok;
}
static int c100_same(const uint32_t *base){
    for(unsigned y=0;y<1792;y++)
        if(memcmp(base+828*y,c23_base+832*y,3312))return 0;
    return 1;
}
static int c100_finish(struct c50_tag t){
    ZB_SET(c100_owner,0);
    uint32_t *base=(uint32_t *)t.image;
    unsigned covered=0,mixed=0,ok=0;
    for(unsigned y=0;y<1792;y++){
        struct c75_row *row=c100_rows+y;
        for(unsigned j=0;j<row->count;j++){
            covered+=row->run[j].n;mixed+=row->run[j].mixed;
        }
    }
    if(covered>c100.peak)c100.peak=covered;
    if(!covered){c100.empty++;goto done;}
    if(ZB_GET(c100_abort) || !mixed || covered!=828u*1792 || ZB_GET(c76_held)!=4 ||
       !c100_same(base))goto replay;
    for(unsigned y=0;y<1792;y++){
        memset(c23_src+832*y+828,0,16);memset(c23_base+832*y+828,0,16);
    }
    if(!c72_begin(1,828,1792,1))goto replay;
    c100.submitted++;c23_groups[1].sources+=2;c23_groups[1].pairs++;
    c23_issue(NULL);
    if(!c23_accept() || ZB_GET(c76_held)!=4 || !c100_same(base))goto replay;
    for(unsigned y=0;y<1792;y++)memcpy(base+828*y,c23_dst+832*y,3312);
    c100.applied++;c100.mixed+=mixed;ok=1;goto done;
replay:
    c100.invalid++;
    for(unsigned y=0;y<1792;y++)c100_replay(c100_rows+y,base+828*y,y);
done:
    ZB_SET(c23_gate,0);return ok;
}
