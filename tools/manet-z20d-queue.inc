/* Producer and worker use the existing queue 2 sequence and wakeups. The
 * previous owner must have retired even when the previous presenter timed out.
 * Only the presenter changes owner, previous, last_count and the input data. */
unsigned manet_d30(const struct d30_input *layers,unsigned count,unsigned frame,
    uint64_t begin,uint64_t end,volatile uint64_t *panel,struct d30_reply *report){
    if(!layers || !frame || !count || count>D30_MAX || !panel || ((uintptr_t)panel&7) ||
       !report || !manet_z4_status() || !d30_available)return 0;
    unsigned phase=__atomic_load_n(&manet_phase37,__ATOMIC_ACQUIRE);
    if(phase<2 || phase>9)return 0;
    for(unsigned i=0;i<count;i++)
        if(!layers[i].sid || !d30_valid(&layers[i].rect,i) || !layers[i].pixels ||
           layers[i].stride<layers[i].rect.w*4 || (layers[i].stride&3))return 0;
    unsigned prior=__atomic_load_n(&v_request,__ATOMIC_ACQUIRE);
    if(!prior || __atomic_load_n(&v_slots[(prior-1)&1].done,__ATOMIC_ACQUIRE)!=prior)return 0;
    unsigned seq=manet_v_begin(frame,layers[0].sid,layers[0].pixels,layers[0].stride,begin,end);
    if(!seq)return 0;
    struct v_slot *slot=&v_slots[(seq-1)&1];
    uint64_t start=c22_now();
    d30_stage(layers,count,frame);
    uint64_t queued=c22_now();
    report->stage=(unsigned)((queued-start)/1000);
    if(!d30.pixels){
        d30.previous=frame;d30.last_count=1;
        return 2;
    }
    d30.seq=seq;
    slot->full=1;
    manet_z16_publish(seq);
    report->seq=seq;
    if(__atomic_load_n(&slot->done,__ATOMIC_ACQUIRE)!=seq){
        assert_wait_timeout((event_t)&slot->done,THREAD_UNINT,28,NSEC_PER_MSEC);
        if(__atomic_load_n(&slot->done,__ATOMIC_ACQUIRE)==seq)thread_wakeup(&slot->done);
        thread_block(THREAD_CONTINUE_NULL);
    }
    report->latency=(unsigned)((c22_now()-queued)/1000);
    if(__atomic_load_n(&slot->done,__ATOMIC_ACQUIRE)!=seq || !slot->ok ||
       slot->frame!=frame || slot->sid!=layers[0].sid || !slot->full){
        report->failed=1;return 0;
    }
    report->fence=0x3800+seq;
    report->gpu=d30.gpu_us;report->commands=d30.commands;
    report->pixels=d30.pixels;
    if(!d30_verify(report)){report->failed=2;return 0;}
    uint64_t write=c22_now();
    d30_display(panel,report);
    report->write_us=(unsigned)((c22_now()-write)/1000);
    if(report->mismatch || !report->samples){report->failed=3;return 0;}
    d30.previous=frame;d30.last_count=count;
    return 1;
}

/* The optional CA span verifier uses a separate texture and output. Its
 * results are never counted as desktop pixels. Both jobs retire at one fence. */
static bool d30_job(struct b5f_state *a,uint32_t *ring,unsigned *head,
                    volatile uint32_t *src,volatile uint32_t **dst,unsigned seq){
    unsigned index=(seq-1)&1,from=*head;
    struct v_slot *slot=&v_slots[index];
    if(!slot->full || d30.seq!=seq || !d30_available || from>=7700 ||
       __atomic_load_n(&slot->done,__ATOMIC_ACQUIRE)!=(seq>2?seq-2:0))return false;
    unsigned words=d30_emit(ring+from,8192-from-77);
    if(!words)return false;
    static uint32_t fg[V_WORDS],bg[V_WORDS];
    bool audit=zb_stage(fg,bg,seq,slot->frame,slot->sid,slot->begin,slot->end);
    volatile uint32_t *texture=src+index*24576,*out=dst[index];
    if(audit){
        memcpy((void *)texture,fg,sizeof(fg));memcpy((void *)out,bg,sizeof(bg));
        c30_sync(texture,V_WORDS);c30_sync(out,V_WORDS);
        uint32_t *p=ring+from+words;
        c29_cmd(p);
        p[14]=U_BLEND;p[31]=index?0x61168000u:0x610d4000u;
        p[34]=V_W/16;p[44]=V_W|(V_H<<15);p[45]=0x610a0000u+index*98304;
        p[47]=(V_W*4)<<3;p[50]=(V_W-1)<<8;p[52]=(V_H-1)<<8;
        p[56]=((V_H-1)<<16)|(V_W-1);p[70]=p[13];p[71]=0;
        words+=72;
    }
    uint64_t kick=c22_now();
    if(!c33_kick(a,ring,from,from+words,0x3800+seq) ||
       !c33_wait(a,from+words+5,0x3800+seq))return false;
    *head=from+words+5;
    uint64_t retired=c22_now();
    d30.gpu_us=(unsigned)((retired-kick)/1000);
    d30.commands=words/72;
    if(audit){
        c30_sync(out,V_WORDS);
        memcpy(slot->result,(const void *)out,sizeof(slot->result));
        zb_readback(seq,slot->result,bg);
        zb_finish(0);
    }
    // Output is private. No CPU writes between the initial clean and
    // retirement. Synchronize the actual DMA rectangle plus end guard.
    uint32_t *target=d30_dst();
    for(unsigned y=d30.top;y<d30.bottom;y++)
        for(unsigned x=d30.left;x<d30.right;x+=16)
            __asm__ volatile("dc civac, %0"::"r"(target+y*D30_X+x):"memory");
    c30_sync(target+D30_X*D30_Y,4096);
    for(unsigned i=0;i<4096;i++)if(target[D30_X*D30_Y+i]!=0x306ead00u+i)return false;
    slot->ok=1;
    x_verify_ns+=c22_now()-retired;
    x_jobs++;
    __atomic_store_n(&slot->done,seq,__ATOMIC_RELEASE);
    thread_wakeup(&slot->done);
    return true;
}
