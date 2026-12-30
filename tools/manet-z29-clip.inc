/* c23_gate serializes collection, staging and replay. Only two adjacent,
 * equally clipped rows from the same source qualify. Never count as a layer. */
struct c29_record {
    uintptr_t src;
    unsigned x,y,n,w,h,stride,epoch,group;
    uint32_t f[CA23_WIDTH],b[CA23_WIDTH],o[CA23_WIDTH];
};
static struct c29_record c29_last[16],c29_cache[32],c29_job;
static unsigned c29_adj,c29_sent,c29_good,c29_used,c29_px,c29_bad,c29_seen;
static unsigned c29_key(uintptr_t src,unsigned x,unsigned n){
    return (unsigned)((src>>6)^(x*13u)^(n*31u));
}
static void c29_publish(void){
    unsigned n=c29_job.n,p=c23_request.pitch;
    for(unsigned j=0;j<2;j++){
        unsigned y=c29_job.y+j;
        struct c29_record *r=c29_cache+((c29_key(c29_job.src,c29_job.x,n)^y)&31);
        memcpy(r,&c29_job,__builtin_offsetof(struct c29_record,f));
        r->y=y;
        memcpy(r->f,c23_src+p*j,4*n);memcpy(r->b,c23_base+p*j,4*n);
        memcpy(r->o,c23_dst+p*j,4*n);
    }
    ZB_ADD(c29_good);
}
static int c29_clip(const struct c24_row *f,const struct c24_row *b,uint32_t *dst,unsigned g,unsigned epoch){
    unsigned n=f->n;
    if(n<16 || n>CA23_WIDTH || f->depth!=1 || b->depth!=1 || !f->stride || b->stride ||
       !(epoch&C26_BUCKET) || (n==f->w && f->h==2))return 0;
    ZB_ADD(c29_seen);
    unsigned key=c29_key(f->src,f->x,n);
    struct c29_record *r=c29_cache+((key^f->y)&31);
    if(r->src==f->src && r->n==n && r->x==f->x && r->y==f->y && r->w==f->w && r->h==f->h &&
       r->stride==f->stride && !memcmp(r->f,f->data,4*n) && !memcmp(r->b,b->data,4*n)){
        memcpy(dst,r->o,4*n);ZB_ADD(c29_used);
        __atomic_fetch_add(&c29_px,n,__ATOMIC_RELAXED);return 1;
    }
    r=c29_last+(key&15);
    if(r->epoch==epoch && r->group==g && r->src==f->src && r->n==n && r->x==f->x &&
       r->w==f->w && r->h==f->h && r->stride==f->stride && (f->y+1==r->y || r->y+1==f->y)){
        ZB_ADD(c29_adj);
        uint64_t now=c23_time();
        if(!c23_pending && now>=c24_next && now>=ZB_GET(c24_touch_until) && ZB_GET(c29_sent)<12 &&
           (c23_overlap(f->data,b->data,n) || c23_overlap(r->f,r->b,n)) &&
           epoch==c26_scope() && c23_begin(g-1,n,2)){
            unsigned p=c23_request.pitch,j=(f->y>r->y);
            memcpy(&c29_job,r,__builtin_offsetof(struct c29_record,f));
            if(!j)c29_job.y=f->y;
            memset(c23_src,0,8*p);memset(c23_base,0,8*p);
            memcpy(c23_src+p*j,f->data,4*n);memcpy(c23_base+p*j,b->data,4*n);
            memcpy(c23_src+p*(1-j),r->f,4*n);memcpy(c23_base+p*(1-j),r->b,4*n);
            c23_count=0;c23_pending=3;ZB_SET(c23_ready,0);
            c24_next=now+16667;r->epoch=0;ZB_ADD(c29_sent);
            dispatch_async_f(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0),NULL,c23_issue);
            return 0;
        }
    }
    r->src=f->src;r->epoch=epoch;r->x=f->x;r->y=f->y;r->n=n;
    r->w=f->w;r->h=f->h;r->stride=f->stride;r->group=g;
    memcpy(r->f,f->data,4*n);memcpy(r->b,b->data,4*n);
    return 0;
}
static void c29_log(void){
    say("manet-z29clip: seen=%u adjacent=%u sent=%u audited=%u hits=%u pixels=%u\n",
        ZB_GET(c29_seen),ZB_GET(c29_adj),ZB_GET(c29_sent),ZB_GET(c29_good),ZB_GET(c29_used),ZB_GET(c29_px));
}
