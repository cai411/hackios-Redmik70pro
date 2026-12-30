/* One already registered display producer. GPU work is owned exclusively
 * by the existing v_run worker. Nothing here retains an ioctl buffer. */
static unsigned ca21_state,ca21_serial,ca21_timeouts,ca21_direct_mixed,ca21_served;
static struct ca21_live ca21_job;
static unsigned ca21_bank,ca21_tag,ca21_put,ca21_get,ca21_mixed,ca21_work,ca21_done;
static struct ca21_planes ca21_rows[CA21_TILE*CA21_TILES];
static struct ca21_out ca21_results[CA21_TILES/2];
static unsigned ca21_phase(void){
    unsigned p=__atomic_load_n(&manet_phase37,__ATOMIC_ACQUIRE);
    return p>=2 && p<=9 && manet_z4_status()?p:0;
}
static bool ca21_claim(unsigned *s,unsigned from,unsigned to){
    return __atomic_compare_exchange_n(s,&from,to,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE);
}
static void ca21_release(unsigned *s,unsigned to){
    __atomic_store_n(s,to,__ATOMIC_RELEASE);
}
int manet_ca21_direct(struct ca21_live *);
int manet_ca21_input(const struct ca21_pack *);
int manet_ca21_output(struct ca21_out *);
/* idle 0, copying 1, ready 2, running 3, retired 4, abandoned 5.
 * Timeout never frees an in-flight slot. A canceled queued job cannot
 * race another producer into the same staging buffer. */
int manet_ca21_direct(struct ca21_live *p){
    unsigned phase=ca21_phase();
    if(!phase || !p->tag || p->tag>CA21_DIRECT || p->fence || p->seq || p->phase ||
       !ca21_valid(&p->layers) || !ca21_claim(&ca21_state,0,1))return 0;
    if(ca21_serial>=CA21_DIRECT){ca21_release(&ca21_state,0);return 0;}
    ca21_job.tag=p->tag;ca21_job.seq=++ca21_serial;
    ca21_job.fence=0;ca21_job.phase=phase;
    memcpy(&ca21_job.layers,&p->layers,sizeof(p->layers));
    ca21_release(&ca21_state,2);
    thread_wakeup(&v_request);
    if(__atomic_load_n(&ca21_state,__ATOMIC_ACQUIRE)!=4){
        assert_wait_timeout((event_t)&ca21_state,THREAD_UNINT,5,NSEC_PER_MSEC);
        if(__atomic_load_n(&ca21_state,__ATOMIC_ACQUIRE)==4)thread_wakeup(&ca21_state);
        thread_block(THREAD_CONTINUE_NULL);
    }
    if(ca21_claim(&ca21_state,2,0) || ca21_claim(&ca21_state,3,5)){
        __atomic_fetch_add(&ca21_timeouts,1u,__ATOMIC_RELAXED);
        return 0;
    }
    if(!ca21_claim(&ca21_state,4,1))return 0;
    bool good=ca21_job.tag==p->tag && ca21_job.phase==phase && ca21_job.fence==0x5100u+ca21_job.seq;
    if(good)memcpy(p,&ca21_job,sizeof(*p));
    ca21_release(&ca21_state,0);
    return good;
}
/* Pack 78 independent source-over operations into two 384x56 planes.
 * Reserve the last 16 columns of each row for the earlier verification
 * client. Only the complete bank can move to the GPU worker. */
int manet_ca21_input(const struct ca21_pack *p){
    if(!ca21_phase() || !p->tag || p->tag>CA21_LIMIT || p->index>=CA21_TILES)return 0;
    unsigned mixed=0;
    for(unsigned i=0;i<CA21_TILE;i++){
        unsigned n=ca21_valid(&p->planes[i]);
        if(!n)return 0;
        mixed+=n;
    }
    if(!ca21_claim(&ca21_bank,0,1))return 0;
    if(p->tag!=ca21_tag+1 || p->index!=ca21_put){
        ca21_release(&ca21_bank,0);return 0;
    }
    memcpy(ca21_rows+ca21_put*CA21_TILE,p->planes,sizeof(p->planes));
    ca21_mixed+=mixed;
    if(++ca21_put==CA21_TILES){ca21_tag++;ca21_release(&ca21_bank,2);}
    else ca21_release(&ca21_bank,0);
    return 1;
}
int manet_ca21_output(struct ca21_out *p){
    if(!ca21_claim(&ca21_bank,4,5))return 0;
    memcpy(p,&ca21_results[ca21_get],sizeof(*p));
    if(++ca21_get==CA21_TILES/2){
        ca21_put=ca21_get=0;
        ca21_release(&ca21_bank,0);
    }else ca21_release(&ca21_bank,4);
    return 1;
}
_Static_assert(CA21_TILES*CA21_TILE*CA21_N<=(V_W-16)*V_H,"preserve original rightmost audit strip");
static unsigned ca21_at(unsigned i){return i/(V_W-16)*V_W+i%(V_W-16);}
static bool ca21_stage(uint32_t *fg,uint32_t *bg){
    if(!ca21_claim(&ca21_bank,2,3))return false;
    for(unsigned i=0;i<CA21_TILES*CA21_TILE;i++)
        for(unsigned j=0;j<CA21_N;j++){
            unsigned k=ca21_at(i*CA21_N+j);
            fg[k]=ca21_rows[i].top[j];bg[k]=ca21_rows[i].bottom[j];
        }
    ca21_work++;
    return true;
}
static void ca21_return(const volatile uint32_t *out,unsigned seq,unsigned frame,unsigned sid){
    for(unsigned i=0;i<CA21_TILES/2;i++){
        struct ca21_out *r=&ca21_results[i];
        r->tag=ca21_tag;r->index=i;r->seq=seq;r->fence=0x3800+seq;r->frame=frame;r->sid=sid;
        for(unsigned j=0;j<CA21_TILE*2;j++)
            for(unsigned k=0;k<CA21_N;k++)
                r->output[j][k]=out[ca21_at((i*CA21_TILE*2+j)*CA21_N+k)];
    }
    ca21_done++;
    ca21_release(&ca21_bank,4);
}
static bool ca21_execute(struct b5f_state *a,uint32_t *ring,unsigned *head,
                         volatile uint32_t *src,volatile uint32_t **dst){
    if(!ca21_claim(&ca21_state,2,3))return true;
    unsigned width=CA21_N,from=*head;
    if(from>=7700 || !src || !dst || !dst[0])return false;
    volatile uint32_t *out=dst[0];
    const struct ca21_planes *layers=&ca21_job.layers;
    unsigned mixed=ca21_valid(layers);
    if(!mixed)return false;
    memcpy((void *)src,layers->top,width*4);
    memcpy((void *)out,layers->bottom,width*4);
    for(unsigned i=width;i<width+256;i++)out[i]=0xa3210000u+i;
    c30_sync(src,width);c30_sync(out,width+256);
    uint32_t *p=ring+from;
    c29_cmd(p);
    if(p[31]!=0x610d4000u || p[45]!=0x610a0000u || p[14] || p[54])return false;
    p[14]=U_BLEND;p[34]=CA21_N/16;
    p[44]=CA21_N|(1u<<15);p[47]=(CA21_N*4)<<3;
    p[50]=(CA21_N-1)<<8;p[52]=0;p[56]=CA21_N-1;p[70]=p[13];p[71]=0;
    unsigned fence=0x5100+ca21_job.seq;
    if(!c33_kick(a,ring,from,from+72,fence) || !c33_wait(a,from+77,fence))return false;
    *head=from+77;
    c30_sync(out,width+256);
    for(unsigned i=width;i<width+256;i++)if(out[i]!=0xa3210000u+i)return false;
    memcpy(ca21_job.output,(const void *)out,width*4);
    ca21_job.fence=fence;
    ca21_served++;ca21_direct_mixed+=mixed;
    if(ca21_claim(&ca21_state,3,4))thread_wakeup(&ca21_state);
    else if(!ca21_claim(&ca21_state,5,0))return false;
    return true;
}
