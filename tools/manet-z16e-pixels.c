/* Fixed-point row sampling for the software CA producer. No device I/O.
 * The reference rounds each vertical lerp before doing the horizontal one.
 * Use the same signed Q15 multiply with Q8 weights, even on descending edges. */
#include <stdint.h>
#include <stdbool.h>
#include <arm_neon.h>

#define ZC_INLINE static inline __attribute__((always_inline))
ZC_INLINE uint32_t word(const uint8_t *p) {
    uint32_t a; __builtin_memcpy(&a,p,4); return a;
}
ZC_INLINE const uint8_t *plane(const uint8_t *p) {
    const uint8_t *a; __builtin_memcpy(&a,p,8); return a;
}
ZC_INLINE float scalar(const uint8_t *p) {
    float a; __builtin_memcpy(&a,p,4); return a;
}
ZC_INLINE bool apart(const void *a,uint64_t n,const void *b,uint64_t m) {
    uintptr_t x=(uintptr_t)a,y=(uintptr_t)b;
    return x<=y ? y-x>=n : x-y>=m;
}

ZC_INLINE uint8x8_t lerp8(uint8x8_t a,uint8x8_t b,int16x8_t w) {
    int16x8_t diff=vreinterpretq_s16_u16(vsubl_u8(b,a));
    return vmovn_u16(vaddw_u8(vreinterpretq_u16_s16(vqrdmulhq_s16(diff,w)),a));
}
ZC_INLINE uint8x16_t lerp16(uint8x16_t a,uint8x16_t b,int16x8_t w) {
    return vcombine_u8(lerp8(vget_low_u8(a),vget_low_u8(b),w),
                       lerp8(vget_high_u8(a),vget_high_u8(b),w));
}
ZC_INLINE int32x4_t fixed(int32x4_t x,int32_t limit) {
    /* Clamp *before* subtracting the half pixel. At the last texel both
     * taps are the same, so its fraction is immaterial. */
    x=vminq_s32(vmaxq_s32(x,vdupq_n_s32(32768)),vdupq_n_s32(limit+32768));
    return vsubq_s32(x,vdupq_n_s32(32768));
}
ZC_INLINE int32x4_t projected(int32x4_t x,float32x4_t inv,unsigned mode,float lo,float hi) {
    int32x4_t p=vcvtq_s32_f32(vmulq_f32(vcvtq_f32_s32(x),inv));
    if(mode==5){
        float32x4_t a=vcvtq_f32_s32(p);
        p=vcvtq_s32_f32(vmaxq_f32(vdupq_n_f32(lo),vminq_f32(a,vdupq_n_f32(hi))));
    }
    return p;
}
ZC_INLINE int32x4_t project(int32x4_t x,float inv,unsigned mode,float lo,float hi) {
    return projected(x,vdupq_n_f32(inv),mode,lo,hi);
}
ZC_INLINE int32x4_t repeat(int32x4_t p,float scale,float factor,float start,unsigned size) {
    float32x4_t t=vmulq_n_f32(vcvtq_f32_s32(p),scale*0x1p-16f);
    t=vminnmq_f32(vsubq_f32(t,vrndmq_f32(t)),vdupq_n_f32(0x1.fffffep-1f));
    t=vfmaq_n_f32(vdupq_n_f32(start),t,factor);
    return vcvtq_s32_f32(vmulq_n_f32(t,(float)(size<<16)));
}
ZC_INLINE uint8x16_t color4(const uint8_t *r0,const uint8_t *r1,int32x4_t x,
                           int16x8_t wy,unsigned width) {
    uint32x4_t ix=vshrq_n_u32(vreinterpretq_u32_s32(x),16);
    unsigned first=vgetq_lane_u32(ix,0);
    unsigned base=first<width-8 ? first : width-8;
    uint32x4_t j=vsubq_u32(ix,vdupq_n_u32(base));
    uint32x4_t k=vminq_u32(vaddq_u32(j,vdupq_n_u32(1)),vdupq_n_u32(width-1-base));
    uint32x4_t ofs=vdupq_n_u32(0x03020100u);
    uint8x16_t a=vreinterpretq_u8_u32(vmlaq_n_u32(ofs,j,0x04040404u));
    uint8x16_t b=vreinterpretq_u8_u32(vmlaq_n_u32(ofs,k,0x04040404u));
    uint8x16x2_t top=vld1q_u8_x2(r0+4*base);
    if(vgetq_lane_s16(wy,0)){
        uint8x16x2_t bot=vld1q_u8_x2(r1+4*base);
        top.val[0]=lerp16(top.val[0],bot.val[0],wy);
        top.val[1]=lerp16(top.val[1],bot.val[1],wy);
    }
    uint8x16_t left=vqtbl2q_u8(top,a),right=vqtbl2q_u8(top,b);
    int16x4_t t=vreinterpret_s16_u16(vand_u16(vshrn_n_u32(vreinterpretq_u32_s32(x),1),
                                               vdup_n_u16(0x7f80)));
    int16x8_t w=vcombine_s16(vzip1_s16(t,t),vzip2_s16(t,t));
    return vcombine_u8(lerp8(vget_low_u8(left),vget_low_u8(right),vzip1q_s16(w,w)),
                       lerp8(vget_high_u8(left),vget_high_u8(right),vzip2q_s16(w,w)));
}
ZC_INLINE uint8x8_t mask8(const uint8_t *r0,const uint8_t *r1,int32x4_t x,int32x4_t y,
                          int16x8_t wy,unsigned width) {
    unsigned first=(unsigned)vgetq_lane_s32(x,0)>>16;
    unsigned base=first<width-16 ? first : width-16;
    uint16x8_t ix=vcombine_u16(vshrn_n_u32(vreinterpretq_u32_s32(x),16),
                              vshrn_n_u32(vreinterpretq_u32_s32(y),16));
    uint16x8_t j=vsubq_u16(ix,vdupq_n_u16(base));
    uint16x8_t k=vminq_u16(vaddq_u16(j,vdupq_n_u16(1)),vdupq_n_u16(width-1-base));
    uint8x16_t t=vld1q_u8(r0+base);
    if(vgetq_lane_s16(wy,0))t=lerp16(t,vld1q_u8(r1+base),wy);
    uint16x8_t raw=vcombine_u16(vmovn_u32(vreinterpretq_u32_s32(x)),
                               vmovn_u32(vreinterpretq_u32_s32(y)));
    int16x8_t wx=vreinterpretq_s16_u16(vandq_u16(vshrq_n_u16(raw,1),vdupq_n_u16(0x7f80)));
    return lerp8(vqtbl1_u8(t,vmovn_u16(j)),vqtbl1_u8(t,vmovn_u16(k)),wx);
}
/* No speculative access to a partial vector, even on in-place transforms.
 * The last one to three *words* can directly border an unmapped page. */
ZC_INLINE uint32x4_t read4(const uint32_t *p,unsigned left) {
    if(left>=4)return vld1q_u32(p);
    uint32x4_t q=vdupq_n_u32(p[0]);
    if(left>=2)q=vsetq_lane_u32(p[1],q,1);
    if(left>=3)q=vsetq_lane_u32(p[2],q,2);
    return q;
}
ZC_INLINE void write4(uint32_t *p,unsigned left,uint32x4_t q) {
    if(left>=4){vst1q_u32(p,q);return;}
    p[0]=vgetq_lane_u32(q,0);
    if(left>=2)p[1]=vgetq_lane_u32(q,1);
    if(left>=3)p[2]=vgetq_lane_u32(q,2);
}
ZC_INLINE void writemask(uint32_t *p,unsigned left,uint8x8_t v) {
    if(left>=8){
        uint8x8x4_t rgba={{v,v,v,v}};
        vst4_u8((uint8_t *)p,rgba);
    } else {
        uint16x8_t q=vmovl_u8(v);
        write4(p,left,vmulq_n_u32(vmovl_u16(vget_low_u16(q)),0x01010101u));
        if(left>4)write4(p+4,left-4,vmulq_n_u32(vmovl_u16(vget_high_u16(q)),0x01010101u));
    }
}
/* Four colors from successive two-tap neighborhoods with changing Y.
 * This also covers narrow or reflected textures. */
ZC_INLINE uint8x8_t pair(const uint8_t *r,unsigned x,unsigned width) {
    const uint8_t *p=r+4*x;
    return x+1<width ? vld1_u8(p) : vreinterpret_u8_u32(vdup_n_u32(word(p)));
}
ZC_INLINE uint32_t bilinear(const uint8_t *src,unsigned pitch,unsigned width,unsigned height,
                           unsigned x,unsigned y) {
    unsigned v=y>>16;
    const uint8_t *r=src+(uint64_t)pitch*v;
    uint8x8_t t=pair(r,x>>16,width);
    if(v+1<height && (y&0xff00)) t=lerp8(t,pair(r+pitch,x>>16,width),vdupq_n_s16((y>>1)&0x7f80));
    uint8x8_t c=lerp8(t,vext_u8(t,t,4),vdupq_n_s16((x>>1)&0x7f80));
    return vget_lane_u32(vreinterpret_u32_u8(c),0);
}

/* Direct, potentially fractional, one-texel steps. The two vertical lerps
 * must still precede the horizontal one. Only complete footprints enter. */
ZC_INLINE uint8x16_t vertical(const uint8_t *a,const uint8_t *b,int16x8_t wy) {
    uint8x16_t top=vld1q_u8(a);
    return vgetq_lane_s16(wy,0)?lerp16(top,vld1q_u8(b),wy):top;
}
ZC_INLINE unsigned mix8(unsigned a,unsigned b,unsigned w) {
    return (a*(256-w)+b*w+128)>>8;
}
/* 0 = projected BGRA, 1/2 = inner/edge BGRA, 3/4 = inner/edge A8.
 * Positive values identify the selected kernel. All rejection paths precede
 * any output. Codes: length, layout, mode, weight, step, border, parameters. */
int zd_pixels(const uint8_t *sd,unsigned n,uint32_t *dst,unsigned variant) {
    /* Mode 5 can emit a complete display scanline. Keep the projected
     * phase, signed endpoints and iterative W update across the full row.
     * The vector loops already restrict the final store to the true tail. */
    if (!n || n>2048 || (n>256 && (variant || !sd || sd[48]!=5)))return -1;
    if (!sd || !dst || variant>4)return -7;
    const uint8_t *info=plane(sd);
    if (!info)return -2;
    const uint8_t *src=plane(info);
    uint64_t stride;
    __builtin_memcpy(&stride,info+16,8);
    unsigned lx=word(info+32),ly=word(info+36);
    unsigned width=(lx>>16)+1,height=(ly>>16)+1;
    bool mask=variant>=3,proj=variant==0;
    if(!src || width>8192 || height>8192 || stride<width*(mask?1:4) ||
       stride>65536 || !apart(src,stride*height,dst,4*n))return -2;
    /* A fractional upper clamp may only refer to the actual last texel.
     * Above its center BOTH taps select that texel, and the weight drops out. */
    if(((lx&ly&65535)!=65535) &&
       (word(info+24)!=width || word(info+28)!=height))return -6;
    int32_t x0=word(sd+52),step=word(sd+56),y0=word(sd+60);
    int32_t dy=proj?(int32_t)word(sd+64):0;
    int64_t last=(int64_t)x0+(int64_t)(n-1)*step;
    int64_t last_y=(int64_t)y0+(int64_t)(n-1)*dy;
    if(last>INT32_MAX || last<INT32_MIN || last_y>INT32_MAX || last_y<INT32_MIN)return -5;
    int32_t wmax=(width-1)<<16,hmax=(height-1)<<16;
    if(variant==1 || variant==3) {
        if(x0<32768 || last<32768 || x0>=wmax+32768 || last>=wmax+32768 ||
           y0<32768 || y0>=hmax+32768) return -6;
    }
    float inv=1.f,xmin=0,xmax=0,ymin=0,ymax=0,w=1.f,dw=0.f;
    unsigned mode=0;
    if(proj) {
        const uint8_t *v=plane(sd+16),*delta=plane(sd+24);
        mode=sd[48];
        if(!v || !delta)return -2;
        if(mode==2 || mode>5)return -3;
        w=scalar(v+12);dw=scalar(delta+12);
        if(!(w>=0.0001f && w<=10000.f && __builtin_fabsf(dw)*n<=0.95f*w))return -4;
        inv=1.f/w;
        if((mode==1 || mode==3) && (word(info+24)!=width || word(info+28)!=height ||
           !__builtin_isfinite(scalar(info+40)) || !__builtin_isfinite(scalar(info+44))))return -7;
        if(mode==3 && (!__builtin_isfinite(scalar(sd+84)) || !__builtin_isfinite(scalar(sd+88)) ||
           !__builtin_isfinite(scalar(sd+92)) || !__builtin_isfinite(scalar(sd+96))))return -7;
        if(mode==5){
            xmin=scalar(sd+84)*(float)lx; ymin=scalar(sd+88)*(float)ly;
            xmax=scalar(sd+92)*(float)lx; ymax=scalar(sd+96)*(float)ly;
            if(!__builtin_isfinite(xmin) || !__builtin_isfinite(xmax) ||
               !__builtin_isfinite(ymin) || !__builtin_isfinite(ymax))return -7;
        }
    }
    uint32x4_t lanes={0,1,2,3};
    uint32x4_t u=vmlaq_n_u32(vdupq_n_u32(x0),lanes,(unsigned)step);
    uint32x4_t v=vmlaq_n_u32(vdupq_n_u32(y0),lanes,(unsigned)dy);
    uint32x4_t du=vdupq_n_u32(4u*(unsigned)step);
    /* Strictly below two texels per output so the complete neighborhood
     * fits the table, including coordinate rounding on large textures. */
    if(!dy && !dw && mode!=1 && mode!=3) {
        int32x4_t y=vdupq_n_s32(y0);
        if(proj)y=project(y,inv,mode,ymin,ymax);
        unsigned t=(unsigned)vgetq_lane_s32(fixed(y,hmax),0);
        const uint8_t *r0=src+(t>>16)*stride, *r1=r0+((t>>16)+1<height?stride:0);
        int16x8_t wy=vdupq_n_s16((t>>1)&0x7f80);
        bool table=step>=0 && (float)step*inv<=1.96f*65536.f && width>=(mask?16:8);
        if(mask && !table) {
            /* Reflections, narrow masks, downscaling. Only fetch valid taps. */
            unsigned weight=(t>>8)&255;
            for(unsigned i=0;i<n;++i){
                int32_t p=(int32_t)((unsigned)x0+i*(unsigned)step);
                unsigned x=p<=32768?0:(p>=wmax+32768?wmax:p-32768);
                unsigned j=x>>16,k=j+1<width?j+1:j;
                unsigned a=mix8(r0[j],r1[j],weight),b=mix8(r0[k],r1[k],weight);
                dst[i]=mix8(a,b,(x>>8)&255)*0x01010101u;
            }
            return 2;
        }
        if(mask){
            for(unsigned i=0;i<n;i+=8) {
                int32x4_t a=fixed(vreinterpretq_s32_u32(u),wmax);
                u=vaddq_u32(u,du);
                int32x4_t b=fixed(vreinterpretq_s32_u32(u),wmax);
                u=vaddq_u32(u,du);
                writemask(dst+i,n-i,mask8(r0,r1,a,b,wy,width));
            }
            return 2;
        }
        if(table) {
            unsigned i=0;
            /* The direct path requires exact float coordinates through
             * projection, even for large textures, and no horizontal clamp. */
            if(step==65536 && x0>=32768 && last<wmax+32768 &&
               (!proj || (inv==1.f && (!(x0&63) || last<=16777216) &&
                 (mode!=5 || ((float)x0>=xmin && (float)last<=xmax))))) {
                unsigned x=x0-32768;
                int16x8_t wx=vdupq_n_s16((x>>1)&0x7f80);
                for(;i+4<=n;i+=4) {
                    unsigned off=4*((x>>16)+i);
                    uint8x16_t q=vertical(r0+off,r1+off,wy);
                    if(x&0xff00)q=lerp16(q,vertical(r0+off+4,r1+off+4,wy),wx);
                    vst1q_u8((uint8_t *)(dst+i),q);
                }
                u=vaddq_u32(u,vdupq_n_u32(i<<16));
            }
            for(;i<n;i+=4) {
                int32x4_t a=vreinterpretq_s32_u32(u);
                if(proj)a=project(a,inv,mode,xmin,xmax);
                u=vaddq_u32(u,du);
                write4(dst+i,n-i,vreinterpretq_u32_u8(color4(r0,r1,fixed(a,wmax),wy,width)));
            }
            return 1;
        }
    }
    uint32x4_t dv=vdupq_n_u32(4u*(unsigned)dy);
    for(unsigned i=0;i<n;i+=4){
        int32x4_t a=vreinterpretq_s32_u32(u),b=vreinterpretq_s32_u32(v);
        if(proj){
            float32x4_t inv4=vdupq_n_f32(inv);
            if(dw){
                float w1=w+dw,w2=w1+dw,w3=w2+dw;
                inv4=vdivq_f32(vdupq_n_f32(1.f),(float32x4_t){w,w1,w2,w3});
                w=w3+dw;
            }
            a=projected(a,inv4,mode,xmin,xmax);b=projected(b,inv4,mode,ymin,ymax);
            if(mode==1){
                /* Radial ramp. Preserve 24B119's single estimate and floor.
                 * Refining rsqrt changes the selected texels at transitions. */
                float32x4_t x=vmulq_n_f32(vcvtq_f32_s32(a),scalar(info+40));
                float32x4_t y=vmulq_n_f32(vcvtq_f32_s32(b),scalar(info+44));
                float32x4_t r=vaddq_f32(vmulq_f32(x,x),vmulq_f32(y,y));
                float32x4_t invr=vrsqrteq_f32(vmaxnmq_f32(r,vdupq_n_f32(1.e-5f)));
                a=vcvtq_s32_f32(vmulq_n_f32(vmulq_f32(r,invr),(float)width));
                b=vdupq_n_s32(height>>1);
            }else if(mode==3){
                a=repeat(a,scalar(info+40),scalar(sd+84),scalar(sd+92),width);
                b=repeat(b,scalar(info+44),scalar(sd+88),scalar(sd+96),height);
            }
        }
        int32x4_t x=fixed(a,wmax),y=fixed(b,hmax);
        uint32x4_t pix;
#define ZC_PX(j) bilinear(src,(unsigned)stride,width,height,vgetq_lane_s32(x,j),vgetq_lane_s32(y,j))
        pix=(uint32x4_t){ZC_PX(0),ZC_PX(1),ZC_PX(2),ZC_PX(3)};
#undef ZC_PX
        write4(dst+i,n-i,pix);
        u=vaddq_u32(u,du);v=vaddq_u32(v,dv);
    }
    return 3;
}
int zc_pixels(const uint8_t *sd,unsigned n,uint32_t *dst,unsigned variant) {
    int status=zd_pixels(sd,n,dst,variant);
    return status>0 ? status : 0;
}

ZC_INLINE float32x4_t channel(uint32x4_t p) {
    return vcvtq_f32_u32(vandq_u32(p,vdupq_n_u32(255)));
}
ZC_INLINE uint32x4_t pack(float32x4_t v) {
    v=vminq_f32(vmaxq_f32(v,vdupq_n_f32(0)),vdupq_n_f32(1));
    return vcvtq_u32_f32(vfmaq_n_f32(vdupq_n_f32(0.5f),v,255.0f));
}
/* Column-major color transform. Keep the scalar accumulation order, FMA
 * and alpha handling, including zero-alpha and out-of-gamut channels. */
int zc_matrix(uint32_t *out,const uint32_t *in,unsigned long count,const float *m) {
    if(!out || !in || !m || !count || count>256 ||
       (out!=in && !apart(in,count*4,out,count*4)) || !apart(m,80,out,count*4))return 0;
    for (unsigned j=0;j<20;j++)if(!(m[j]>=-1024.f && m[j]<=1024.f))return 0;
    for(unsigned i=0;i<count;i+=4){
        uint32x4_t p=read4(in+i,count-i),q=vshrq_n_u32(p,24);
        uint32x4_t clear=vceqzq_u32(q);
        float32x4_t a=vcvtq_f32_u32(q);
        float32x4_t inv=vdivq_f32(vdupq_n_f32(1),vmaxq_f32(a,vdupq_n_f32(1)));
        float32x4_t r=vmulq_f32(channel(vshrq_n_u32(p,16)),inv);
        float32x4_t g=vmulq_f32(channel(vshrq_n_u32(p,8)),inv);
        float32x4_t b=vmulq_f32(channel(p),inv);
        a=vmulq_n_f32(a,1.0f/255.0f);
        float32x4_t c[4];
#pragma clang loop unroll(full)
        for(unsigned j=0;j<4;j++){
            float32x4_t x=vfmaq_n_f32(vdupq_n_f32(m[16+j]),r,m[j]);
            x=vfmaq_n_f32(x,g,m[4+j]);
            x=vfmaq_n_f32(x,b,m[8+j]);
            c[j]=vfmaq_n_f32(x,a,m[12+j]);
        }
        uint32x4_t result=vshlq_n_u32(pack(c[3]),24);
        result=vorrq_u32(result,vshlq_n_u32(pack(vmulq_f32(c[0],c[3])),16));
        result=vorrq_u32(result,vshlq_n_u32(pack(vmulq_f32(c[1],c[3])),8));
        result=vorrq_u32(result,pack(vmulq_f32(c[2],c[3])));
        write4(out+i,count-i,vbicq_u32(result,clear));
    }
    return 1;
}
