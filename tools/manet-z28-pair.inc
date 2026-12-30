/* One exact texture may be blended directly into the current accumulator.
 * Only take the live span, never infer a contiguous image from its pointer.
 * Both inputs must still match every byte before a cached result is used. */
static int c24_pair(const uint32_t *fg,const uint32_t *bg,uint32_t *dst,unsigned n){
    if(!fg || !bg || !dst || fg==bg || !n || n>CA23_WIDTH || !c28_pos ||
       ZB_GET(c24_disabled) || !c23_window())return 0;
    unsigned g=ZB_GET(zc_group);
    if(!g || g>2 || zb_partial(fg,bg,4*n) || zb_partial(fg,dst,4*n) || zb_partial(bg,dst,4*n))return 0;
    if(c28_last.dst==(uintptr_t)bg && c28_last.n==n)ZB_ADD(c28_acc);
    if(dst==bg)ZB_ADD(c28_same);
    c28_last.dst=(uintptr_t)dst;c28_last.n=n;
    struct c24_row *f=c28_find(fg,n),*b=c28_find(bg,n);
    if(!f && !b)return 0;
    unsigned epoch=c26_scope();
    if(!epoch || (f && f->epoch!=epoch) || (b && b->epoch!=epoch)){
        ZB_ADD(c26_invalid);return 0;
    }
    if(f)ZB_ADD(c28_front);
    if(b)ZB_ADD(c28_back);
    unsigned single=!f || !b;
    if(single){
        if(!(epoch&C26_BUCKET))return 0;
        struct c24_row *anchor=f?f:b,*r=c28_temp;
        if(anchor->depth!=1)return 0;
        memcpy(r,anchor,__builtin_offsetof(struct c24_row,data));
        r->src=f?1:2;r->stride=0;r->dst=(uintptr_t)(f?bg:fg);
        memcpy(r->data,f?bg:fg,4*n);
        if(f)b=r;else f=r;
        ZB_ADD(c28_selected);
    }else ZB_ADD(c28_both);
    ZB_ADD(c26_matched);
    if(f->w!=b->w || f->h!=b->h || f->x!=b->x || f->y!=b->y ||
       f->src==b->src || f->depth+b->depth>3){
        ZB_ADD(c26_geometry);return 0;
    }
    if(!zb_lock(&c23_gate))return 0;
    int hit=0;
    if(c23_pending)c23_collect();
    if(epoch==c26_scope() && c23_window() && !ZB_GET(c24_disabled)){
        ZB_ADD(c24_pairs);
        if(epoch&C26_BUCKET)ZB_ADD(c26_scope_pairs);
        if(f->depth+b->depth==3)ZB_ADD(c24_linked);
        hit=c24_hit(f,b,dst,g,epoch);
        if(hit && (epoch&C26_BUCKET))ZB_ADD(c26_hits);
        if(hit && single){
            ZB_ADD(c28_single_hits);
            __atomic_fetch_add(&c28_single_pixels,n,__ATOMIC_RELAXED);
        }
        if(!hit){
            unsigned before=ZB_GET(c24_sent);
            c24_capture(f,b,g,epoch);
            if(single && ZB_GET(c24_sent)!=before)ZB_ADD(c28_single_jobs);
        }
    }
    ZB_SET(c23_gate,0);
    return hit;
}
