/* Reset-held TCM exercise, never publish private pages or ring a doorbell. */
static bool b5d_start(const uint64_t *v)
{
    unsigned retained=(v[0]==1) | ((v[1]==0x1f300)<<1) |
        (((v[2]&~0x60ULL)==0x38011)<<2) | ((v[3]==0x80803520)<<3);
    hakios_say("manet-gpu: b5d initial cba2r=%#x cbar=%#x tcr2=%#x tcr=%#x retained=%u asid2_hint=%u lease=0\n",
        (unsigned)v[0],(unsigned)v[1],(unsigned)v[2],(unsigned)v[3],retained,
        (unsigned)((v[4]>>48)==2 || (v[5]>>48)==2));
    return !retained && !v[0] && !v[1] && !(v[9]&1) &&
        v[2]!=0xffffffffu && v[3]!=0xffffffffu;
}
static unsigned b5d_index(unsigned n)
{
    return n<6 ? 8188-n : n<16 ? 8181-n : 134-n;
}
static bool b5d_safe(struct b53_ro *p,struct b3_watch *w,const struct b5_view *expected)
{
    struct b5_view view;
    return b5_read(p,w,&view) && !b5_diff(view.v,expected->v) &&
        !manet_stream_read(p->gmu+0x16618/4) &&
        !(manet_stream_read(p->gmu+0x16600/4)&1) &&
        !manet_stream_read(p->gmu+0x16070/4) && b53_guard(p);
}
static __attribute__((noinline)) void b5d_store(volatile uint32_t *r,uint32_t v)
{
#ifdef B53_HOST
    b5d_mock(r,v);
#else
    *r=v;
    __asm__ volatile("dsb sy" ::: "memory");
#endif
}
static bool b5d_tcm(struct b53_ro *p,struct b3_watch *w,const struct b5_view *expected)
{
    volatile uint32_t *ram=(volatile uint32_t *)(p->gmu+0x5000/4);
    const uint32_t *fw=(const uint32_t *)manet_pool.mem[16];
    unsigned used=0,verified=0,restored=0;
    if(!fw || !b5d_safe(p,w,expected) || !b53_walk(manet_pool.mem)) return false;
    hakios_say("manet-gpu: b5d tcm begin reset=1 published=0\n");
    while(used<135){
        unsigned k=b5d_index(used);
        if(!b5d_safe(p,w,expected) || manet_stream_read(ram+k)!=b53_backup[k]) break;
        b5d_store(ram+k,fw[k]);
        ++used;
        if(manet_stream_read(ram+k)!=fw[k]) break;
    }
    if(used==135) for(;verified<8192;verified++){
        unsigned k=verified;
        if(!(k&63) && !b5d_safe(p,w,expected)) break;
        bool payload=k<119 || (k>=8166 && k<8176) || (k>=8183 && k<8189);
        if(manet_stream_read(ram+k)!=(payload?fw[k]:b53_backup[k])) break;
    }
    while(restored<used){
        unsigned k=b5d_index(used-1-restored);
        if(!b5d_safe(p,w,expected)) break;
        uint32_t cur=manet_stream_read(ram+k);
        if(cur!=b53_backup[k]){
            if(cur!=fw[k]) break;
            b5d_store(ram+k,b53_backup[k]);
            if(manet_stream_read(ram+k)!=b53_backup[k]) break;
        }
        restored++;
    }
    unsigned checked=0;
    if(restored==used) for(;checked<8192;checked++){
        if(!(checked&63) && !b5d_safe(p,w,expected)) break;
        if(manet_stream_read(ram+checked)!=b53_backup[checked]) break;
    }
    bool ok=used==135 && verified==8192 && restored==135 && checked==8192 &&
        b5d_safe(p,w,expected) && b53_walk(manet_pool.mem);
    hakios_say("manet-gpu: b5d tcm used=%u verified=%u restored=%u checked=%u ok=%u released=0\n",
        used,verified,restored,checked,(unsigned)ok);
    return ok;
}
