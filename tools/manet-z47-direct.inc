/* Nearest-neighbour, one contiguous source line. No GPU submission,
 * snapshots or output replay. Preserve the reference for every other case. */
static unsigned c47_rows,c47_pixels,c47_full,c47_plain,c47_blend;
static int c47_copy(const uint8_t *info,const uint8_t *sd,unsigned k,unsigned n,uint32_t *d){
    if(!n || n>828 || !d || k>3)return 0;
    unsigned w=c24_word(info+24),h=c24_word(info+28);
    uintptr_t source=c40_ptr(info),pitch=c40_ptr(info+16);
    if(!source || (source&3) || !w || w>828 || !h || h>1792 || pitch<w*4 ||
       pitch>65536 || (pitch&3) || source+pitch*h<source ||
       c24_word(info+32)!=(w<<16)-1 || c24_word(info+36)!=(h<<16)-1)return 0;
    unsigned x=c24_word(sd+52)>>16,y=c24_word(sd+60)>>16;
    if(x+n>w || y>=h || c24_word(sd+56)!=65536 || ((k&1) && c24_word(sd+64)))return 0;
    const uint32_t *p=(const uint32_t *)(source+y*pitch+x*4);
    if(d==p || zb_partial(p,d,n*4))return 0;
    memcpy(d,p,n*4);
    ZB_ADD(c47_rows);__atomic_fetch_add(&c47_pixels,n,__ATOMIC_RELAXED);
    if(n==828 && h==1792)ZB_ADD(c47_full);
    return 1;
}
static int c47_plain_draw(const uint8_t *state){
    if(state[0x138] || c24_word(state+0x124)!=1 || c24_word(state+16)!=1)return 0;
    const uint8_t *ctx=(const uint8_t *)c40_ptr(state);
    const uint8_t *sw=ctx?(const uint8_t *)c40_ptr(ctx+16):NULL;
    unsigned short kind=0;
    if(!sw || sw[16]!=1 || c40_ptr(sw+0x28))return 0;
    memcpy(&kind,sw+0x90,2);
    if(kind!=3)return 0;
    const uint8_t *p=(const uint8_t *)c40_ptr(sw+0xb0);
    uintptr_t stride=c40_ptr(state+24);
    unsigned w=c24_word(state+32),h=c24_word(state+36);
    return p && w && w<=828 && h && h<=1792 && stride>=w*4 && stride<=65536 &&
        (c24_word(p+0x64)&15)==15 && c40_ptr(p+0xa8)==c40_ptr(state+8) &&
        c40_ptr(p+0xa0)==stride && c24_word(p+0x40)==w && c24_word(p+0x44)==h &&
        c40_ptr(p+0xb8)>=stride*(h-1)+w*4;
}
