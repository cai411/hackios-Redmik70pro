/* One reader, one GPU worker. Publish immutable copies between owners.
 * Idle -> copying -> ready -> running -> retired -> reading -> idle. */
static struct zb_row zb_pending;
static struct zb_reply zb_out;
static unsigned zb_state,zb_tag,zb_tested,zb_exact,zb_diff,zb_max,zb_mixed_pixels;
int manet_zb_send(const struct zb_row *);
int manet_zb_recv(struct zb_reply *);
int manet_zb_send(const struct zb_row *row)
{
    unsigned idle=0;
    if (__atomic_load_n(&z16_state,__ATOMIC_ACQUIRE)!=1 || !zb_mixed(row) ||
        !__atomic_compare_exchange_n(&zb_state,&idle,1,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))
        return 0;
    if (row->tag!=zb_tag+1) {
        __atomic_store_n(&zb_state,0,__ATOMIC_RELEASE);
        return 0;
    }
    zb_tag=row->tag;
    memcpy(&zb_pending,row,sizeof(zb_pending));
    __atomic_store_n(&zb_state,2,__ATOMIC_RELEASE);
    return 1;
}
int manet_zb_recv(struct zb_reply *reply)
{
    unsigned ready=4;
    if (!__atomic_compare_exchange_n(&zb_state,&ready,5,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))
        return 0;
    memcpy(reply,&zb_out,sizeof(*reply));
    __atomic_store_n(&zb_state,0,__ATOMIC_RELEASE);
    return 1;
}
/* Original atlas: 8 spans x 46 pixels and 16 unused texels per row.
 * Never put the extra result into the desktop snapshot by position. */
static inline unsigned zb_at(unsigned i) {return (i>>4)*384+368+(i&15);}
static bool zb_stage(uint32_t *fg,uint32_t *bg)
{
    unsigned ready=2;
    if (!__atomic_compare_exchange_n(&zb_state,&ready,3,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))
        return false;
    for (unsigned i=0;i<ZB_N;i++) {
        fg[zb_at(i)]=zb_pending.top[i];
        bg[zb_at(i)]=zb_pending.bottom[i];
    }
    return true;
}
static void zb_readback(unsigned seq,uint32_t *pixels,uint32_t *bg)
{
    zb_out.tag=zb_pending.tag;
    zb_out.seq=seq;
    zb_out.mismatch=0;
    zb_mixed_pixels+=zb_mixed(&zb_pending);
    for (unsigned i=0;i<ZB_N;i++) {
        unsigned p=zb_at(i),val=pixels[p],ref=zb_pending.ref[i];
        zb_out.pixels[i]=val;
        zb_out.mismatch+=val!=ref;
        for (unsigned shift=0;shift<32;shift+=8) {
            unsigned x=(val>>shift)&255, y=(ref>>shift)&255, delta=x>y?x-y:y-x;
            if (delta>zb_max) zb_max=delta;
        }
        /* Retain the original comparison of all unused desktop texels. */
        pixels[p]=bg[p]=0;
    }
}
static void zb_finish(unsigned error)
{
    zb_tested++;
    if (error) zb_out.mismatch=ZB_N+1;
    if (!zb_out.mismatch) zb_exact++;
    zb_diff+=zb_out.mismatch;
    __atomic_store_n(&zb_state,4,__ATOMIC_RELEASE);
}
