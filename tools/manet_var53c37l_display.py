"""Time the main-loop commit window. No changes to touch or CA transaction ordering."""
OBS=r"""
struct TurnL { uint64_t woke,pre,end; unsigned n; };
static struct TurnL turnsL[16];
static unsigned busyL[16], seqL, lostL;
static const char *nameL;
static mach_timebase_info_data_t clockL;
static void emitL(void *ctx){
    struct TurnL *t=ctx;
    say("manet-c30: loop37 proc=%s n=%u wake=%llu pre=%llu done=%llu lost=%u\n",nameL,t->n,
        (unsigned long long)t->woke,(unsigned long long)t->pre,(unsigned long long)t->end,
        __atomic_load_n(&lostL,__ATOMIC_RELAXED));
    __atomic_store_n(&busyL[t-turnsL],0,__ATOMIC_RELEASE);
}
static void turnL(CFRunLoopObserverRef observer,CFRunLoopActivity act,void *context){
    (void)observer;
    static uint64_t wake,pre;
    uint64_t now=mach_absolute_time()*clockL.numer/clockL.denom/1000;
    if(act==kCFRunLoopAfterWaiting){wake=now;pre=0;return;}
    if(!context){pre=now;return;}
    uint64_t w=wake;
    wake=0;
    if(!w || pre<w || now<pre)return;
    unsigned n=++seqL;
    if(now-w<12000 && (n&31))return;
    unsigned slot=n&15;
    if(__atomic_exchange_n(&busyL[slot],1,__ATOMIC_ACQUIRE)){
        __atomic_fetch_add(&lostL,1,__ATOMIC_RELAXED);return;
    }
    turnsL[slot]=(struct TurnL){w,pre,now,n};
    dispatch_async_f(dispatch_get_global_queue(QOS_CLASS_UTILITY,0),&turnsL[slot],emitL);
}
static void beginL(void *arg){
    nameL=arg;
    if(mach_timebase_info(&clockL)!=KERN_SUCCESS || !clockL.denom)return;
    CFRunLoopObserverContext c={.info=(void*)1};
    CFRunLoopObserverRef obs[3]={
        CFRunLoopObserverCreate(NULL,kCFRunLoopAfterWaiting,true,LONG_MIN,turnL,NULL),
        CFRunLoopObserverCreate(NULL,kCFRunLoopBeforeWaiting,true,1999999,turnL,NULL),
        CFRunLoopObserverCreate(NULL,kCFRunLoopBeforeWaiting,true,2000001,turnL,&c)};
    for(unsigned i=0;i<3;i++)if(obs[i]){
        CFRunLoopAddObserver(CFRunLoopGetMain(),obs[i],kCFRunLoopCommonModes);
        CFRelease(obs[i]);
    }
    say("manet-c30: observe37 proc=%s\n",nameL);
}
"""
def display(s):
    # The RAM test uses sample=0. Do not run the separate delayed thread
    # suspension diagnostics during the animation measurement.
    i=s.index('/* Diagnostic build only: sample=0')
    j=s.index('static void\nsb_wake_posterboard',i)
    s=s[:i]+s[j:]
    i=s.index('sb_dump_xpc_tail("wake");')
    j=s.index('((void (*)(id, SEL, void (^)(void)))objc_msgSend)(service, prewarm',i)
    s=s[:i]+s[j:]
    i=s.index("/*\n * A SAMPLE of this process")
    j=s.index('__attribute__((constructor))',i)
    s=s[:i]+OBS+s[j:]
    for name,tag in [('SpringBoard','sb'),('backboardd','bb')]:
        k='rw_schedule_samples("'+name+'");'
        assert s.count(k)==1
        s=s.replace(k,'dispatch_async_f(dispatch_get_main_queue(),(void*)"'+tag+'",beginL);')
    return s
