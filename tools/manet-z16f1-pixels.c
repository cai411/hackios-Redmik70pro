/* z16f1 reuses all seven z16e operations. The extra kernels consume only
 * CPU row buffers. Keep FMA placement and repeated coordinate increments
 * explicit: the low bits affect coverage at rounded corners. */
#include "manet-z16e-pixels.c"
#include "manet-z16b-blend.h"
#include "manet-z16f-mask.h"

void zf_over(const uint8_t *top,const uint8_t *bottom,uint8_t *out,unsigned n){
    z16b_over(top,bottom,out,n);
}
/* Fast reject for opaque and transparent tiles. The sender and worker
 * both still verify premultiplication and actual overlap on every row. */
int zf_candidate(const uint8_t *a){
    for(unsigned i=0;i<1024;i+=64){
        uint8x16_t alpha=vld4q_u8(a+i).val[3];
        if(vmaxvq_u8(vminq_u8(alpha,vmvnq_u8(alpha))))return 1;
    }
    return 0;
}

/* The producer expands a normal mantissa by repeating its ten bits,
 * including the top three bits a third time. Hardware half->float alone
 * would produce different bytes around quantization thresholds. */
ZC_INLINE uint16x4_t zf_color(uint16x4_t raw) {
    /* Negative and NaN lanes quantize to zero, +infinity to 255.
     * Clamping here makes the high ten fraction bits and biased exponent
     * one shift. The synthesized exponent for tiny/zero values is harmless:
     * even its largest value rounds to byte zero. */
    uint16x4_t positive=vand_u16(raw,vcle_u16(raw,vdup_n_u16(0x7c00)));
    uint32x4_t p=vmovl_u16(vmin_u16(positive,vdup_n_u16(0x3c00)));
    uint32x4_t m=vandq_u32(p,vdupq_n_u32(1023));
    uint32x4_t hi=vaddq_u32(vdupq_n_u32(0x38000000u),vshlq_n_u32(p,13));
    uint32x4_t lo=vorrq_u32(vshlq_n_u32(m,3),vshrq_n_u32(m,7));
    float32x4_t c=vreinterpretq_f32_u32(vorrq_u32(hi,lo));
    return vmovn_u32(vcvtq_u32_f32(vfmaq_n_f32(vdupq_n_f32(.5f),c,255.f)));
}
ZC_INLINE uint8x8_t zf_pair(const uint8_t *r,unsigned x,unsigned w){
    const uint8_t *p=r+8*x;
    uint16x4_t a=zf_color(vreinterpret_u16_u8(vld1_u8(p)));
    uint16x4_t b=x+1<w ? zf_color(vreinterpret_u16_u8(vld1_u8(p+8))) : a;
    const uint8x8_t order={2,1,0,3,6,5,4,7};
    return vtbl1_u8(vmovn_u16(vcombine_u16(a,b)),order);
}
ZC_INLINE uint8x16_t zf_four(const uint8_t *p){
    return vcombine_u8(zf_pair(p,0,4),zf_pair(p,2,4));
}
/* One-texel stepping: each new four-pixel block needs just four
 * conversions per contributing row, even with two fractional weights.
 * Never fetch the next block for an aligned final store. */
ZC_INLINE uint8x16_t zf_vertical(const uint8_t *p,uint64_t pitch,unsigned v){
    uint8x16_t t=zf_four(p);
    if(v&0xff00)t=lerp16(t,zf_four(p+pitch),vdupq_n_s16((v>>1)&0x7f80));
    return t;
}
int zf_half(const uint8_t *sd,unsigned n,uint32_t *d){
    if(!sd || !n || n>2048 || !d)return 0;
    const uint8_t *info=plane(sd);
    if(!info)return 0;
    const uint8_t *src=plane(info);
    uint64_t pitch;
    __builtin_memcpy(&pitch,info+16,8);
    unsigned lx=word(info+32),ly=word(info+36);
    unsigned w=1+(lx>>16),h=1+(ly>>16);
    if(!src || w>8192 || h>8192 || pitch<w*8 || pitch>65536 ||
       !apart(src,pitch*h,d,n*4) ||
       (((lx&ly&65535)!=65535) && (word(info+24)!=w || word(info+28)!=h)))return 0;
    int x=word(sd+52),dx=word(sd+56),y=word(sd+60),dy=word(sd+64);
    int64_t lastx=x+(int64_t)(n-1)*dx,lasty=y+(int64_t)(n-1)*dy;
    if(lastx>INT32_MAX || lastx<INT32_MIN || lasty>INT32_MAX || lasty<INT32_MIN)return 0;
    int xmax=(w-1)<<16,ymax=(h-1)<<16;
    unsigned i=0;
    if(dx==65536 && !dy && x>=32768 && n>=4){
        unsigned u=(unsigned)x-32768,first=u>>16;
        int t=y<=32768?0:y>=ymax+32768?ymax:y-32768;
        if(first<w && n<=w-first){
            const uint8_t *r=src+pitch*(t>>16)+8*first;
            if(u&0xff00){
                uint8x16_t prev=zf_vertical(r,pitch,t);
                int16x8_t wx=vdupq_n_s16((u>>1)&0x7f80);
                for(;i+8<=n;i+=4){
                    uint8x16_t next=zf_vertical(r+8*(i+4),pitch,t);
                    vst1q_u8((uint8_t *)(d+i),lerp16(prev,vextq_u8(prev,next,4),wx));
                    prev=next;
                }
            }else{
                for(;i+4<=n;i+=4)
                    vst1q_u8((uint8_t *)(d+i),zf_vertical(r+8*i,pitch,t));
            }
        }
    }
    for(;i<n;i++){
        int u=(int)((unsigned)x+i*(unsigned)dx),v=(int)((unsigned)y+i*(unsigned)dy);
        unsigned a=u<=32768?0:u>=xmax+32768?xmax:u-32768;
        unsigned b=v<=32768?0:v>=ymax+32768?ymax:v-32768;
        const uint8_t *r=src+pitch*(b>>16);
        uint8x8_t t=zf_pair(r,a>>16,w);
        if(b&0xff00)t=lerp8(t,zf_pair(r+pitch,a>>16,w),vdupq_n_s16((b>>1)&0x7f80));
        if(a&0xff00)t=lerp8(t,vext_u8(t,t,4),vdupq_n_s16((a>>1)&0x7f80));
        d[i]=vget_lane_u32(vreinterpret_u32_u8(t),0);
    }
    return 1;
}

typedef float32x4_t F;
typedef float16x4_t H;
#define V(a) vdupq_n_f32(a)
#define FP(a) vcvt_f16_f32(a)
#define FL(a) vcvt_f32_f16(a)
#define HN(a) vdup_n_f16(a)
ZC_INLINE F zf_invnorm(F x,F y){
    F a=x*x+y*y;
    F t=vrsqrteq_f32(a);
    t=t*vrsqrtsq_f32(a,t*t);
    return t*vrsqrtsq_f32(a,t*t);
}
ZC_INLINE F zf_clamp(F a,float low,float high){
    a=vbslq_f32(vcgtq_f32(a,V(high)),V(high),a);
    return vbslq_f32(vcgtq_f32(V(low),a),V(low),a);
}
ZC_INLINE uint32x4_t zf_component(F v){
    H x=FP(v)*HN(127);
    x=vminnm_f16(vmaxnm_f16(x,HN(-128)),HN(127));
    return vandq_u32(vreinterpretq_u32_s32(vcvtq_s32_f32(FL(x))),vdupq_n_u32(255));
}
ZC_INLINE uint32x4_t zf_pack(H distance,H nx,H ny,const float *m){
    H norm=nx*nx+ny*ny;
    H inv=vrsqrte_f16(norm);
    inv=inv*vrsqrts_f16(norm,inv*inv);
    inv=inv*vrsqrts_f16(norm,inv*inv);
    F x=FL(nx*inv),y=FL(ny*inv);
    F a=vfmaq_n_f32(x*V(m[4]),y,m[5]);
    F b=vfmaq_n_f32(y*V(m[7]),x,m[6]);
    int32x4_t r=vcvtq_s32_f32(FL(distance*HN(127)));
    uint32x4_t z=vreinterpretq_u32_s32(vmaxq_s32(vminq_s32(r,vdupq_n_s32(32767)),vdupq_n_s32(-32768)));
    return vorrq_u32(vandq_u32(z,vdupq_n_u32(65535)),vorrq_u32(
        vshlq_n_u32(zf_component(a),16),vshlq_n_u32(zf_component(b),24)));
}
ZC_INLINE uint32x4_t zf_sdf(F x,F y,const float *m,int rounded){
    F dx=vabsq_f32(x)-V(m[0]),dy=vabsq_f32(y)-V(m[1]);
    H dist,nx,ny;
    if(!rounded){
        H a=FP(dx),b=FP(dy);
        uint16x4_t xmajor=vcgt_f16(a,b);
        nx=vbsl_f16(xmajor,HN(1),HN(0));
        ny=vbsl_f16(xmajor,HN(0),HN(1));
        dist=vbsl_f16(vclt_f16(a,b),b,a);
    }else{
        float radius=__builtin_fabsf(m[10]);
        float outer=radius*1.5286649465560913f;
        float rim=__builtin_fmaf(radius*(-0.5286649465560913f),m[8]<m[9]?m[9]:m[8],outer);
        F u=dx+V(rim),v=dy+V(rim);
        H a=FP(u),b=FP(v);
        dist=vminnm_f16(vbsl_f16(vclt_f16(a,b),b,a),HN(0));
        F ux=vmaxnmq_f32(u,V(0)),uy=vmaxnmq_f32(v,V(0));
        F inv=zf_invnorm(ux,uy);
        H ox=FP(ux*inv),oy=FP(uy*inv);
        uint16x4_t valid=vcgt_f16(ox+oy,HN(0)),major=vmovn_u32(vcgtq_f32(u,v));
        nx=vbsl_f16(valid,ox,vbsl_f16(major,HN(1),HN(0)));
        ny=vbsl_f16(valid,oy,vbsl_f16(major,HN(0),HN(1)));
        F fx=vmaxnmq_f32((dx+V(outer))*V(1.f/outer),V(0));
        F fy=vmaxnmq_f32((dy+V(outer))*V(1.f/outer),V(0));
        F hi=vmaxq_f32(fx,fy),lo=vminq_f32(fx,fy);
        F t=vbslq_f32(vceqzq_f32(hi),hi,vminq_f32(lo/hi,V(1)));
        F s=vbslq_f32(vcltq_f32(fx,fy),V(1),V(-1));
        F mix=zf_clamp(-vfmsq_f32(s,t,s)+V(.5f),0,1);
        F len=vsqrtq_f32(fx*fx+fy*fy);
        F p=vfmaq_n_f32(V(-3.15600991249f),t,.926054f);
        p=vfmaq_f32(V(3.64122009277f),p,t);
        p=vfmaq_f32(V(-1.26803004742f),p,t);
        p=vfmaq_f32(V(-.26853099465f),p,t);
        p=vfmaq_f32(V(1),t*t*vminq_f32(len,V(1)),p);
        F curve=(len+V(1))+V(-1)/p;
        /* This offset is one ULP below the multiplier used in rim. */
        F ax=vmaxnmq_f32(vfmaq_n_f32(V(-.5286650061607361f),fx,1.52866494656f),V(0));
        F ay=vmaxnmq_f32(vfmaq_n_f32(V(-.5286650061607361f),fy,1.52866494656f),V(0));
        F edge=vfmaq_n_f32(V(.34583443403f)-curve,vsqrtq_f32(ax*ax+ay*ay),.65416556597f);
        F base=edge*V(m[8]);
        F blended=vfmaq_f32((curve-V(1))+base,-vfmsq_n_f32(base,edge,m[9]),mix);
        dist=dist+FP(V(outer)*FL(FP(blended)));
    }
    nx=vbsl_f16(vmovn_u32(vcgeq_f32(x,V(0))),nx,-nx);
    ny=vbsl_f16(vmovn_u32(vcgeq_f32(y,V(0))),ny,-ny);
    F yy=V(m[0])*y*V(1.f/m[1]);
    F radial=zf_invnorm(x,yy);
    H factor=HN((float16_t)m[3]);
    nx=vfma_f16(nx,FP(x*radial)-nx,factor);
    ny=vfma_f16(ny,FP(yy*radial)-ny,factor);
    return zf_pack(dist,nx,ny,m);
}
int zf_distance(const struct zf_mask *q,unsigned n,uint32_t *out,unsigned rounded){
    if(!q || !out || !n || n>2048 || rounded>1)return 0;
    const float *m=q->shape;
    if(!(m[1]>0) || (rounded && !(m[10]>0)))return 0;
    for(int k=0;k<(rounded?11:8);k++)
        if(k!=2 && !__builtin_isfinite(m[k]))return 0;
    float32x2_t p=vld1_f32(q->p),step=vld1_f32(q->step);
    for(unsigned i=0;i<n;i+=4){
        float32x2_t b=p+step,c=b+step,d=c+step;
        F l=vcombine_f32(p,b),r=vcombine_f32(c,d);
        F x=vuzp1q_f32(l,r),y=vuzp2q_f32(l,r);
        p=d+step;
        if(q->mode==5){
            x=zf_clamp(x,q->bounds[0],q->bounds[2]);
            y=zf_clamp(y,q->bounds[1],q->bounds[3]);
        }
        write4(out+i,n-i,zf_sdf(x,y,m,rounded));
    }
    return 1;
}
