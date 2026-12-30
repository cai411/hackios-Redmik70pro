/* Unit-step BGRA filtering. Each tap is used by both adjacent outputs.
 * No source addresses or decoded data survive a draw. */
#include <arm_neon.h>
static inline uint8x16_t c62_mix(uint8x16_t a,uint8x16_t b,unsigned f){
    uint8x16_t u=vdupq_n_u8(256-f),v=vdupq_n_u8(f);
    uint16x8_t x=vmull_u8(vget_low_u8(a),vget_low_u8(u));
    uint16x8_t y=vmull_high_u8(a,u);
    x=vmlal_u8(x,vget_low_u8(b),vget_low_u8(v));
    y=vmlal_high_u8(y,b,v);
    return vrshrn_high_n_u16(vrshrn_n_u16(x,8),y,8);
}
static inline uint8x16_t c62_read(const uint8_t *p,uintptr_t pitch,unsigned fy){
    uint8x16_t a=vld1q_u8(p);
    return fy?c62_mix(a,vld1q_u8(p+pitch),fy):a;
}
/* The final vector can overlap an earlier store. Input and output ranges
 * must be disjoint. Select a fresh final window for a non-vector tail. */
static __attribute__((used,noinline)) unsigned c62_filter(const uint8_t *sd,unsigned n,
                                                    uint32_t *dst,unsigned k){
    if(!sd || !dst || n<32 || n>828 || k>2 || (k && n>256) ||
       c24_word(sd+56)!=65536)return 0;
    const uint8_t *info=(const uint8_t *)c40_ptr(sd);
    if(!info)return 0;
    uintptr_t src=c40_ptr(info),pitch=c40_ptr(info+16),out=(uintptr_t)dst;
    unsigned lx=c24_word(info+32),ly=c24_word(info+36);
    unsigned w=(lx>>16)+1,h=(ly>>16)+1;
    if(!src || w>8192 || h>8192 || pitch<4*w || pitch>65536 ||
       src>UINTPTR_MAX-pitch*h || out>UINTPTR_MAX-4*n ||
       (out<src+pitch*h && src<out+4*n) ||
       (((lx&ly)&65535)!=65535 && (c24_word(info+24)!=w || c24_word(info+28)!=h)))return 0;
    unsigned u=c24_word(sd+52),v=c24_word(sd+60);
    if(u<32768 || v<32768 || u>=w*65536u || v>=h*65536u)return 0;
    unsigned last=u+(n-1)*65536u;
    if(!k){
        if((sd[48]!=5 && (sd[48] || n>256)) || c24_word(sd+64))return 0;
        const uint8_t *p=(const uint8_t *)c40_ptr(sd+16),*q=(const uint8_t *)c40_ptr(sd+24);
        if(!p || !q || c24_word(p+12)!=0x3f800000 || (c24_word(q+12)&0x7fffffff))return 0;
        /* Coordinates below 2^29 are exactly representable at 64-unit spacing. */
        if(((u|v)&63) && (last>16777216 || v>16777216))return 0;
        if(sd[48]==5){
            float b[4];memcpy(b,sd+84,sizeof(b));
            for(unsigned j=0;j<4;j++){
                b[j]*=(float)((j&1)?ly:lx);
                if(!__builtin_isfinite(b[j]))return 0;
            }
            if(!((float)u>=b[0] && (float)last<=b[2] && (float)v>=b[1] && (float)v<=b[3]))return 0;
        }
    }
    if(k==1 && (last>=(w-1)*65536u+32768 || v>=(h-1)*65536u+32768))return 0;
    u-=32768;v-=32768;
    unsigned x=u>>16,y=v>>16,fx=(u>>8)&255,fy=(v>>8)&255;
    if(x+n+!!fx>w || y+!!fy>=h)return 0;
    const uint8_t *p=(const uint8_t *)(src+pitch*y+4*x);
    uint8_t *d=(uint8_t *)dst;
    uint8x16_t a=c62_read(p,pitch,fy);
    unsigned i=0;
    for(;i+8<=n;i+=4){
        uint8x16_t next=c62_read(p+4*i+16,pitch,fy);
        vst1q_u8(d+4*i,fx?c62_mix(a,vextq_u8(a,next,4),fx):a);
        a=next;
    }
    if(fx)a=c62_mix(a,c62_read(p+4*i+4,pitch,fy),fx);
    vst1q_u8(d+4*i,a);
    if(i+4<n){
        i=n-4;
        a=c62_read(p+4*i,pitch,fy);
        if(fx)a=c62_mix(a,c62_read(p+4*i+4,pitch,fy),fx);
        vst1q_u8(d+4*i,a);
    }
    return 1+!!fx+2*!!fy;
}
static unsigned c62_checks,c62_bad,c62_used[4],c62_pixels;
static int c62_sample(const uint8_t *sd,unsigned n,uint32_t *d,unsigned k,int audit){
    if(k<=2 && n>=32 && ZB_GET(zc_group)==2 && !ZB_GET(c62_bad) &&
       (audit || ZB_GET(c62_checks)>=32)){
        unsigned path=c62_filter(sd,n,d,k);
        if(path){
            if(audit)ZB_ADD(c62_checks);
            else{
                ZB_ADD(c62_used[path-1]);
                __atomic_fetch_add(&c62_pixels,n,__ATOMIC_RELAXED);
            }
            return 1;
        }
    }
    return zd_pixels(sd,n,d,k);
}
