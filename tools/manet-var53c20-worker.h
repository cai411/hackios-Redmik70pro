/* One post-present work item. Never retain a display buffer, swap pointer,
 * process or lock. The worker alone touches the GPU service. */
static unsigned c20_first,c20_latest,c20_claimed,c20_ready;
void manet_c20_present(unsigned shown,unsigned layers,unsigned graphics,unsigned base);
void manet_c20_present(unsigned shown,unsigned layers,unsigned graphics,unsigned base)
{
    if(!shown || !(layers&1) || !graphics || !base ||
       !__atomic_load_n(&c20_ready,__ATOMIC_ACQUIRE))return;
    __atomic_store_n(&c20_latest,shown,__ATOMIC_RELEASE);
    unsigned zero=0;
    if(__atomic_compare_exchange_n(&c20_first,&zero,shown,false,__ATOMIC_RELEASE,__ATOMIC_RELAXED)){
#ifndef B53_HOST
        thread_wakeup(&c20_first);
#endif
    }
}
static bool c20_run(void)
{
    unsigned first=__atomic_load_n(&c20_first,__ATOMIC_ACQUIRE),zero=0;
    if(!first || !__atomic_compare_exchange_n(&c20_claimed,&zero,1,false,
        __ATOMIC_ACQ_REL,__ATOMIC_RELAXED))return false;
    bool idle=c19.done==3 && !c19.busy && !c19.failed && c19_idle();
    hakios_say("manet-gpu: c20 worker=1 shown=%u previous=%u idle=%u\n",
        first,c19.done,(unsigned)idle);
    if(!idle)return false;
    bool ok=c19_submit(4,0xff2655b0u);
    hakios_say("manet-gpu: c20 returned=%u done=%u busy=%u failed=%u detached=%u shown=%u\n",
        (unsigned)ok,c19.done,c19.busy,c19.failed,c19.device.removed,
        __atomic_load_n(&c20_latest,__ATOMIC_ACQUIRE));
    return ok && c19.done==4 && !c19.busy && !c19.failed && c19_idle();
}
#ifndef B53_HOST
static void c20_worker(void *arg,wait_result_t result)
{
    (void)arg;(void)result;
    /* A notification just before assert_wait is picked up on the bounded timeout. */
    for(unsigned i=0;i<340 && !__atomic_load_n(&c20_first,__ATOMIC_ACQUIRE);i++){
        assert_wait_timeout((event_t)&c20_first,THREAD_UNINT,100,NSEC_PER_MSEC);
        thread_block(THREAD_CONTINUE_NULL);
    }
    if(!__atomic_load_n(&c20_first,__ATOMIC_ACQUIRE)){
        __atomic_store_n(&c20_ready,0,__ATOMIC_RELEASE);
        hakios_say("manet-gpu: c20 timeout no base layer\n");
        return;
    }
    bool ok=c20_run();
    f5_finish(&c19.device);
    if(ok){
        static int settle;
        assert_wait_timeout((event_t)&settle,THREAD_UNINT,500,NSEC_PER_MSEC);
        thread_block(THREAD_CONTINUE_NULL);
        ok=c19_idle() && !c19_submit(4,0xff2655b0u) && !c19.busy && !c19.failed;
    }
    __atomic_store_n(&c20_ready,0,__ATOMIC_RELEASE);
    hakios_say("manet-gpu: c20 complete=%u idle=%u irq=%u latest=%u\n",
        (unsigned)ok,(unsigned)ok,__atomic_load_n(&c19.device.w->latched,__ATOMIC_ACQUIRE),
        __atomic_load_n(&c20_latest,__ATOMIC_ACQUIRE));
    if(!ok)panic("manet-gpu: c20 worker failed; preserve pinned service");
}
static void c20_start(void)
{
    thread_t thread;
    __atomic_store_n(&c20_ready,1,__ATOMIC_RELEASE);
    kern_return_t kr=kernel_thread_start(c20_worker,NULL,&thread);
    if(kr==KERN_SUCCESS)thread_deallocate(thread);
    else __atomic_store_n(&c20_ready,0,__ATOMIC_RELEASE);
    hakios_say("manet-gpu: c20 armed=%u\n",(unsigned)(kr==KERN_SUCCESS));
}
#endif
