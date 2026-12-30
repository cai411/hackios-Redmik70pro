/* A bounded evidence cache, never an input to rendering. Match the current
 * caller's bytes against owned copies, including after a worker changes.
 * Addresses are tokens only. Keep one recent span per hashed row. */
struct c51_record {
    unsigned lock,task,polygon,serial,sid,n,x,time,depth;
    uintptr_t row;
    uint32_t out[256],fg[256];
};
static struct c51_record c51_history[2048];
static unsigned c51_rows,c51_chain,c51_area,c51_transparent,c51_forward,c51_final,c51_stack,c51_fixed,c51_busy;
static struct c51_record *c51_get(uintptr_t row){
    struct c51_record *p=c51_history+(((row>>4)^(row>>15))&2047);
    if(zb_lock(&p->lock))return p;
    ZB_ADD(c51_busy);return NULL;
}
static void c51_write(const struct c23_cached *s,const uint32_t *b,uint32_t *d,unsigned n){
    struct c50_tag t=c50_current;
    uintptr_t off=(uintptr_t)d-t.image;
    if(!t.task || !t.image || !t.pitch || (off&3) || off>=t.height*t.pitch ||
       off%t.pitch+4*n>4*t.width || n>256)return;
    uintptr_t row=(uintptr_t)d-off%t.pitch;
    unsigned x=off%t.pitch/4;
    struct c51_record *p=c51_get(row);
    if(!p)return;
    unsigned now=(unsigned)c23_time(),depth=1;
    if(n==256)ZB_ADD(c51_fixed);
    if(b==d && p->row==row && p->x==x && p->n==n && t.task!=p->task &&
       t.polygon>p->polygon && now-p->time<50000 &&
       p->serial==t.serial && p->sid==t.sid && !memcmp(p->out,b,n*4) &&
       memcmp(p->fg,s->fg,n*4)){
        unsigned both=0;
        for(unsigned i=0;i<n;i++){
            unsigned a=p->fg[i]>>24,f=s->fg[i]>>24;
            both+=a && a!=255 && f && f!=255;
        }
        if(both){
            depth=p->depth+1;
            ZB_ADD(c51_chain);
            __atomic_fetch_add(&c51_area,n,__ATOMIC_RELAXED);
            __atomic_fetch_add(&c51_transparent,both,__ATOMIC_RELAXED);
        }
    }
    p->row=row;p->x=x;p->n=n;p->time=now;p->task=t.task;p->polygon=t.polygon;
    p->serial=t.serial;p->sid=t.sid;p->depth=depth;
    memcpy(p->out,s->out,4*n);memcpy(p->fg,s->fg,4*n);
    ZB_SET(p->lock,0);ZB_ADD(c51_rows);
}
static void c51_forwarded(uintptr_t row,unsigned x,const uint32_t *src,uint32_t *dst,unsigned n){
    struct c50_tag t=c50_current;
    uintptr_t delta=(uintptr_t)dst-t.base;
    if(!t.desktop || !t.serial || !t.sid || !t.base || delta>=3328*1792 ||
       (delta&3) || delta%3328+n*4>3312)return;
    struct c51_record *p=c51_get(row);
    if(!p)return;
    if(p->row==row && !p->serial && t.task!=p->task && t.polygon>p->polygon &&
       p->x>=x && p->x+p->n<=x+n && (unsigned)c23_time()-p->time<50000 &&
       !memcmp(p->out,src+(p->x-x),4*p->n)){
        ZB_ADD(c51_forward);
        __atomic_fetch_add(&c51_final,p->n,__ATOMIC_RELAXED);
        if(p->depth>1)ZB_ADD(c51_stack);
        p->row=0;
    }
    ZB_SET(p->lock,0);
}
