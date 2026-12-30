/* Called under c41_gate. Select an exact subspan, never a predicted
 * pixel whose foreground or accumulator differs. */
static unsigned c54_fg,c54_bg,c54_both,c54_partial,c54_used,c54_cpu,c54_same,c54_changed;
static unsigned c54_count[4],c54_opened[4],c54_over[4],c54_other[4],c54_varied[4];
static void c54_op(const uint8_t *s,uintptr_t cache,size_t len,int opened){
    const uint8_t *ctx=(const uint8_t *)c40_ptr(s),*sw=(const uint8_t *)c40_ptr(ctx+16);
    unsigned short kind;memcpy(&kind,sw+0x90,2);
    unsigned k=c24_word(s+0x124)!=1?0:c24_word(s+16)==~0u?1:kind==3?2:3;
    ZB_ADD(c54_count[k]);if(opened)ZB_ADD(c54_opened[k]);
    uintptr_t delta=c40_ptr(s+0x128)-cache;
    if(cache && delta<len && delta==0x45b075c){ZB_ADD(c54_over[k]);return;}
    unsigned op=cache && delta<len && delta<0x10000000?(unsigned)delta:~0u;
    if(!op)op=~0u;
    unsigned empty=0;
    if(!__atomic_compare_exchange_n(&c54_other[k],&empty,op,0,__ATOMIC_RELAXED,__ATOMIC_RELAXED)
        && empty!=op)ZB_ADD(c54_varied[k]);
}
static int c54_match(uint32_t *d,const uint32_t *b,const uint32_t *f,unsigned n,
                     unsigned *lo,unsigned *hi,unsigned *i){
    unsigned l=*lo,h=*hi,len=h-l,base=*i;
    int df=memcmp(c23_src+base,f+l,len*4)!=0;
    int db=memcmp(c23_base+base,b+l,len*4)!=0;
    if(df || db){
        ZB_ADD(c41_diff);
        if(df && db)c54_both++;else if(df)c54_fg++;else c54_bg++;
        if(!c53_job)return 0;
        unsigned best=0,start=0,run=0,mixed=0;
        for(unsigned j=0;j<len;j++){
            if(c23_src[base+j]!=f[l+j] || c23_base[base+j]!=b[l+j]){
                c54_changed++;run=mixed=0;continue;
            }
            c54_same++;run++;
            unsigned a=f[l+j]>>24;
            if(a && a<255 && (b[l+j]>>24))mixed=1;
            if(mixed && run>best){best=run;start=j+1-run;}
        }
        if(best<32)return 0;
        *i+=start;*lo=l+=start;*hi=h=l+best;
    }
    if(l || h<n){
        if(!c53_job)return 0;
        if(l)zf_over((const uint8_t *)f,(const uint8_t *)b,(uint8_t *)d,l);
        if(h<n)zf_over((const uint8_t *)(f+h),(const uint8_t *)(b+h),(uint8_t *)(d+h),n-h);
        c54_partial++;c54_used+=h-l;c54_cpu+=n-(h-l);
    }
    return 1;
}
static void c54_dump(void){
    say("manet-z54: fg=%u bg=%u both=%u same=%u changed=%u partial=%u used=%u cpu=%u\n",
        c54_fg,c54_bg,c54_both,c54_same,c54_changed,c54_partial,c54_used,c54_cpu);
    for(unsigned k=0;k<4;k++)
        say("manet-z54: class=%u count=%u opened=%u over=%u otherOffset=%u varied=%u\n",
            k,c54_count[k],c54_opened[k],c54_over[k],c54_other[k],c54_varied[k]);
}
