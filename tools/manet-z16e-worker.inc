static unsigned ze_idle,ze_invalid,ze_busy,ze_order,ze_accepted,ze_missing,ze_split;
#define ZE_COUNT(x) __atomic_fetch_add(&(x),1u,__ATOMIC_RELAXED)
#define ZE_READ(x) __atomic_load_n(&(x),__ATOMIC_RELAXED)
/* One registered reader, one worker. Publish immutable copies between owners.
 * Idle -> copying -> ready -> running -> retired -> reading -> idle.
 * The worker owns the short history, populated only from real display jobs.
 * Capture may precede the carrier job if the utility queue missed a swap. */
static struct zd_batch zb_pending;
static struct zd_reply zb_out;
static struct zd_frame { uint64_t begin,end; unsigned frame,sid; } zd_history[16];
static unsigned zb_state,zb_tag,zb_tested,zb_exact,zb_diff,zb_max,zb_mixed_pixels;
int manet_zb_send(const struct zd_batch *);
int manet_zb_recv(struct zd_reply *);
int manet_zb_send(const struct zd_batch *batch)
{
    unsigned idle=0;
    if (__atomic_load_n(&z16_state,__ATOMIC_ACQUIRE)!=1 ||
        !__atomic_load_n(&v_enabled,__ATOMIC_ACQUIRE)) {ZE_COUNT(ze_idle);return 0;}
    if (!zd_valid(batch)) {ZE_COUNT(ze_invalid);return 0;}
    if (!__atomic_compare_exchange_n(&zb_state,&idle,1,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE)){
        ZE_COUNT(ze_busy); return 0;
    }
    if (batch->tag!=zb_tag+1) {
        ZE_COUNT(ze_order);
        __atomic_store_n(&zb_state,0,__ATOMIC_RELEASE);
        return 0;
    }
    ZE_COUNT(ze_accepted);
    zb_tag=batch->tag;
    memcpy(&zb_pending,batch,sizeof(zb_pending));
    __atomic_store_n(&zb_state,2,__ATOMIC_RELEASE);
    return 1;
}
int manet_zb_recv(struct zd_reply *reply)
{
    unsigned ready=4;
    if (!__atomic_compare_exchange_n(&zb_state,&ready,5,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))
        return 0;
    memcpy(reply,&zb_out,sizeof(*reply));
    __atomic_store_n(&zb_state,0,__ATOMIC_RELEASE);
    return 1;
}
static inline unsigned zb_at(unsigned i) { return (i>>4)*384+368+(i&15); }
static bool zb_stage(uint32_t *fg,uint32_t *bg,unsigned seq,unsigned frame,unsigned sid,
                     uint64_t begin,uint64_t end)
{
    zd_history[seq&15]=(struct zd_frame){begin,end,frame,sid};
    unsigned ready=2;
    if (!__atomic_compare_exchange_n(&zb_state,&ready,3,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))
        return false;
    if (zb_pending.first>end) {
        /* The capture is newer than this queued frame. */
        __atomic_store_n(&zb_state,2,__ATOMIC_RELEASE);
        return false;
    }
    memset(&zb_out,0,sizeof(zb_out));
    struct zd_job *job=&zb_out.job;
    job->tag=zb_pending.tag;
    struct zd_frame *source=NULL;
    for (unsigned i=0;i<16;i++) {
        struct zd_frame *s=&zd_history[i];
        if (!s->begin || !s->frame || !s->sid || s->begin>zb_pending.first ||
            s->end<zb_pending.first) continue;
        if (source) {source=NULL;break;}
        source=s;
    }
    if (!source) {
        ze_missing++;
        /* Never invent a source frame. The reader accounts for skipped rows. */
        __atomic_store_n(&zb_state,4,__ATOMIC_RELEASE);
        return false;
    }
    job->count=zb_pending.last<=source->end ? zb_pending.count : 1;
    ze_split+=job->count<zb_pending.count;
    job->linear=job->count==2 && zb_pending.linear;
    job->src=source->frame;
    job->sourceSid=source->sid;
    job->seq=seq;
    job->frame=frame;
    job->sid=sid;
    job->fence=0x3800+seq;
    for (unsigned r=0;r<job->count;r++) {
        const struct zb_row *row=&zb_pending.rows[r];
        for (unsigned i=0;i<ZB_N;i++) {
            unsigned at=zb_at(r*ZB_N+i);
            fg[at]=row->top[i];
            bg[at]=row->bottom[i];
        }
    }
    return true;
}
static void zb_readback(unsigned seq,uint32_t *pixels,uint32_t *bg)
{
    if (seq!=zb_out.job.seq) zb_out.mismatch++;
    for (unsigned r=0;r<zb_out.job.count;r++) {
        const struct zb_row *row=&zb_pending.rows[r];
        zb_mixed_pixels+=zb_mixed(row);
        for (unsigned i=0;i<ZB_N;i++) {
            unsigned p=zb_at(r*ZB_N+i),val=pixels[p],ref=row->ref[i];
            zb_out.pixels[r][i]=val;
            zb_out.mismatch+=val!=ref;
            for (unsigned shift=0;shift<32;shift+=8) {
                unsigned x=(val>>shift)&255, y=(ref>>shift)&255, delta=x>y?x-y:y-x;
                if (delta>zb_max) zb_max=delta;
            }
            /* Preserve all original desktop hashes and comparisons. */
            pixels[p]=bg[p]=0;
        }
    }
}
static void zb_finish(unsigned error)
{
    zb_tested+=zb_out.job.count;
    if (error) zb_out.mismatch=ZB_N*zb_out.job.count+1;
    if (!zb_out.mismatch) zb_exact+=zb_out.job.count;
    zb_diff+=zb_out.mismatch;
    __atomic_store_n(&zb_state,4,__ATOMIC_RELEASE);
}
