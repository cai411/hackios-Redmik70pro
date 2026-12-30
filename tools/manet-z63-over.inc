/* Only after live plane consumption and the variable-width CA23 cache
 * have declined the row. Keep ambiguous and desktop-sized targets on
 * the old path, including lookup and surface serial validation. */
static unsigned c63_rows,c63_audits,c63_bad,c63_pixels,c63_exact256;
static _Thread_local unsigned c63_calls;
static __attribute__((noinline)) void c63_check(uint32_t *d,const uint32_t *b,
                                               const uint32_t *f,unsigned n){
    uint32_t trial[256];
    zf_over((const void *)f,(const void *)b,(void *)trial,n);
    zc_ref6(d,b,f,n);
    if(memcmp(trial,d,n*4)){
        ZB_SET(zf_reject[3],1);
        ZB_SET(c63_bad,1);
    }
    ZB_ADD(c63_audits);
}
static inline int c63_over(uint32_t *d,const uint32_t *b,const uint32_t *f,unsigned long n){
    if(n<32 || n>256 || !f || !b || !d || !c61_temporary(ZB_GET(zc_group)) ||
       !c50_current.polygon || !c50_current.image || !c50_current.width || !c50_current.height ||
       (c50_current.width==828 && c50_current.height==1792) || c40_token ||
       !ZB_GET(zb_accel) || ZB_GET(zf_reject[3]) || !c23_window() ||
       zb_partial(f,d,4*n) || zb_partial(b,d,4*n))return 0;
    /* A cached result in the other mailbox is optional. This path
     * produces fresh bytes and never claims them as a GPU result. */
    if(ZB_GET(c63_audits)<32 || !(c63_calls++&255)){
        c63_check(d,b,f,(unsigned)n);
    }else{
        zf_over((const void *)f,(const void *)b,(void *)d,(unsigned)n);
        ZB_ADD(c63_rows);
        if(n==256)ZB_ADD(c63_exact256);
        __atomic_fetch_add(&c63_pixels,n,__ATOMIC_RELAXED);
    }
    return 1;
}
