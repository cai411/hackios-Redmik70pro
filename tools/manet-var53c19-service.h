/* Board-private synchronous renderer. The service owns the probe, clock
 * votes, IRQ cookie, aliases and both pools until reboot. No foreign IOVAs. */
struct c19_service {
    struct b5f_state device;
    struct b53_ro platform;
    struct j5_power power;
    unsigned busy,online,done,failed;
};
static struct c19_service c19;
static void c19_install(struct b5f_state *a,struct j5_power *q)
{
    c19.platform=*a->p;
    c19.device=*a;
    c19.device.p=&c19.platform;
    c19.power=*q;
    __atomic_store_n(&c19.online,1,__ATOMIC_RELEASE);
}
static bool c19_idle(void)
{
    struct b5f_state *a=&c19.device;
    struct j5_power *q=&c19.power;
    if(!a->reset || !c15_retired || !c15_prepared || !f5_clean(a) || !j5_off(a) ||
       a->g[0x16000/4]!=1 || q->r[257]!=1 || !(q->r[4]&65536) || a->g[0x26c1c/4] ||
       a->bus[0] || a->h[16]!=232 || a->h[17]!=232 || a->h[28]!=28 || a->h[29]!=28 ||
       c53_result[1]!=69 || c53_result[193]!=68 || !y5_check())return false;
    if(!c16_warm)return c15a_guard(a,q) && !a->drained && !a->removed;
    return a->drained && a->removed && c17_guard(a,q,0,0x23,3,3);
}
/* Ticket is caller supplied. Refuse concurrent, repeated, skipped or
 * exhausted sequences before touching hardware. A device failure is sticky. */
static __attribute__((noinline)) bool c19_submit(unsigned ticket,uint32_t bg)
{
    unsigned unlocked=0;
    if(!__atomic_load_n(&c19.online,__ATOMIC_ACQUIRE) ||
       !__atomic_compare_exchange_n(&c19.busy,&unlocked,1,false,__ATOMIC_ACQUIRE,__ATOMIC_RELAXED))
        return false;
    struct b5f_state *a=&c19.device;
    bool ok=false;
    if(c19.failed || ticket!=c19.done+1 || ticket>4089 || bg<0xff000000u || bg>0xffffffe0u)
        goto out;
    hakios_say("manet-gpu: c19 submit=%u bg=%#x previous=%u\n",ticket,bg,c19.done);
    c19_color=bg;
    if(c19.done){
        if(!c19_idle() || (c16_warm && !c18_rebind(a,&c19.power)) ||
           !c16_restart(a,&c19.power))goto failed;
    }
    if(c16_warm!=ticket-1 || !c19_render(a,c19.power) || !c19_idle())goto failed;
    c19.done=ticket;
    ok=true;
    goto out;
failed:
    c19.failed=1;
out:
    __atomic_store_n(&c19.busy,0,__ATOMIC_RELEASE);
    return ok;
}
static __attribute__((noinline)) bool c19_client(void)
{
    const uint32_t bg[]={0xff112030u,0xff914060u,0xff3870a0u};
    for(unsigned i=0;i<3;i++){
        if(!c19_submit(i+1,bg[i]))return false;
        hakios_say("manet-gpu: c19 returned=%u busy=%u sleep=1 detached=%u\n",
            c19.done,c19.busy,c19.device.removed);
        if(c19_submit(i+1,bg[i]) || c19.busy || c19.failed || c19.done!=i+1)return false;
#ifndef B53_HOST
        /* Yield the boot thread between independent submissions. */
        static int idle_event;
        assert_wait_timeout((event_t)&idle_event,THREAD_UNINT,100,NSEC_PER_MSEC);
        thread_block(THREAD_CONTINUE_NULL);
#endif
        if(!c19_idle())return false;
        hakios_say("manet-gpu: c19 idle=%u duplicate_rejected=1 reset=1 gx_off=1\n",i+1);
    }
    return true;
}
