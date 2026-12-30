/* A 46-pixel source block maps to 80 output columns. Compare exactly, then
 * include one extra block at both ends for horizontal bilinear neighbours. */
struct SpanK { uint16_t lo,hi; };
static unsigned snapshotK(uint8_t *saved,const uint8_t *src,unsigned stride,SpanK *bounds,bool reuse)
{
    unsigned pixels=0;
    for(unsigned y=0;y<1792;y++){
        uint8_t *dst=saved+y*3312;
        const uint8_t *line=src+(size_t)y*stride;
        unsigned l=0,h=18;
        if(reuse){
            if(!memcmp(line,dst,3312)){bounds[y]={1440,0};continue;}
            while(l<h && !memcmp(line+l*184,dst+l*184,184))l++;
            while(h>l && !memcmp(line+(h-1)*184,dst+(h-1)*184,184))h--;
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
