/* 24B119 sample_texture. Keep the render state and the 16 dispatch slots
 * private to this synchronous draw. Never edit the shared sampler table. */
typedef void (*c46_fn)(const uint8_t *,unsigned,uint32_t *,unsigned);
struct c46_draw {
    _Alignas(16) uint8_t state[320];
    c46_fn slots[16],original[4];
};
static unsigned c46_tables,c46_calls,c46_direct,c46_same,c46_pixels,c46_modes[4],c46_mode,c46_blend;
static void c46_nearest(const uint8_t *sd,unsigned n,uint32_t *d,unsigned flags){
    const uint8_t *info=(const uint8_t *)c40_ptr(sd);
    const struct c46_draw *draw=(const struct c46_draw *)(c40_ptr(info+48)-__builtin_offsetof(struct c46_draw,slots));
    unsigned k=flags&3;
    ZB_ADD(c46_calls);ZB_ADD(c46_modes[k]);
    if(!n || n>828 || !d || !ZB_GET(c41_on) || !zb_lock(&c41_gate))goto fallback;
    uintptr_t off=(uintptr_t)d-c41_base;
    if(!ZB_GET(c41_on) || off>=3328*1792 || (off&3) || off%3328+n*4>3312)goto unlock;
    ZB_ADD(c46_direct);
    unsigned x=off%3328/4,y=off/3328;
    if(c40_ptr(info)!=c44_source || c40_ptr(info+16)!=c44_stride ||
       c24_word(info+32)!=(828u<<16)-1 || c24_word(info+36)!=(1792u<<16)-1)goto unlock;
    /* With linear 16.16 steps the two endpoint errors bound every texel. */
    int64_t u=c24_word(sd+52),v=c24_word(sd+60);
    int64_t du=(int32_t)c24_word(sd+56),dv=(k&1)?(int32_t)c24_word(sd+64):0;
    if(u>>16!=x || v>>16!=y || (u+du*(n-1))>>16!=x+n-1 ||
       (v+dv*(n-1))>>16!=y)goto unlock;
    ZB_ADD(c46_same);
    const uint32_t *result=c23_dst+off/4;
    if(memcmp(result,(const void *)(c44_source+y*c44_stride+4*x),4*n))goto unlock;
    memcpy(d,result,n*4);
    c44_mark(off,n);
    __atomic_fetch_add(&c46_pixels,n,__ATOMIC_RELAXED);
    __atomic_fetch_add(&c41_pixels,n,__ATOMIC_RELAXED);
    ZB_SET(c41_gate,0);return;
unlock:
    ZB_SET(c41_gate,0);
fallback:
    draw->original[k](sd,n,d,flags);
}
static const uint8_t *c46_prepare(struct c46_draw *draw,const uint8_t *state,uintptr_t cache){
    const uint8_t *ctx=(const uint8_t *)c40_ptr(state);
    const uint8_t *sw=(const uint8_t *)c40_ptr(ctx+16);
    c46_mode=sw[16];c46_blend=state[0x138];
    if((state[72]&~8u) || (state[73]&~8u))return state;
    const c46_fn *table=(const c46_fn *)c40_ptr(state+56);
    if(!table)return state;
    static const unsigned offsets[]={0x459b3b0,0x459b3f0,0x459b438,0x459b498};
    for(unsigned i=0;i<4;i++)if((uintptr_t)table[i]!=cache+offsets[i])return state;
    memcpy(draw->state,state,0x139);
    memcpy(draw->slots,table,sizeof(draw->slots));
    for(unsigned i=0;i<4;i++){
        draw->original[i]=table[i];
        draw->slots[i]=c46_nearest;
    }
    uintptr_t local=(uintptr_t)draw->slots;
    memcpy(draw->state+56,&local,8);
    ZB_ADD(c46_tables);
    return draw->state;
}
