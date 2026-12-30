/* Track bounded, owned copies only. A match identifies an observed producer,
 * not a CALayer. No pixel reads through retained addresses. */
static unsigned c24_word(const uint8_t *);
struct c36_record {
    uintptr_t dst,base;
    unsigned n,kind,w,h,matrix;
    uint64_t time;
    uint32_t pixels[828];
};
static _Thread_local struct c36_record c36_ring[6];
static _Thread_local unsigned c36_head;
static unsigned c36_found,c36_half,c36_mask,c36_color,c36_matrix,c36_changed,c36_surface;
static unsigned c36_w,c36_h,c36_mixed,c36_screen,c36_attempt,c36_ok,c36_applied,c36_reject;
static unsigned c36_area,c36_used,c36_delay,c36_limit,c36_last,c36_sid;
static uint64_t c36_next;
static struct c36_record *c36_find(const uint32_t *p,unsigned n){
    if(!p || !n || n>828 || !c36_head)return NULL;
    for(unsigned j=0;j<6;j++){
        struct c36_record *r=&c36_ring[(c36_head+5-j)%6];
        uintptr_t off=(uintptr_t)p-r->dst;
        if(!r->n || off>=4*r->n || (off&3))continue;
        if(n>r->n-off/4 || c23_time()-r->time>4000)return NULL;
        if(memcmp(r->pixels+off/4,p,4*n)){r->n=0;ZB_ADD(c36_changed);return NULL;}
        return r;
    }
    return NULL;
}
static void c36_note(unsigned k,const uint8_t *sd,const uint32_t *d,unsigned n,struct c36_record *prior){
    if(!c32_hint || !d || !n || n>828 || !c23_window() || ZB_GET(c32_queries)>=32768)return;
    uintptr_t base=0;
    unsigned w=0,h=0;
    if(prior){base=prior->base;w=prior->w;h=prior->h;k=prior->kind;}
    else if(sd && (k<=2 || k==7)){
        const uint8_t *info;
        memcpy(&info,sd,8);
        if(info){
            memcpy(&base,info,8);
            w=(c24_word(info+32)>>16)+1;h=(c24_word(info+36)>>16)+1;
        }
    }
    struct c36_record *r=&c36_ring[c36_head++%6];
    r->base=base;r->kind=k;r->n=n;r->dst=(uintptr_t)d;r->w=w;r->h=h;
    r->matrix=prior!=NULL || k==5;r->time=c23_time();
    memcpy(r->pixels,d,4*n);
}
static void c36_trace(const uint32_t *fg,unsigned n){
    struct c36_record *p=c36_find(fg,n);
    if(!p)return;
    ZB_ADD(c36_found);
    if(p->matrix)ZB_ADD(c36_matrix);
    if(p->kind==7)ZB_ADD(c36_half);
    else if(p->kind<=2)ZB_ADD(c36_color);
    else if(p->kind!=5)ZB_ADD(c36_mask);
    if(p->w==828 && p->h==1792)ZB_ADD(c36_screen);
    if(p->base){
        ZB_SET(c36_w,p->w);ZB_SET(c36_h,p->h);
        struct ca31_req q={.ptr={p->base,0,0},.n=1};
        if(!ioctl(zd_fd,_IOWR('H',52,struct ca31_req),&q) && c31_valid(q.view) &&
           !q.view[0].x && !q.view[0].y && q.view[0].w==p->w && q.view[0].h==p->h)
            ZB_ADD(c36_surface);
    }
}
/* Under c23_gate. One bounded trial per write interval. No delayed writes
 * to the live output. Only adopt an audited response during this callback. */
static int c36_live(const struct ca31_req *r,const uint32_t *fg,const uint32_t *bg,uint32_t *dst,unsigned g){
    const struct ca31_view *d=r->view+2;
    unsigned n=r->n;
    if(!n || n>828 || !g || g>2 || !c23_window() || !c31_valid(d) || d->writers!=1 ||
       d->w!=828 || d->h!=1792 || d->pitch!=3328 || !d->serial || d->x>828-n || d->y>=1792 ||
       bg!=dst || memcmp(d,r->view+1,sizeof(*d)))return 0;
    c36_trace(fg,n);
    if(!c23_overlap(fg,bg,n))return 0;
    ZB_ADD(c36_mixed);
    if(n<32 || ZB_GET(c36_limit) || ZB_GET(c36_attempt)>=6 ||
       (d->serial==c36_last && d->sid==c36_sid) || c23_time()<c36_next ||
       !c23_collect() || !c23_begin(g-1,n,1))return 0;
    c36_last=d->serial;c36_sid=d->sid;
    unsigned pitch=c23_request.pitch;
    c23_count=0;
    c23_groups[g-1].pairs++;c23_groups[g-1].sources+=2;
    memcpy(c23_src,fg,4*n);memcpy(c23_base,bg,4*n);
    memset(c23_src+n,0,4*(pitch-n));memset(c23_base+n,0,4*(pitch-n));
    ZB_ADD(c36_attempt);
    c23_issue(NULL);
    int valid=c23_accept();
    if(c23_elapsed>ZB_GET(c36_delay))ZB_SET(c36_delay,c23_elapsed);
    if(!valid || c23_elapsed>2000)ZB_SET(c36_limit,1);
    c36_next=c23_time()+50000;
    if(!valid)return 0;
    ZB_ADD(c36_ok);__atomic_fetch_add(&c36_area,n,__ATOMIC_RELAXED);
    struct ca31_req after={.ptr={(uintptr_t)fg,(uintptr_t)bg,(uintptr_t)dst},.n=n};
    if(ioctl(zd_fd,_IOWR('H',52,struct ca31_req),&after) || !c23_window() ||
       memcmp(after.view+1,r->view+1,2*sizeof(*d)) ||
       memcmp(c23_src,fg,4*n) || memcmp(c23_base,bg,4*n)){
        ZB_ADD(c36_reject);return 0;
    }
    memcpy(dst,c23_dst,4*n);
    ZB_ADD(c36_applied);__atomic_fetch_add(&c36_used,n,__ATOMIC_RELAXED);
    return 1;
}
static void c36_dump(void){
    say("manet-z36: found=%u color=%u half=%u mask=%u matrix=%u changed=%u surface=%u screen=%u w=%u h=%u\n",
        ZB_GET(c36_found),ZB_GET(c36_color),ZB_GET(c36_half),ZB_GET(c36_mask),ZB_GET(c36_matrix),
        ZB_GET(c36_changed),ZB_GET(c36_surface),ZB_GET(c36_screen),ZB_GET(c36_w),ZB_GET(c36_h));
    say("manet-z36: mixed=%u attempt=%u ok=%u applied=%u reject=%u area=%u used=%u delay=%u limit=%u\n",
        ZB_GET(c36_mixed),ZB_GET(c36_attempt),ZB_GET(c36_ok),ZB_GET(c36_applied),ZB_GET(c36_reject),
        ZB_GET(c36_area),ZB_GET(c36_used),ZB_GET(c36_delay),ZB_GET(c36_limit));
}
