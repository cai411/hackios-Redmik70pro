/* A second exclusive reservation after queue 3 detaches. This service
 * consumes ordinary SwapEnd events, with no synthetic gestures or job
 * injection. Do not modify the completed queue 2 user-visible summary. */
static unsigned d31_state,d31_request;
static struct v_slot d31_slots[2];
unsigned manet_d31_live(void);
unsigned manet_d31_live(void){
    return __atomic_load_n(&d31_state,__ATOMIC_ACQUIRE)==1;
}
static unsigned d31_begin(unsigned frame,unsigned sid,uint64_t begin,uint64_t end){
    unsigned prior=__atomic_load_n(&d31_request,__ATOMIC_ACQUIRE);
    if(prior>=2*V_FRAMES || prior<V_FRAMES ||
       __atomic_load_n(&d31_slots[(prior-1)&1].done,__ATOMIC_ACQUIRE)!=prior)return 0;
    struct v_slot *s=&d31_slots[prior&1];
    if(__atomic_load_n(&s->done,__ATOMIC_ACQUIRE)!=prior-1)return 0;
    s->frame=frame;s->sid=sid;s->ok=0;s->begin=begin;s->end=end;
    return prior+1;
}
static unsigned d31_wrap(struct b5f_state *a,uint32_t *ring,unsigned from){
    if(from<=382 || from>=8190)return 0;
    ring[from]=c53_pkt(0x10,8191-from);
    memset(ring+from+1,0,(8191-from)*4);
    ring[0]=c53_pkt(0x10,376);
    memset(ring+1,0,376*4);
    return c33_kick(a,ring,from,377,0x29ff) && c33_wait(a,382,0x29ff);
}
