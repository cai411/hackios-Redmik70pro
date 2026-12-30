/* Target-space capture. Only the caller's live spans are copied. Never
 * dereference a recorded address. Each driver write serial has its own map. */
static struct c24_plane c32_work,c32_cache;
static unsigned c32_sid,c32_serial,c32_n,c32_group,c32_conflict,c32_peak,c32_bound;
static unsigned c32_jobs,c32_ready,c32_hits,c32_pixels,c32_whole,c32_direct,c32_multi;
static unsigned c32_src,c32_x,c32_y,c32_cx,c32_cy,c32_block,c32_queries,c32_diff,c32_opaque;
static unsigned c32_l,c32_t,c32_r,c32_b,c32_width,c32_height,c32_sidlast;
static _Thread_local unsigned c32_tick;
static _Thread_local uintptr_t c32_hint;
static void c32_init(void){
    uint32_t *p=calloc(5*C23_CAP,sizeof(*p));
    if(!p)return;
    c32_work.f=p;c32_work.b=p+C23_CAP;
    c32_cache.f=p+2*C23_CAP;c32_cache.b=p+3*C23_CAP;c32_cache.o=p+4*C23_CAP;
}
static void c32_publish(void){
    c24_exchange(&c32_cache);
    c32_cache.w=c23_request.width;c32_cache.h=c23_request.height;
    c32_cache.pitch=c23_request.pitch;c32_cx=c32_x;c32_cy=c32_y;
    ZB_ADD(c32_ready);
}
static void c32_finish(void){
    if(!c32_n || c32_block || c23_pending || c32_jobs>=8 || c32_opaque)return;
    unsigned w=c32_r-c32_l,h=c32_b-c32_t;
    if(h<2 || w*h!=c32_n || c32_n<1024 || c23_time()<ZB_GET(c24_touch_until))return;
    unsigned pitch=(w+15)&~15u;
    for(unsigned i=0;i<h;i++){
        unsigned off=(c32_t+i)*CA23_PITCH+c32_l;
        memcpy(c23_src+i*pitch,c32_work.f+off,4*w);
        memcpy(c23_base+i*pitch,c32_work.b+off,4*w);
        memset(c23_src+i*pitch+w,0,4*(pitch-w));
        memset(c23_base+i*pitch+w,0,4*(pitch-w));
    }
    if(!c23_begin(c32_group-1,w,h))return;
    c32_block=1;c32_x=c32_l;c32_y=c32_t;c23_count=0;c23_pending=4;
    c23_groups[c32_group-1].sources+=2;c23_groups[c32_group-1].pairs++;
    ZB_SET(c23_ready,0);ZB_ADD(c32_jobs);
    if(w==828 && h==1792)ZB_ADD(c32_whole);
    ZB_SET(c32_width,w);ZB_SET(c32_height,h);
    dispatch_async_f(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0),NULL,c23_issue);
}
static int c32_row(const struct ca31_req *r,const uint32_t *fg,const uint32_t *bg,uint32_t *dst,unsigned g){
    const struct ca31_view *s=r->view,*b=s+1,*d=b+1;
    unsigned n=r->n,x=d->x,y=d->y;
    if(!c31_valid(d) || !d->serial || d->writers!=1 || d->w!=828 || d->h!=1792 ||
       d->pitch!=3328 || !n || n>828 || x>828-n || y>=1792 || b->sid!=d->sid ||
       b->serial!=d->serial || b->x!=x || b->y!=y || b->writers!=1 || !g || g>2)return 0;
    ZB_ADD(c32_bound);
    if(c23_pending)c23_collect();
    if(c32_sid!=d->sid || c32_serial!=d->serial || g!=c32_group){
        c32_finish();
        c32_sid=d->sid;c32_serial=d->serial;c32_group=g;c32_src=0;
        ZB_SET(c32_sidlast,d->sid);
        c32_l=828;c32_t=1792;c32_r=c32_b=c32_n=c32_block=0;c32_opaque=1;
        memset(c32_work.marks,0,sizeof(c32_work.marks));
    }
    if(c31_valid(s) && s->sid!=d->sid && !s->writers && s->w>=n && s->x<=s->w-n){
        ZB_ADD(c32_direct);
        if(c32_src && c32_src!=s->sid)ZB_ADD(c32_multi);
        if(!c32_src)c32_src=s->sid;
    }
    if(!c32_block){
        unsigned added=c24_mark(&c32_work,y*828+x,n),off=y*CA23_PITCH+x;
        if(added!=n){
            if(added || memcmp(fg,c32_work.f+off,4*n) || memcmp(bg,c32_work.b+off,4*n)){
                c32_block=1;ZB_ADD(c32_conflict);
            }
        }else{
            memcpy(c32_work.f+off,fg,4*n);memcpy(c32_work.b+off,bg,4*n);
            if(c32_opaque && c23_overlap(fg,bg,n))c32_opaque=0;
            if(x<c32_l)c32_l=x;
            if(y<c32_t)c32_t=y;
            if(x+n>c32_r)c32_r=x+n;
            if(y+1>c32_b)c32_b=y+1;
            c32_n+=n;
            if(c32_n>ZB_GET(c32_peak))ZB_SET(c32_peak,c32_n);
            if(c32_n==828*1792)c32_finish();
        }
    }
    if(x<c32_cx || y<c32_cy || x+n>c32_cx+c32_cache.w || y>=c32_cy+c32_cache.h)return 0;
    unsigned off=(y-c32_cy)*c32_cache.pitch+x-c32_cx;
    if(memcmp(fg,c32_cache.f+off,4*n) || memcmp(bg,c32_cache.b+off,4*n)){ZB_ADD(c32_diff);return 0;}
    memcpy(dst,c32_cache.o+off,4*n);ZB_ADD(c32_hits);
    __atomic_fetch_add(&c32_pixels,n,__ATOMIC_RELAXED);return 1;
}
static int c32_probe(const uint32_t *fg,const uint32_t *bg,uint32_t *dst,unsigned n,unsigned g){
    if(!c32_work.f || bg!=dst || ZB_GET(c32_queries)>=32768)return 0;
    uintptr_t addr=(uintptr_t)dst;
    if((!c32_hint || addr-c32_hint>=3328u*1792) && (c32_tick++&511))return 0;
    if(c23_time()<ZB_GET(c24_touch_until) || ZB_ADD(c32_queries)>32768)return 0;
    struct ca31_req r={.ptr={(uintptr_t)fg,(uintptr_t)bg,addr},.n=n};
    if(ioctl(zd_fd,_IOWR('H',52,struct ca31_req),&r))return 0;
    struct ca31_view *d=r.view+2;
    if(!c31_valid(d) || d->writers!=1 || d->w!=828 || d->h!=1792 || d->pitch!=3328){
        c32_hint=0;return 0;
    }
    /* Only a sampling hint. Every accepted span still needs a live lookup. */
    c32_hint=addr-d->y*3328u-d->x*4u;
    if(!zb_lock(&c23_gate))return 0;
    int hit=c32_row(&r,fg,bg,dst,g);
    ZB_SET(c23_gate,0);return hit;
}
static void c32_dump(void){
    say("manet-z32: lookups=%u bound=%u sid=%u direct=%u multi=%u conflict=%u peak=%u jobs=%u whole=%u ready=%u hits=%u pixels=%u diff=%u width=%u height=%u\n",
        ZB_GET(c32_queries),ZB_GET(c32_bound),ZB_GET(c32_sidlast),ZB_GET(c32_direct),ZB_GET(c32_multi),
        ZB_GET(c32_conflict),ZB_GET(c32_peak),ZB_GET(c32_jobs),ZB_GET(c32_whole),ZB_GET(c32_ready),
        ZB_GET(c32_hits),ZB_GET(c32_pixels),ZB_GET(c32_diff),ZB_GET(c32_width),ZB_GET(c32_height));
}
