/* Trace two audited blends only when the previous output is the exact
 * background in the same worker-local draw. Never dereference saved pointers. */
static _Thread_local unsigned c40_task,c40_token;
static _Thread_local struct c49_prev {
    uintptr_t dst;
    unsigned task,token,n;
    uint32_t out[256],fg[256];
} c49_prev;
static unsigned c49_links,c49_area,c49_task_hits,c49_first,c49_reuse,c49_pad;
static void c49_note(const struct c23_cached *s,const uint32_t *b,uint32_t *d){
    struct c49_prev *p=&c49_prev;
    unsigned n=s->width;
    if(!c40_task || !c40_token){p->n=0;return;}
    ZB_ADD(c49_task_hits);
    if(p->task==c40_task && p->token==c40_token && p->n==n && p->dst==(uintptr_t)b &&
       !memcmp(p->out,b,4*n) && memcmp(p->fg,s->fg,4*n)){
        ZB_ADD(c49_links);
        __atomic_fetch_add(&c49_area,n,__ATOMIC_RELAXED);
    }
    p->task=c40_task;p->token=c40_token;p->n=n;p->dst=(uintptr_t)d;
    memcpy(p->out,s->out,4*n);memcpy(p->fg,s->fg,4*n);
}
/* The last gesture normally lasts ~750 ms. Keep the tail for retirement.
 * Existing completed rows remain usable up to the end of the window. */
static int c49_drain(unsigned g,uint64_t now){
    uint64_t lead=ZB_GET(c24_touch_until);
    return g==2 && lead && now>=lead+580000;
}
