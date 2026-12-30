/* Single screen presenter appends each immutable sample. The GPU worker
 * snapshots the committed prefix once after the final service releases.
 * No printing, allocation, or waiting on the measured presentation path. */
struct d32_sample {
    uint32_t p,f,s,m,l,seq,e,px,c,t,g,w,b,v,d,r,bad,h,err,total,dt,gap,pick;
    uint64_t begin,end,done;
};
static struct d32_sample d32_samples[2048];
static unsigned d32_committed,d32_lost;
static void d32_record(struct d32_sample s){
    unsigned i=__atomic_load_n(&d32_committed,__ATOMIC_RELAXED);
    if(i>=2048){__atomic_fetch_add(&d32_lost,1u,__ATOMIC_RELAXED);return;}
    d32_samples[i]=s;
    __atomic_store_n(&d32_committed,i+1,__ATOMIC_RELEASE);
}
extern "C" void manet_d32_dump(void);
extern "C" void manet_d32_dump(void){
    unsigned n=__atomic_load_n(&d32_committed,__ATOMIC_ACQUIRE);
    for(unsigned i=0;i<n;i++){
        const struct d32_sample &a=d32_samples[i];
        IOLog("manet-c30: D31 %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %llu %llu %llu\n",
            a.p,a.f,a.s,a.m,a.l,a.seq,a.e,a.px,a.c,a.t,a.g,a.w,a.b,a.v,a.d,a.r,a.bad,a.h,a.err,
            a.total,a.dt,a.gap,a.pick,(unsigned long long)a.begin,(unsigned long long)a.end,(unsigned long long)a.done);
        if((i&31)==31)IOSleep(1);
    }
    IOLog("manet-c30: D32 records=%u lost=%u\n",n,__atomic_load_n(&d32_lost,__ATOMIC_RELAXED));
}
