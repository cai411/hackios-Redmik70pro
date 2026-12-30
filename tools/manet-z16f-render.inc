/* Reuse the z16e long projection, matrix, A8 samplers and 256-pixel
 * mailbox. Only the variable-width blend and three new kernels are added. */
#define zc_draw6 ze_draw6
#include "manet-z16e-render.inc"
#undef zc_draw6
#include "manet-z16f-mask.h"

extern void zc_ref7(const uint8_t *,unsigned,uint32_t *,unsigned);
extern void zc_ref8(const uint8_t *,unsigned,uint32_t *,unsigned);
extern void zc_ref9(const uint8_t *,unsigned,uint32_t *,unsigned);
extern int zf_half(const uint8_t *,unsigned,uint32_t *);
extern int zf_distance(const struct zf_mask *,unsigned,uint32_t *,unsigned);
extern void zf_over(const uint8_t *,const uint8_t *,uint8_t *,unsigned);
static unsigned zf_accept,zf_reject[4];
enum { ZF_SIZE=1024 };
struct zf_line {
    unsigned lock,stamp,n,kind;
    struct zf_mask key;
    uint32_t pixels[256];
};
static struct zf_line zf_lines[ZF_SIZE];
struct zf_bin {
    struct zd_stats row;
    unsigned hits,probe,miss,hit_checks;
};
static struct zf_bin zf_ops[3][4][4];
#define ZF_INC(x,v) __atomic_fetch_add(&(x),(uint64_t)(v),__ATOMIC_RELAXED)
static inline unsigned zf_bucket(unsigned n){
    return n<16?0:n<64?1:n<=256?2:3;
}
/* The key is a value snapshot of every input read by the two SDF
 * samplers. No texture identity or pointer lifetime is assumed. */
static bool zf_geometry(const uint8_t *sd,unsigned kind,struct zf_mask *q){
    const uint8_t *p,*delta,*shape;
    if(!sd)return false;
    unsigned idx;
    memcpy(&idx,sd+8,4);
    if(idx>7)return false;
    memcpy(&p,sd+16,8);memcpy(&delta,sd+24,8);memcpy(&shape,sd+104,8);
    if(!p || !delta || !shape)return false;
    *q=(struct zf_mask){0};
    memcpy(q->p,p+32+8*idx,8);
    memcpy(q->step,delta+32+8*idx,8);
    q->mode=sd[48];
    if(q->mode==5)memcpy(q->bounds,sd+84,16);
    shape+=48*idx;
    memcpy(q->shape,shape,8);
    memcpy(q->shape+3,shape+12,kind==2?32:20);
    return true;
}
static unsigned zf_hash(const struct zf_mask *q,unsigned n,unsigned k){
    unsigned a,b,c,d;
    memcpy(&a,q->p,4);memcpy(&b,q->p+1,4);
    memcpy(&c,q->shape,4);memcpy(&d,q->step,4);
    uint32_t x=(a*0x9e3779b1u)^(b*0x85ebca77u)^(c+17*d)^(n*131+k);
    x=(x^(x>>16))*0x7feb352du;
    return (x^(x>>15))|1;
}
static int zf_row(unsigned k,const uint8_t *sd,const struct zf_mask *q,unsigned n,uint32_t *d){
    return k ? zf_distance(q,n,d,k-1) : zf_half(sd,n,d);
}
static __attribute__((noinline)) void zf_verify(struct zf_bin *bin,unsigned k,unsigned n,
                     const uint8_t *sd,const struct zf_mask *q,zd_sampler_fn fn,
                     uint32_t *dst,unsigned flags,const uint32_t *bg,const uint32_t *fg,
                     const uint32_t *mask){
    struct zd_stats *s=&bin->row;
    uint32_t trial[2048];
    uint64_t a=mach_absolute_time();
    int ok=1;
    if(k==3)zf_over((const void *)fg,(const void *)bg,(void *)trial,n);
    else ok=zf_row(k,sd,q,n,trial);
    uint64_t b=mach_absolute_time();
    if(k==3)zc_ref6(dst,bg,fg,n,mask);
    else fn(sd,n,dst,flags);
    uint64_t c=mach_absolute_time();
    if(!ok){ZF_INC(s->skipped,1);return;}
    if(memcmp(trial,dst,4*n)){
        ZB_SET(zf_reject[k],1);
        ZB_ADD(s->bad);
    }
    if(c-b>b-a)ZB_ADD(s->wins);
    ZF_INC(s->orig,c-b);ZF_INC(s->opt,b-a);
    __atomic_fetch_add(&s->verify,1,__ATOMIC_RELEASE);
}
static void zf_draw(unsigned k,zd_sampler_fn fn,const uint8_t *sd,unsigned n,uint32_t *dst,unsigned flags){
    unsigned g=ZB_GET(zc_group);
    if(!n)return;
    if(!g || !ZB_GET(zb_active) || n>2048 || !dst || !sd){fn(sd,n,dst,flags);return;}
    struct zf_bin *b=&zf_ops[g-1][k][zf_bucket(n)];
    struct zd_stats *s=&b->row;
    unsigned seq=ZB_ADD(s->calls),checked=ZB_GET(s->verify);
    struct zf_mask q;
    if(!ZB_GET(zf_reject[k]) && (!k || zf_geometry(sd,k,&q))){
        if(checked<32 || !(seq&255)){
            zf_verify(b,k,n,sd,&q,fn,dst,flags,NULL,NULL,NULL);
            return;
        }
        if(zd_wins(s,checked)){
            struct zf_line *line=NULL;
            unsigned hash=0;
            if(k && n>=64 && n<=256){
                hash=zf_hash(&q,n,k);
                line=&zf_lines[hash>>22];
                unsigned attempts=ZB_ADD(b->probe);
                /* Bound traffic from constantly changing geometry. Retain
                 * one probe per 32 calls when there was almost no reuse. */
                if(attempts>=4096 && ZB_GET(b->hits)*128u<attempts && (attempts&31))line=NULL;
                if(line && ZB_GET(line->stamp)==hash && zb_lock(&line->lock)){
                    bool hit=line->n==n && line->kind==k && !memcmp(&q,&line->key,sizeof(q));
                    if(hit)memcpy(dst,line->pixels,n*4);
                    ZB_SET(line->lock,0);
                    if(hit){
                        unsigned t=ZB_ADD(b->hits);
                        if(!(t&255)){
                            uint32_t check[256];
                            memcpy(check,dst,n*4);
                            fn(sd,n,dst,flags);
                            ZB_ADD(b->hit_checks);
                            if(memcmp(check,dst,n*4)){ZB_SET(zf_reject[k],1);ZB_ADD(s->bad);}
                        }
                        zd_fast(s,n);
                        return;
                    }
                }
            }
            if(zf_row(k,sd,&q,n,dst)){
                if(line && zb_lock(&line->lock)){
                    line->n=n;line->kind=k;line->key=q;
                    memcpy(line->pixels,dst,4*n);
                    ZB_SET(line->stamp,hash);
                    ZB_SET(line->lock,0);
                    ZB_ADD(b->miss);
                }
                zd_fast(s,n);return;
            }
        }
    }
    ZF_INC(s->skipped,1);fn(sd,n,dst,flags);
}
static void zc_draw7(const uint8_t *sd,unsigned n,uint32_t *d,unsigned f){zf_draw(0,zc_ref7,sd,n,d,f);}
static void zc_draw8(const uint8_t *sd,unsigned n,uint32_t *d,unsigned f){zf_draw(1,zc_ref8,sd,n,d,f);}
static void zc_draw9(const uint8_t *sd,unsigned n,uint32_t *d,unsigned f){zf_draw(2,zc_ref9,sd,n,d,f);}
static void zc_draw6(uint32_t *dst,const uint32_t *bg,const uint32_t *fg,
                     unsigned long n,const uint32_t *mask){
    if(n==256){ze_draw6(dst,bg,fg,n,mask);return;}
    unsigned g=ZB_GET(zc_group);
    if(g && ZB_GET(zb_active) && n && n<=2048 && bg && fg && dst &&
       !zb_partial(bg,dst,4*n) && !zb_partial(fg,dst,4*n) && ZB_GET(zb_accel)){
        struct zf_bin *b=&zf_ops[g-1][3][zf_bucket(n)];
        struct zd_stats *s=&b->row;
        unsigned seq=ZB_ADD(s->calls),checked=ZB_GET(s->verify);
        if(!ZB_GET(zf_reject[3])){
            if(checked<32 || !(seq&255)){
                zf_verify(b,3,(unsigned)n,NULL,NULL,NULL,dst,0,bg,fg,mask);
                return;
            }
            if(zd_wins(s,checked)){
                zf_over((const void *)fg,(const void *)bg,(void *)dst,n);
                zd_fast(s,(unsigned)n);return;
            }
        }
        ZF_INC(s->skipped,1);
    }
    zc_ref6(dst,bg,fg,n,mask);
}
static void zf_dump(void){
    unsigned count=0;
    for(unsigned g=0;g<3;g++)for(unsigned k=0;k<4;k++)for(unsigned j=0;j<4;j++){
        struct zf_bin *b=&zf_ops[g][k][j];
        struct zd_stats *s=&b->row;
        if(!ZB_GET(s->calls))continue;
        uint64_t fast=ZB_GET(s->fast);
        say("manet-z16f: op %u %u %u %u %u %u %u %u %u %llu %llu %llu %u %u %u %u\n",
            g?7+g:0,k,j,ZB_GET(s->calls),ZB_GET(s->verify),ZB_GET(s->bad),ZB_GET(s->wins),
            (unsigned)(fast>>32),(unsigned)fast,ZB_GET(s->skipped),ZB_GET(s->orig),ZB_GET(s->opt),
            ZB_GET(b->probe),ZB_GET(b->hits),ZB_GET(b->hit_checks),ZB_GET(b->miss));
        count++;
    }
    say("manet-z16f: enabled=%u bins=%u rejects=%u\n",zf_accept,count,
        ZB_GET(zf_reject[0])+ZB_GET(zf_reject[1])+ZB_GET(zf_reject[2])+ZB_GET(zf_reject[3]));
}
#undef ZF_INC
