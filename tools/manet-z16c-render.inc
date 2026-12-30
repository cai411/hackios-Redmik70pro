/* Local 24B119 CA row adapter. Old Y1 A8 telemetry remains independent.
 * 2..7, drag and release have independent warm-up and timing records. */
extern int zc_pixels(const uint8_t *,unsigned,uint32_t *,unsigned);
extern int zc_matrix(uint32_t *,const uint32_t *,unsigned long,const float *);
static unsigned zc_group,zc_reject[6],zc_accept;
struct __attribute__((aligned(64))) zc_row_stats {
    unsigned calls,verify,bad,fast,pixels,skip;
    uint64_t orig,opt;
};
static struct zc_row_stats zc_rows[3][6];
static void zc_touch(unsigned type){
    static unsigned downs;
    if(type==HAKIOS_TOUCH_DOWN && ++downs<=4)ZB_SET(zc_group,downs==4?2:1);
    if(type==HAKIOS_TOUCH_UP && downs==4)ZB_SET(zc_group,3);
}
static void zc_dump(void){
    ZB_SET(zc_group,0);
    /* The calling utility thread is independent of both rendering and HID. */
    usleep(20000);
    say("manet-z16c: renderer=%u\n",zc_accept);
    for(unsigned g=0;g<3;g++)for(unsigned k=0;k<6;k++){
        struct zc_row_stats *s=&zc_rows[g][k];
        say("manet-z16c: group=%u kind=%u calls=%u verify=%u bad=%u fast=%u pixels=%u skip=%u orig=%llu opt=%llu\n",
            g?7+g:0,k,ZB_GET(s->calls),ZB_GET(s->verify),ZB_GET(s->bad),ZB_GET(s->fast),
            ZB_GET(s->pixels),ZB_GET(s->skip),ZB_GET(s->orig),ZB_GET(s->opt));
    }
}
static inline void zc_compare(struct zc_row_stats *s,unsigned k,unsigned n,const uint32_t *native,
                              const uint32_t *trial,uint64_t a,uint64_t b,uint64_t c){
    if(memcmp(native,trial,4*n)){
        ZB_SET(zc_reject[k],1);
        ZB_ADD(s->bad);
    }
    /* Very long off-CPU intervals can distort microbenchmarks. Include both
     * measurements in the report regardless, never remove a display frame. */
    __atomic_fetch_add(&s->orig,c-b,__ATOMIC_RELAXED);
    __atomic_fetch_add(&s->opt,b-a,__ATOMIC_RELAXED);
    __atomic_fetch_add(&s->verify,1,__ATOMIC_RELEASE);
}
static inline bool zc_check(const struct zc_row_stats *s,unsigned ticket){
    return ZB_GET(s->verify)<32 || !(ticket&255u);
}
static inline bool zc_wins(const struct zc_row_stats *s){
    return ZB_GET(s->opt)<ZB_GET(s->orig);
}
typedef void (*zc_sampler_fn)(const uint8_t *,unsigned,uint32_t *,unsigned);
static void zc_sample(unsigned k,zc_sampler_fn native,const uint8_t *sd,unsigned n,
                      uint32_t *dst,unsigned flags){
    unsigned group=ZB_GET(zc_group);
    if(!group || !ZB_GET(zb_active)){native(sd,n,dst,flags);return;}
    struct zc_row_stats *s=&zc_rows[group-1][k];
    unsigned ticket=ZB_ADD(s->calls);
    if(n>=16 && n<=256 && !(n&7) && !ZB_GET(zc_reject[k])){
        if(zc_check(s,ticket)){
            uint32_t trial[256];
            uint64_t a=mach_absolute_time();
            int valid=zc_pixels(sd,n,trial,k);
            uint64_t b=mach_absolute_time();
            native(sd,n,dst,flags);
            if(valid)zc_compare(s,k,n,dst,trial,a,b,mach_absolute_time());
            else ZB_ADD(s->skip);
            return;
        }
        if(zc_wins(s) && zc_pixels(sd,n,dst,k)){
            ZB_ADD(s->fast);
            __atomic_fetch_add(&s->pixels,n,__ATOMIC_RELAXED);
            return;
        }
    }
    ZB_ADD(s->skip);
    native(sd,n,dst,flags);
}
#define ZC_SAMPLE_ROW(N) \
    extern void zc_ref##N(const uint8_t *,unsigned,uint32_t *,unsigned); \
    static void zc_draw##N(const uint8_t *sd,unsigned n,uint32_t *d,unsigned flags){ \
        zc_sample(N,zc_ref##N,sd,n,d,flags); \
    }
ZC_SAMPLE_ROW(0)
ZC_SAMPLE_ROW(1)
ZC_SAMPLE_ROW(2)
ZC_SAMPLE_ROW(3)
ZC_SAMPLE_ROW(4)
#undef ZC_SAMPLE_ROW
extern void zc_ref5(uint32_t *,const uint32_t *,unsigned long,const float *);
static void zc_draw5(uint32_t *dst,const uint32_t *src,unsigned long n,const float *m){
    unsigned group=ZB_GET(zc_group);
    if(!group || !ZB_GET(zb_active)){zc_ref5(dst,src,n,m);return;}
    struct zc_row_stats *s=&zc_rows[group-1][5];
    unsigned ticket=ZB_ADD(s->calls);
    if(n>=16 && n<=256 && !(n&3) && !ZB_GET(zc_reject[5])){
        if(zc_check(s,ticket)){
            uint32_t trial[256];
            uint64_t a=mach_absolute_time();
            /* Trial first: native is allowed to overwrite its input. */
            int valid=zc_matrix(trial,src,n,m);
            uint64_t b=mach_absolute_time();
            zc_ref5(dst,src,n,m);
            if(valid)zc_compare(s,5,(unsigned)n,dst,trial,a,b,mach_absolute_time());
            else ZB_ADD(s->skip);
            return;
        }
        if(zc_wins(s) && zc_matrix(dst,src,n,m)){
            ZB_ADD(s->fast);
            __atomic_fetch_add(&s->pixels,(unsigned)n,__ATOMIC_RELAXED);
            return;
        }
    }
    ZB_ADD(s->skip);
    zc_ref5(dst,src,n,m);
}
/* The software renderer's Sover true specialization already has two fully
 * expanded spans. Feed those real pixels to the existing bounded z16b path. */
extern void zc_ref6(uint32_t *,const uint32_t *,const uint32_t *,unsigned long,const uint32_t *);
static void zc_draw6(uint32_t *dst,const uint32_t *back,const uint32_t *front,
                     unsigned long n,const uint32_t *mask){
    if(n==ZB_N && ZB_GET(zc_group) && ZB_GET(zb_active) && front && back && dst){
        zb_buf a={(void *)front,1,n,4*n},b={(void *)back,1,n,4*n},o={dst,1,n,4*n};
        if(!zb_blend(&a,&b,&o,16))return;
    }
    zc_ref6(dst,back,front,n,mask);
}
