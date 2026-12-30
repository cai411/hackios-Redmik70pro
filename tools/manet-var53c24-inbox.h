/* Single display producer, single board worker. 0 free, 1 writing,
 * 2 captured, 3 presented, 4 owned by GPU worker, 5 closed. */
struct c24_inbox {
    unsigned state,drops,frame,sid,phase,active;
    uint64_t start,present;
    uint32_t ref[8][828];
};
static struct c24_inbox c24;
static void c24_capture(unsigned frame,unsigned sid,const unsigned char *p,unsigned stride)
{
    unsigned expected=0;
    if(!__atomic_compare_exchange_n(&c24.state,&expected,1,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE)){
        if(expected!=5)__atomic_fetch_add(&c24.drops,1,__ATOMIC_RELAXED);
        return;
    }
    c24.start=c22_now();
    c24.active=__atomic_load_n(&c24.phase,__ATOMIC_ACQUIRE);
    c24.frame=frame;c24.sid=sid;
    for(unsigned y=0;y<8;y++)memcpy(c24.ref[y],p+(uint64_t)y*stride,3312);
    expected=1;
    if(!__atomic_compare_exchange_n(&c24.state,&expected,2,false,__ATOMIC_RELEASE,__ATOMIC_RELAXED))
        memset(c24.ref,0,sizeof(c24.ref));
}
static void c24_present(unsigned frame,unsigned sid)
{
    unsigned captured=2;
    if(__atomic_load_n(&c24.state,__ATOMIC_ACQUIRE)!=2 || c24.frame!=frame || c24.sid!=sid)return;
    c24.present=c22_now();
    if(__atomic_compare_exchange_n(&c24.state,&captured,3,false,__ATOMIC_RELEASE,__ATOMIC_RELAXED)){
#ifndef B53_HOST
        thread_wakeup(&c24.state);
#endif
    }
}
static void c24_close(void)
{
    unsigned old=__atomic_exchange_n(&c24.state,5,__ATOMIC_ACQ_REL);
    __atomic_store_n(&c24.phase,0,__ATOMIC_RELEASE);
    if(old!=1)memset(c24.ref,0,sizeof(c24.ref));
}
static bool c24_take(struct b5f_state *a,unsigned b)
{
    __atomic_store_n(&c24.phase,b,__ATOMIC_RELEASE);
#ifndef B53_HOST
    uint64_t until=c22_now()+(b==1?550000000ULL:120000000ULL);
    for(unsigned n=0;n<(b==1?55u:12u);n++){
        if(__atomic_load_n(&c24.state,__ATOMIC_ACQUIRE)==3 || c22_now()>=until)break;
        if(!c53_ready(a))return false;
        assert_wait_timeout((event_t)&c24.state,THREAD_UNINT,10,NSEC_PER_MSEC);
        thread_block(THREAD_CONTINUE_NULL);
    }
#else
    (void)a;
#endif
    unsigned ready=3;
    return __atomic_compare_exchange_n(&c24.state,&ready,4,false,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE);
}
static void c24_release(unsigned b)
{
    memset(c24.ref,0,sizeof(c24.ref));
    __atomic_store_n(&c24.state,b==2?5:0,__ATOMIC_RELEASE);
}
