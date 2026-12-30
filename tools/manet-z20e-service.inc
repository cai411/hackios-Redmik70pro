unsigned manet_d30(const struct d30_input *layers,unsigned count,unsigned frame,
    uint64_t begin,uint64_t end,volatile uint64_t *panel,struct d30_reply *report){
    unsigned open=1;
    bool live=__atomic_compare_exchange_n(&d31_state,&open,2,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE);
    if(!live && open)return 0;
    unsigned result=d31_present(live,layers,count,frame,begin,end,panel,report);
    if(live)__atomic_store_n(&d31_state,1,__ATOMIC_RELEASE);
    return result;
}
static bool d31_loop(struct b5f_state *a,uint32_t *ring){
    unsigned pos=382,last=V_FRAMES;
    uint64_t start=c22_now();
    if(!d30_available || !z11_branch || d31_state || c53_result[193] ||
       (start>cold26+62000000000ULL))return true;
    d30.previous=0;d30.last_count=0;
    d31_slots[0].done=last-1;d31_slots[1].done=last;
    __atomic_store_n(&d31_request,last,__ATOMIC_RELEASE);
    __atomic_store_n(&d31_state,1,__ATOMIC_RELEASE);
    while(true){
        unsigned n=__atomic_load_n(&d31_request,__ATOMIC_ACQUIRE);
        if(__atomic_load_n(&a->w->latched,__ATOMIC_ACQUIRE))return false;
        if(n==last+1){
            if(pos>=7700){
                if(!d31_wrap(a,ring,pos))return false;
                pos=382;
            }
            if(!d30_job(a,ring,&pos,NULL,NULL,n))return false;
            last=n;
            continue;
        }
        if(n!=last)return false;
        if(c22_now()-start>=12000000000ULL || n>=2*V_FRAMES){
            // Close only between calls. Drain even a timed out last request.
            unsigned open=1;
            if(__atomic_compare_exchange_n(&d31_state,&open,3,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE)){
                if(__atomic_load_n(&d31_request,__ATOMIC_ACQUIRE)==last)break;
                __atomic_store_n(&d31_state,4,__ATOMIC_RELEASE);
            }else if(open==4)break;
        }
        assert_wait_timeout((event_t)&d31_request,THREAD_UNINT,10,NSEC_PER_MSEC);
        if(__atomic_load_n(&d31_request,__ATOMIC_ACQUIRE)!=last)thread_wakeup(&d31_request);
        thread_block(THREAD_CONTINUE_NULL);
    }
    hakios_say("manet-c30: free31 jobs=%u elapsed=%llu pos=%u\n",last-V_FRAMES,
        (unsigned long long)((c22_now()-start)/1000),pos);
    return pos==382 || d31_wrap(a,ring,pos);
}
