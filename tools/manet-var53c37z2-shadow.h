/* Validate arbitrary per-sample coordinates. One blit per sample is intentionally
 * diagnostic: no assumption that the row is affine and no live surface writes. */
#if defined(B53_HOST) && !defined(Z2_TEST)
static bool z2_run(struct b5f_state *a,uint32_t *ring,unsigned *head,
                   volatile uint32_t *src,volatile uint32_t *out)
{
    (void)a;(void)ring;(void)head;(void)src;(void)out;
    return true;
}
#else
static bool z2_batch(struct b5f_state *a,uint32_t *ring,unsigned *head,unsigned base)
{
    const unsigned words=64*72;
    unsigned pos=*head;
    if (pos<382 || pos>=8190) return false;
    if (pos+words+5>8187) {
        /* Previous command retired. Same NOP wrap as v_run. */
        ring[pos]=c53_pkt(0x10,8191-pos);
        memset(ring+pos+1,0,(8191-pos)*4);
        ring[0]=c53_pkt(0x10,376);
        memset(ring+1,0,376*4);
        unsigned wrap=0x3d10+base/64;
        if (!c33_kick(a,ring,pos,377,wrap) || !c33_wait(a,382,wrap)) return false;
        pos=382;
    }
    for(unsigned j=0;j<64;j++){
        unsigned i=base+j;
        uint32_t uv=manet_z2_row.uv[i];
        if (!z2_valid(uv)) return false;
        uint32_t *p=ring+pos+72*j;
        c29_cmd(p);
        p[14]=0; /* direct copy, leave no destination contribution */
        p[31]=0x610d4000u;
        p[34]=Z2_N/16;
        p[44]=Z2_W|(Z2_H<<15);
        p[45]=0x610a0000u;
        p[47]=(256u*4u)<<3;
        p[49]=p[50]=uv&65535u;
        p[51]=p[52]=uv>>16;
        p[54]=p[56]=i;
        p[70]=p[13];p[71]=0;
    }
    unsigned fence=0x3d01+base/64;
    if (!c33_kick(a,ring,pos,pos+words,fence) || !c33_wait(a,pos+words+5,fence)) return false;
    *head=pos+words+5;
    return true;
}
static bool z2_run(struct b5f_state *a,uint32_t *ring,unsigned *head,
                   volatile uint32_t *src,volatile uint32_t *out)
{
    unsigned idle=1;
    if (!__atomic_compare_exchange_n(&manet_z2_state,&idle,2,false,
                                     __ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE)){
        hakios_say("manet-z2: skip state=%u\n",idle);
        return true;
    }
    const struct z2_row *r=&manet_z2_row;
    unsigned model=0,frac=0,lo=255,hi=0;
    for(unsigned i=0;i<Z2_N;i++){
        if(!z2_valid(r->uv[i])) return false;
        model+=z2_model(r->mask,r->uv[i])!=r->native[i];
        frac+=(r->uv[i]&0x00ff00ffu)!=0;
        unsigned val=r->native[i]&255u;
        if(val<lo)lo=val;
        if(val>hi)hi=val;
    }
    hakios_say("manet-z2: input model_diff=%u frac=%u min=%u max=%u\n",model,frac,lo,hi);
    for(unsigned i=0;i<49152;i++){
        unsigned x=i%256,y=i/256;
        src[i]=x<Z2_W && y<Z2_H ? r->mask[y*Z2_W+x]*0x01010101u : 0xa5c30000u^i;
    }
    for(unsigned i=0;i<Z2_N+4096;i++) out[i]=0xd2c30000u^i;
    c30_sync(src,49152);
    c30_sync(out,Z2_N+4096);
    uint64_t start=c22_now();
    for(unsigned i=0;i<Z2_N;i+=64){
        if(!z2_batch(a,ring,head,i)){
            hakios_say("manet-z2: failed batch=%u head=%u\n",i/64,*head);
            __atomic_store_n(&manet_z2_state,4,__ATOMIC_RELEASE);
            return false;
        }
    }
    uint64_t retired=c22_now();
    c30_sync(out,Z2_N+4096);
    c30_sync(src,49152);
    unsigned bad=0,guard=0,miss=0,diff=0,maxerr=0;
    for(unsigned i=0;i<Z2_N;i++){
        uint32_t g=out[i],n=r->native[i];
        miss+=g==(0xd2c30000u^i);
        if(g==n)continue;
        diff++;
        unsigned err=0;
        for(unsigned j=0;j<32;j+=8){
            unsigned v=(g>>j)&255u,w=(n>>j)&255u;
            unsigned d=v>w?v-w:w-v;
            if(d>err)err=d;
        }
        if(err>maxerr)maxerr=err;
        if(err>2 && ++bad<=3)
            hakios_say("manet-z2: mismatch i=%u uv=%#x gpu=%#x native=%#x\n",i,r->uv[i],g,n);
    }
    for(unsigned i=0;i<49152;i++){
        unsigned x=i%256,y=i/256;
        uint32_t expected=x<Z2_W && y<Z2_H ? r->mask[y*Z2_W+x]*0x01010101u : 0xa5c30000u^i;
        guard+=src[i]!=expected;
    }
    for(unsigned i=Z2_N;i<Z2_N+4096;i++) guard+=out[i]!=(0xd2c30000u^i);
    hakios_say("manet-z2: row pixels=256 batches=4 diff=%u bad=%u max=%u guard=%u unwritten=%u elapsed_ns=%llu\n",
        diff,bad,maxerr,guard,miss,(unsigned long long)(retired-start));
    __atomic_store_n(&manet_z2_state,(guard||bad||miss||model||hi==lo)?4u:3u,__ATOMIC_RELEASE);
    return guard==0;
}
#endif
