/* The hash selects a candidate only. Entries own the complete row and
 * all 20 matrix coefficients. Contention always falls back without waiting. */
struct c59_entry {unsigned lock,n;float m[20];uint32_t input[256],output[256];};
static struct c59_entry c59_entries[1024];
static unsigned c59_trials,c59_hits,c59_pixels,c59_busy,c59_stop,c59_audits,c59_bad;
typedef void (*c59_fn)(uint32_t *,const uint32_t *,unsigned long,const float *);
static void c59_matrix(uint32_t *d,const uint32_t *s,unsigned long n,const float *m,c59_fn ref){
    if(n<96 || n>256 || !s || !d || !m || ZB_GET(c59_stop) ||
       (d!=s && zb_partial(d,s,n*4)) ||
       ((uintptr_t)m<(uintptr_t)d+n*4 && (uintptr_t)d<(uintptr_t)m+80)){
        ref(d,s,n,m);return;
    }
    unsigned hash=(s[0]*31u+s[n/2])*37u+s[n-1]+n;
    struct c59_entry *e=c59_entries+((hash*2654435761u)>>22);
    if(!zb_lock(&e->lock)){ZB_ADD(c59_busy);ref(d,s,n,m);return;}
    unsigned j=ZB_ADD(c59_trials);
    if(e->n==n && !memcmp(e->m,m,80) && !memcmp(e->input,s,n*4)){
        if(!(j&63) || ZB_GET(c59_audits)<16){
            ref(d,s,n,m);
            if(memcmp(d,e->output,n*4)){ZB_SET(c59_bad,1);ZB_SET(c59_stop,1);}
            ZB_ADD(c59_audits);
        }else{
            memcpy(d,e->output,n*4);ZB_ADD(c59_hits);
            __atomic_fetch_add(&c59_pixels,n,__ATOMIC_RELAXED);
        }
    }else{
        memcpy(e->input,s,n*4);memcpy(e->m,m,80);
        ref(d,s,n,m);memcpy(e->output,d,n*4);e->n=n;
    }
    ZB_SET(e->lock,0);
    if(j==4095 && ZB_GET(c59_hits)<512)ZB_SET(c59_stop,1);
}
static _Thread_local struct {unsigned stage,n,kind,poly;uintptr_t ptr;uint32_t data[828];} c59_chain;
static unsigned c59_sampled,c59_pair,c59_full,c59_linked,c59_argb,c59_mask,c59_half;
static void c59_sample(unsigned k,const uint32_t *d,unsigned n){
    c59_chain.stage=0;
    if(!d || n<96 || n>828 || !c50_current.polygon)return;
    c59_chain.n=n;c59_chain.ptr=(uintptr_t)d;c59_chain.kind=k;c59_chain.poly=c50_current.polygon;
    memcpy(c59_chain.data,d,n*4);c59_chain.stage=1;ZB_ADD(c59_sampled);
}
static int c59_equal(const uint32_t *p,unsigned long n){
    return p && c59_chain.poly==c50_current.polygon && n==c59_chain.n &&
        (uintptr_t)p==c59_chain.ptr && !memcmp(p,c59_chain.data,n*4);
}
static void c59_input(const uint32_t *s,unsigned long n){
    c59_chain.stage=c59_chain.stage==1 && c59_equal(s,n)?2:0;
}
static void c59_output(const uint32_t *d,unsigned long n){
    if(c59_chain.stage!=2 || !d || n!=c59_chain.n){c59_chain.stage=0;return;}
    memcpy(c59_chain.data,d,n*4);c59_chain.ptr=(uintptr_t)d;c59_chain.stage=3;ZB_ADD(c59_pair);
}
static void c59_mix(const uint32_t *f,unsigned long n){
    if(c59_chain.stage==3 && c59_equal(f,n)){
        ZB_ADD(c59_full);__atomic_fetch_add(&c59_linked,n,__ATOMIC_RELAXED);
        if(c59_chain.kind<=2)ZB_ADD(c59_argb);
        else if(c59_chain.kind==7)ZB_ADD(c59_half);
        else ZB_ADD(c59_mask);
    }
    c59_chain.stage=0;
}
static void c59_dump(void){
    say("manet-z59: trials=%u hits=%u pixels=%u busy=%u stop=%u audits=%u bad=%u\n",
        c59_trials,c59_hits,c59_pixels,c59_busy,c59_stop,c59_audits,c59_bad);
    say("manet-z59: sampled=%u pair=%u full=%u area=%u argb=%u mask=%u half=%u\n",
        c59_sampled,c59_pair,c59_full,c59_linked,c59_argb,c59_mask,c59_half);
}
