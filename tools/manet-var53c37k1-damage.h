/* A 46-pixel source block maps to 80 output columns. Compare exactly, then
 * include one extra block at both ends for horizontal bilinear neighbours. */
struct SpanK { uint16_t lo,hi; };
/* Normal RAM only. All source blocks are 184 bytes; constant-size loads
 * avoid byte-at-a-time kernel memcmp, without touching SIMD state. */
static inline uint64_t wordK(const uint8_t *p)
{
    uint64_t x;
    __builtin_memcpy(&x,p,8);
    return x;
}
static inline bool equalK(const uint8_t *a,const uint8_t *b,unsigned n)
{
    if(((uintptr_t)a|(uintptr_t)b)&7)return !memcmp(a,b,n);
    while(n>=32){
        uint64_t diff=(wordK(a)^wordK(b))|(wordK(a+8)^wordK(b+8))|
                      (wordK(a+16)^wordK(b+16))|(wordK(a+24)^wordK(b+24));
        if(diff)return false;
        n-=32;a+=32;b+=32;
    }
    while(n>=8){
        if(wordK(a)!=wordK(b))return false;
        n-=8;a+=8;b+=8;
    }
    return !n || !memcmp(a,b,n);
}
static unsigned snapshotK(uint8_t *saved,const uint8_t *src,unsigned stride,SpanK *bounds,bool reuse)
{
    unsigned pixels=0;
    for(unsigned y=0;y<1792;y++){
        uint8_t *dst=saved+y*3312;
        const uint8_t *line=src+(size_t)y*stride;
        unsigned l=0,h=18;
        if(reuse){
            if(equalK(line,dst,3312)){bounds[y]={1440,0};continue;}
            while(l<h && equalK(line+l*184,dst+l*184,184))l++;
            while(h>l && equalK(line+(h-1)*184,dst+(h-1)*184,184))h--;
        }
        if(l<h)memcpy(dst+l*184,line+l*184,(h-l)*184);
        bounds[y]={(uint16_t)((l?l-1:0)*80),(uint16_t)((h<18?h+1:18)*80)};
    }
    /* Resolve both vertical neighbours using the original 8-bit sampling. */
    for(unsigned y=0;y<3200;y++){
        unsigned at=(unsigned)sample_at(y,1792,3200);
        SpanK a=bounds[at>>8],b=bounds[(at>>8)+((at&255)!=0)];
        if(b.lo<a.lo)a.lo=b.lo;
        if(b.hi>a.hi)a.hi=b.hi;
        if(a.hi<=a.lo)a={0,0};
        bounds[1792+y]=a;
        pixels+=a.hi-a.lo;
    }
    return pixels;
}
