/* Reuse the packed path only if it beats the previous 256-pixel routine.
 * All first-pass inputs are owned stack arrays. The system vImage test
 * still gates the entire accelerated path. */
static unsigned zp_packed,zp_armed;
static void zp_select(void){
    uint32_t a[256],b[256],old[256],trial[256];
    uint64_t scalar=0,packed=0;
    unsigned wins=0;
    for(unsigned r=0;r<128;r++){
        for(unsigned i=0;i<256;i++){
            unsigned x=(i*131u+r*59u)&255;
            a[i]=(r/2)%4==0?0:(r/2)%4==1?(0xff000000u|x):(x*0x01010101u);
            b[i]=0xff000000u|((x*0x9e3779b1u)&0xffffffu);
        }
        uint64_t start=mach_absolute_time();
        if(r&1)ca21_over((void*)a,(void*)b,(void*)trial,256);
        else zf_over((void*)a,(void*)b,(void*)old,256);
        uint64_t mid=mach_absolute_time();
        if(r&1)zf_over((void*)a,(void*)b,(void*)old,256);
        else ca21_over((void*)a,(void*)b,(void*)trial,256);
        uint64_t end=mach_absolute_time();
        if(memcmp(old,trial,1024))return;
        uint64_t plain=(r&1)?end-mid:mid-start;
        uint64_t fast=(r&1)?mid-start:end-mid;
        scalar+=plain;packed+=fast;wins+=fast<plain;
    }
    zp_packed=packed && packed*100<scalar*97 && wins>64;
}
/* The async collector is often busy while dragging. In the last gesture,
 * a bounded number of ordinary CPU rows can independently seed the same
 * three-plane verifier. Copy both inputs before a possible in-place store.
 * The next call must prove ownership, freshness and exact intermediate
 * bytes. Never count this inner CPU blend as GPU work. */
static __attribute__((noinline)) bool zp_arm(const void *a,const void *b,void *dst,unsigned n){
    if(ZB_GET(zf_limit)!=104 || ZB_GET(zf_deadline) || ZB_GET(ca21_bad) ||
       ZB_GET(ca21_tried)>=24 || ZB_GET(zp_armed)>=1024 ||
       micros(mach_absolute_time())<ZB_GET(ca21_next) || !zf_candidate(a))return false;
    struct ca21_planes q;
    memcpy(q.top,a,1024);
    memcpy(q.bottom,b,1024);
    if(!ca21_valid(&q))return false;
    unsigned budget=ZB_GET(zp_armed);
    if(budget>=1024 || !__atomic_compare_exchange_n(&zp_armed,&budget,budget+1,0,
            __ATOMIC_RELAXED,__ATOMIC_RELAXED))return false;
    zf_over((const void*)q.top,(const void*)q.bottom,dst,256);
    ca21a_keep(dst,n,&q,dst);
    return true;
}
static inline void zp_fixed_blend(const void *a,const void *b,void *dst,unsigned n){
    if((n&63u)==13 && zp_arm(a,b,dst,n))return;
    if(zp_packed)ca21_over(a,b,dst,256);
    else zf_over(a,b,dst,256);
}
