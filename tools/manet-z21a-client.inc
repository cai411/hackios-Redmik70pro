/* Save the two planes only on already selected CA calls. Keep no pointer
 * that can later be dereferenced. Use the destination as a lookup hint.
 * A later call must prove it consumes the entire result on this thread. */
struct ca21a_history {
    uintptr_t addr;
    unsigned lock,ticket,window;
    pthread_t owner;
    uint64_t saved;
    struct ca21_planes input;
    uint32_t expected[CA21_N];
};
static struct ca21a_history ca21a_recent[32];
static unsigned ca21a_depth[CA21_DIRECT],ca21a_shared[CA21_DIRECT],ca21a_gap[CA21_DIRECT];
static unsigned ca21a_slot(const void *addr){
    uintptr_t x=(uintptr_t)addr;
    return ((x>>4)^(x>>10)^(x>>17))&31;
}
static void ca21a_keep(void *dst,unsigned n,const struct ca21_planes *pair,const uint32_t *ref){
    struct ca21a_history *h=&ca21a_recent[ca21a_slot(dst)];
    if(!zb_lock(&h->lock))return;
    h->input=*pair;
    memcpy(h->expected,ref,1024);
    h->owner=pthread_self();h->ticket=n;h->window=ZB_GET(zf_limit);
    h->saved=micros(mach_absolute_time());
    ZB_SET(h->addr,(uintptr_t)dst);ZB_SET(h->lock,0);
}
static __attribute__((noinline)) bool ca21a_try(const void *a,const void *b,void *dst,unsigned n,
                                                unsigned limit,struct ca21a_history *h){
    if(!zb_lock(&h->lock))return false;
    unsigned age=n-h->ticket;
    uint64_t t=micros(mach_absolute_time());
    bool match=age && age<=512 && t>=h->saved && t-h->saved<=1000 &&
               h->window==ZB_GET(zf_limit) && ZB_GET(h->addr)==(uintptr_t)b &&
               pthread_equal(h->owner,pthread_self()) && !memcmp(h->expected,b,1024);
    if(!match || !zb_lock(&ca21_lock)){ZB_SET(h->lock,0);return false;}
    struct ca21_live job={.third=1,.layers=h->input};
    unsigned gap=(unsigned)(t-h->saved);
    ZB_SET(h->addr,0);ZB_SET(h->lock,0);
    bool used=false;
    memcpy(job.outer,a,1024);
    unsigned shared=ca21a_overlap(&job);
    unsigned i=ca21_tried;
    if(shared && i<limit && i<CA21_DIRECT && t>=ZB_GET(ca21_next) &&
       !ZB_GET(zf_deadline) && ZB_GET(zb_active) && !ZB_GET(ca21_bad)){
        struct ca21_event *e=ca21_events+i;
        e->mixed=ca21_valid(&job.layers);
        e->first=t;e->tag=job.tag=i+1;
        ca21a_depth[i]=3;ca21a_shared[i]=shared;ca21a_gap[i]=gap;
        ZB_SET(ca21_next,t+120000);
        ZB_ADD(ca21_tried);
        struct ca21_planes keep=job.layers;
        if(!ioctl(zd_fd,_IOWR('H',49,struct ca21_live),&job)){
            uint32_t ref[CA21_N];
            zf_over(a,b,(void *)ref,CA21_N);
            e->seq=job.seq;e->fence=job.fence;e->phase=job.phase;
            if(job.third==1 && job.tag==i+1 && job.phase>=2 && job.phase<=9 &&
               job.seq && job.seq<=CA21_DIRECT && job.fence==0x5100u+job.seq &&
               !memcmp(&job.layers,&keep,sizeof(keep)) && !memcmp(job.outer,a,1024) &&
               !memcmp(job.output,ref,1024)){
                memcpy(dst,job.output,1024);
                ca21_used++;e->used=1;used=true;
            }else ZB_ADD(ca21_bad);
        }else e->err=errno;
        e->last=micros(mach_absolute_time());
    }
    ZB_SET(ca21_lock,0);
    return used;
}
static inline bool ca21a_live(const void *a,const void *b,void *dst,unsigned n){
    struct ca21a_history *h=&ca21a_recent[ca21a_slot(b)];
    if(ZB_GET(h->addr)!=(uintptr_t)b || ZB_GET(zf_deadline))return false;
    unsigned w=ZB_GET(zf_limit),quota=(w==24?1:w==44?2:w==64?3:4)*6;
    if(ZB_GET(ca21_tried)>=quota || micros(mach_absolute_time())<ZB_GET(ca21_next))return false;
    return ca21a_try(a,b,dst,n,quota,h);
}
