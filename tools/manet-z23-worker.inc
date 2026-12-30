/* This mailbox owns only D30's two private CA22 images. The submitting task
 * copies and synchronizes its snapshot before publication, then copies back
 * only a fenced result. The display thread keeps exclusive ring ownership. */
_Static_assert(CA22_PIXELS*4==D30_LAYER_BYTES,"CA image allocation");
_Static_assert(CA22_PITCH%16==0 && CA22_PITCH>=CA22_WIDTH,"CA target pitch");
static unsigned ca22_state,ca22_submitted,ca22_done,ca22_timeout,ca22_pixels;
static struct ca22_req ca22_job;
static unsigned ca23_submitted,ca23_done,ca23_timeout,ca23_pixels;
static bool ca23_over;
_Static_assert((unsigned)CA23_LIMIT==(unsigned)CA22_LIMIT &&
    CA23_PITCH*CA23_HEIGHT*4==D30_LAYER_BYTES,"CA23 mailbox limits");
static bool ca22_claim(unsigned from,unsigned to){
    return __atomic_compare_exchange_n(&ca22_state,&from,to,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE);
}
static void ca22_release(unsigned to){
    __atomic_store_n(&ca22_state,to,__ATOMIC_RELEASE);
}
static bool ca22_open(void){
    unsigned phase=__atomic_load_n(&manet_phase37,__ATOMIC_ACQUIRE);
    return phase>=2 && phase<=9 && manet_z4_status() && d30_available && d30_mem;
}
int manet_ca22_submit(struct ca22_req *);
int manet_ca23_submit(struct ca23_req *);
void manet_ca22_dump(void);
void manet_ca22_dump(void){
    hakios_say("manet-c30: CA23 k submitted=%u done=%u timeout=%u pixels=%u\n",
        __atomic_load_n(&ca23_submitted,__ATOMIC_RELAXED),ca23_done,
        __atomic_load_n(&ca23_timeout,__ATOMIC_RELAXED),ca23_pixels);
    hakios_say("manet-c30: CA22 k submitted=%u done=%u timeout=%u pixels=%u\n",
        __atomic_load_n(&ca22_submitted,__ATOMIC_RELAXED),ca22_done,
        __atomic_load_n(&ca22_timeout,__ATOMIC_RELAXED),ca22_pixels);
}
/* 0 idle, 1 caller owns both images, 2 queued, 3 executing, 4 retired,
 * 5 caller abandoned an executing job. State 5 is released by the worker
 * only after successful GPU retirement and guard validation. */
static int ca23_transfer(struct ca22_req *r,uint64_t back){
    if(!ca22_open() || !ca22_claim(0,1))return 0;
    unsigned width=back?r->width:CA22_WIDTH,pitch=back?r->pitch:CA22_PITCH;
    unsigned input=r->pitch*r->height,output=pitch*r->rows;
    uint32_t *src=d30_src(CA22_SRC),*dst=d30_src(CA22_DST);
    /* Both paths share the sequence space. The exclusive claim serializes
     * these counters, and their sum is the last allocated sequence. */
    unsigned prior=__atomic_load_n(&ca22_submitted,__ATOMIC_RELAXED)+
                   __atomic_load_n(&ca23_submitted,__ATOMIC_RELAXED);
    if(prior>=CA22_LIMIT || copyin(r->input,src,4*input) ||
       (back && copyin(back,dst,4*output))){
        ca22_release(0);
        return 0;
    }
    /* No old image data is ever copied out, even for a partial GPU write.
     * The trailing 16 KiB guard fits even for a full-height transfer. */
    if(!back)memset(dst,0,4*output);
    for(unsigned i=0;i<4096;i++)dst[output+i]=0xca220000u+i;
    c30_sync(src,input);
    c30_sync(dst,output+4096);
    if(!ca22_open() || __atomic_load_n(&manet_z16_window,__ATOMIC_ACQUIRE)!=1){
        ca22_release(0);
        return 0;
    }
    ca23_over=back!=0;
    __atomic_fetch_add(back?&ca23_submitted:&ca22_submitted,1u,__ATOMIC_RELAXED);
    ca22_job=(struct ca22_req){
        .width=r->width,.height=r->height,.pitch=r->pitch,.rows=r->rows,
        .x0=r->x0,.x1=r->x1,.y0=r->y0,.y1=r->y1,.tag=r->tag,
        .seq=prior+1
    };
    ca22_release(2);
    thread_wakeup(&v_request);
    if(__atomic_load_n(&ca22_state,__ATOMIC_ACQUIRE)!=4){
        assert_wait_timeout((event_t)&ca22_state,THREAD_UNINT,40,NSEC_PER_MSEC);
        if(__atomic_load_n(&ca22_state,__ATOMIC_ACQUIRE)==4)thread_wakeup(&ca22_state);
        thread_block(THREAD_CONTINUE_NULL);
    }
    if(ca22_claim(2,0) || ca22_claim(3,5)){
        __atomic_fetch_add(back?&ca23_timeout:&ca22_timeout,1u,__ATOMIC_RELAXED);
        return 0;
    }
    if(!ca22_claim(4,1))return 0;
    bool ok=ca22_job.tag==r->tag && ca22_job.fence==0x5300u+ca22_job.seq;
    if(ok){
        c30_sync(dst,output);
        for(unsigned y=0;y<r->rows;y++)
            memset(dst+y*pitch+width,0,4*(pitch-width));
        ok=copyout(dst,r->output,4*output)==0;
        if(ok){
            r->seq=ca22_job.seq;
            r->fence=ca22_job.fence;
        }
    }
    ca22_release(0);
    return ok;
}
int manet_ca22_submit(struct ca22_req *r){
    return ca22_valid(r)?ca23_transfer(r,0):0;
}
int manet_ca23_submit(struct ca23_req *r){
    if(!ca23_valid(r))return 0;
    struct ca22_req job={
        .input=r->front,.output=r->output,.tag=r->tag,
        .width=r->width,.height=r->height,.pitch=r->pitch,.rows=r->height,
        .x1=(r->width-1)<<8,.y1=(r->height-1)<<8
    };
    if(!ca23_transfer(&job,r->back))return 0;
    r->seq=job.seq;
    r->fence=job.fence;
    return 1;
}
static bool ca22_execute(struct b5f_state *a,uint32_t *ring,unsigned *head){
    if(!ca22_claim(2,3))return true;
    unsigned from=*head;
    if(from>=7700 || !d30_mem || !d30_available)return false;
    const struct ca22_req *r=&ca22_job;
    uint32_t *p=ring+from;
    c29_cmd(p);
    if(p[13]!=c28_reg(0x8c01,1) || p[14] || p[31]!=0x610d4000u || p[32] ||
       p[34]!=90 || p[45]!=0x610a0000u || p[54] || p[56]!=((99u<<16)|1439u))return false;
    unsigned width=ca23_over?r->width:CA22_WIDTH,pitch=ca23_over?r->pitch:CA22_PITCH;
    p[14]=ca23_over?U_BLEND:0;
    p[31]=(uint32_t)D30_IOVA(CA22_DST);
    p[32]=D30_IOVA(CA22_DST)>>32;
    p[34]=pitch/16;
    p[44]=r->width|(r->height<<15);
    p[45]=(uint32_t)D30_IOVA(CA22_SRC);
    p[46]=D30_IOVA(CA22_SRC)>>32;
    p[47]=(r->pitch*4)<<3;
    p[49]=r->x0;p[50]=r->x1;p[51]=r->y0;p[52]=r->y1;
    p[54]=0;p[56]=((r->rows-1)<<16)|(width-1);
    p[70]=p[13];p[71]=0;
    unsigned fence=0x5300u+r->seq;
    if(!c33_kick(a,ring,from,from+72,fence) || !c33_wait(a,from+77,fence))return false;
    *head=from+77;
    uint32_t *guard=d30_src(CA22_DST)+r->rows*pitch;
    c30_sync(guard,4096);
    for(unsigned i=0;i<4096;i++)if(guard[i]!=0xca220000u+i)return false;
    ca22_job.fence=fence;
    if(ca23_over){ca23_done++;ca23_pixels+=width*r->rows;}
    else{ca22_done++;ca22_pixels+=width*r->rows;}
    if(ca22_claim(3,4))thread_wakeup(&ca22_state);
    else if(!ca22_claim(5,0))return false;
    return true;
}
