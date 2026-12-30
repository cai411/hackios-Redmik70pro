/* z16d. Keep separate speed decisions for each phase, length and projection
 * mode. The first 32 accepted rows and all audit rows use system output. */
extern int zd_pixels(const uint8_t *,unsigned,uint32_t *,unsigned);
extern int zc_matrix(uint32_t *,const uint32_t *,unsigned long,const float *);
static unsigned zc_group,zc_reject[6],zc_accept;
enum { ZD_LENGTHS=8, ZD_MODES=7, ZD_KINDS=6, ZD_REASONS=10 };
struct __attribute__((aligned(64))) zd_stats {
    unsigned calls,verify,bad,wins;
    uint64_t orig,opt,fast,skipped;
};
struct __attribute__((aligned(64))) zd_miss {
    unsigned calls,measured;
    uint64_t pixels,ticks,sample_pixels;
};
static struct zd_stats zd_rows[3][ZD_KINDS-1+ZD_MODES][ZD_LENGTHS];
static struct zd_miss zd_reasons[3][ZD_REASONS];
#define ZD_INC(x,v) __atomic_fetch_add(&(x),(uint64_t)(v),__ATOMIC_RELAXED)
#define ZD_INLINE static inline __attribute__((always_inline))

static void zc_touch(unsigned type){
    static unsigned downs;
    if(type==HAKIOS_TOUCH_DOWN && ++downs<=4)ZB_SET(zc_group,downs==4?2:1);
    if(type==HAKIOS_TOUCH_UP && downs==4)ZB_SET(zc_group,3);
}
static void zc_dump(void){
    ZB_SET(zc_group,0);
    usleep(20000);
    unsigned rows=0,misses=0;
    for(unsigned g=0;g<3;g++){
        unsigned group=g?7+g:0;
        for(unsigned i=0;i<ZD_KINDS-1+ZD_MODES;i++)for(unsigned b=0;b<ZD_LENGTHS;b++){
            struct zd_stats *s=&zd_rows[g][i][b];
            unsigned count=ZB_GET(s->calls);
            if(!count)continue;
            unsigned k=i<ZD_MODES ? 0 : i-ZD_MODES+1;
            uint64_t fast=ZB_GET(s->fast);
            say("manet-z16d: row %u %u %u %u %u %u %u %u %u %u %llu %llu %llu\n",
                group,k,k?0:i,b,count,ZB_GET(s->verify),ZB_GET(s->bad),ZB_GET(s->wins),
                (unsigned)(fast>>32),(unsigned)fast,ZB_GET(s->skipped),ZB_GET(s->orig),ZB_GET(s->opt));
            rows++;
        }
        for(unsigned i=1;i<ZD_REASONS;i++){
            struct zd_miss *m=&zd_reasons[g][i];
            if(!ZB_GET(m->calls))continue;
            say("manet-z16d: miss %u %u %u %llu %u %llu %llu\n",group,i,ZB_GET(m->calls),
                ZB_GET(m->pixels),ZB_GET(m->measured),ZB_GET(m->sample_pixels),ZB_GET(m->ticks));
            misses++;
        }
    }
    say("manet-z16d: renderer=%u rows=%u misses=%u\n",zc_accept,rows,misses);
}
ZD_INLINE unsigned zd_bucket(unsigned long n){
    return !n||n>256 ? 4 : n<16 ? 0 : n<64 ? 1 : n<256 ? 2 : 3;
}
static void zd_compare(struct zd_stats *s,unsigned k,unsigned n,const uint32_t *native,
                       const uint32_t *trial,uint64_t a,uint64_t b,uint64_t c){
    if(memcmp(native,trial,4*n)){
        ZB_SET(zc_reject[k],1);
        ZB_ADD(s->bad);
    }
    if(c-b>b-a)ZB_ADD(s->wins);
    ZD_INC(s->orig,c-b);
    ZD_INC(s->opt,b-a);
    __atomic_fetch_add(&s->verify,1,__ATOMIC_RELEASE);
}
/* Require both cumulative gain and a majority of individual wins, so one
 * descheduled reference call cannot enable a slower path on its own. */
ZD_INLINE bool zd_wins(const struct zd_stats *s,unsigned checked){
    return 2*ZB_GET(s->wins)>checked && ZB_GET(s->opt)<ZB_GET(s->orig);
}
ZD_INLINE void zd_fast(struct zd_stats *s,unsigned n){
    /* Pack rows and pixels into one relaxed update. The fixed 13 s gesture
     * window is well below 2^32 fast pixels per bin. Enforce bounds offline. */
    ZD_INC(s->fast,(1ULL<<32)+n);
}
typedef void (*zd_sampler_fn)(const uint8_t *,unsigned,uint32_t *,unsigned);
static void zd_fallback(struct zd_stats *s,unsigned g,unsigned k,unsigned why,zd_sampler_fn ref,
                        const uint8_t *sd,unsigned n,uint32_t *dst,unsigned flags){
    ZD_INC(s->skipped,n);
    if(!k){
        struct zd_miss *m=&zd_reasons[g][why];
        ZD_INC(m->pixels,n);
        if(!(ZB_ADD(m->calls)&63u)){
            uint64_t t=mach_absolute_time();
            ref(sd,n,dst,flags);
            ZD_INC(m->ticks,mach_absolute_time()-t);
            ZB_ADD(m->measured);
            ZD_INC(m->sample_pixels,n);
            return;
        }
    }
    ref(sd,n,dst,flags);
}
/* Keep the 8 KiB audit scratch out of the steady-state stack frame. */
static __attribute__((noinline)) int ze_trial(struct zd_stats *s,unsigned k,zd_sampler_fn ref,
                      const uint8_t *sd,unsigned n,uint32_t *dst,unsigned flags){
    if(n>2048)return -1;
    uint32_t trial[2048];
    uint64_t a=mach_absolute_time();
    int rc=zd_pixels(sd,n,trial,k);
    if(rc>0){
        uint64_t b=mach_absolute_time();
        ref(sd,n,dst,flags);
        zd_compare(s,k,n,dst,trial,a,b,mach_absolute_time());
    }
    return rc;
}
static void zd_sample(unsigned k,zd_sampler_fn ref,const uint8_t *sd,unsigned n,
                      uint32_t *dst,unsigned flags){
    unsigned group=ZB_GET(zc_group);
    if(!group || !ZB_GET(zb_active)){ref(sd,n,dst,flags);return;}
    unsigned mode=k ? k+ZD_MODES-1 : (sd && n && sd[48]<6 ? sd[48] : 6);
    unsigned len=zd_bucket(n),g=group-1;
    if(!k && mode==5 && n>256 && n<=2048)
        len=n<=512 ? 5 : n<=1024 ? 6 : 7;
    struct zd_stats *s=&zd_rows[g][mode][len];
    unsigned ticket=ZB_ADD(s->calls),checked=ZB_GET(s->verify);
    int rc=-1;
    if(len!=4 && !ZB_GET(zc_reject[k])){
        if(checked<32 || !(ticket&255u)){
            rc=ze_trial(s,k,ref,sd,n,dst,flags);
            if(rc>0)return;
        }else if(zd_wins(s,checked)){
            rc=zd_pixels(sd,n,dst,k);
            if(rc>0){zd_fast(s,n);return;}
        }else rc=-8;
    }else if(len!=4)rc=-9;
    zd_fallback(s,g,k,rc<0 && rc>=-9 ? (unsigned)-rc : 7,ref,sd,n,dst,flags);
}
#define ZD_SAMPLE_ROW(N) \
    extern void zc_ref##N(const uint8_t *,unsigned,uint32_t *,unsigned); \
    static void zc_draw##N(const uint8_t *sd,unsigned n,uint32_t *d,unsigned flags){ \
        zd_sample(N,zc_ref##N,sd,n,d,flags); \
    }
ZD_SAMPLE_ROW(0)
ZD_SAMPLE_ROW(1)
ZD_SAMPLE_ROW(2)
ZD_SAMPLE_ROW(3)
ZD_SAMPLE_ROW(4)
#undef ZD_SAMPLE_ROW
extern void zc_ref5(uint32_t *,const uint32_t *,unsigned long,const float *);
static void zc_draw5(uint32_t *dst,const uint32_t *src,unsigned long n,const float *m){
    unsigned group=ZB_GET(zc_group);
    if(!group || !ZB_GET(zb_active)){zc_ref5(dst,src,n,m);return;}
    unsigned len=zd_bucket(n);
    struct zd_stats *s=&zd_rows[group-1][ZD_MODES+4][len];
    unsigned ticket=ZB_ADD(s->calls),checked=ZB_GET(s->verify);
    if(len!=4 && !ZB_GET(zc_reject[5])){
        if(checked<32 || !(ticket&255u)){
            uint32_t trial[256];
            uint64_t a=mach_absolute_time();
            int valid=zc_matrix(trial,src,n,m);
            uint64_t b=mach_absolute_time();
            zc_ref5(dst,src,n,m);
            if(valid>0)zd_compare(s,5,(unsigned)n,dst,trial,a,b,mach_absolute_time());
            else ZD_INC(s->skipped,n);
            return;
        }
        if(zd_wins(s,checked) && zc_matrix(dst,src,n,m)>0){
            zd_fast(s,(unsigned)n);
            return;
        }
    }
    ZD_INC(s->skipped,n);
    zc_ref5(dst,src,n,m);
}
extern void zc_ref6(uint32_t *,const uint32_t *,const uint32_t *,unsigned long,const uint32_t *);
static void zc_draw6(uint32_t *dst,const uint32_t *back,const uint32_t *front,
                     unsigned long n,const uint32_t *mask){
    if(n!=ZB_N || !front || !back || !dst)zd_split();
    if(n==ZB_N && ZB_GET(zc_group) && ZB_GET(zb_active) && front && back && dst){
        zb_buf a={(void *)front,1,n,4*n},b={(void *)back,1,n,4*n},o={dst,1,n,4*n};
        if(!zb_blend(&a,&b,&o,16))return;
    }
    zc_ref6(dst,back,front,n,mask);
}
#undef ZD_INC
#undef ZD_INLINE
