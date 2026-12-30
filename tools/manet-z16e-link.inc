/* Request the normal 60 Hz interactive cadence from SpringBoard for the
 * first gesture. No layer writes, synthetic swaps or forced transactions.
 * The run loop retains the link until invalidation. Main queue only. */
static id ze_link;
static uint64_t ze_requested,ze_first_tick,ze_last_tick,ze_peak;
static unsigned ze_ticks;
static uint64_t ze_now(void){
    return mach_absolute_time()*clockL.numer/clockL.denom/1000;
}
static void ze_tick(id self,SEL cmd,id sender){
    (void)self;(void)cmd;
    if(sender!=ze_link)return;
    uint64_t now=ze_now();
    if(!ze_ticks)ze_first_tick=now;
    if(ze_last_tick && now-ze_last_tick>ze_peak)ze_peak=now-ze_last_tick;
    ze_ticks++;
    ze_last_tick=now;
}
static void ze_end_link(void *ctx){
    (void)ctx;
    if(!ze_link)return;
    ((void(*)(id,SEL))objc_msgSend)(ze_link,sel_registerName("invalidate"));
    ze_link=nil;
    say("manet-z16e: link start=%llu first=%llu last=%llu ticks=%u peak=%llu end=%llu\n",
         ze_requested,ze_first_tick,ze_last_tick,ze_ticks,ze_peak,ze_now());
}
static void ze_listen(void){
    static int token;
    SEL tick=sel_registerName("manetFirstGesture:");
    Class c=objc_allocateClassPair(objc_getClass("NSObject"),"ManetGestureClock16E",0);
    if(!c)return;
    if(!class_addMethod(object_getClass((id)c),tick,(IMP)ze_tick,"v@:@")){
        objc_disposeClassPair(c);return;
    }
    objc_registerClassPair(c);
    uint32_t rc=notify_register_dispatch("org.manet.gesture16e",&token,dispatch_get_main_queue(),^(int t){
        if(ze_requested)return;
        ze_requested=ze_now();
        notify_cancel(t);
        id loop=((id(*)(id,SEL))objc_msgSend)((id)objc_getClass("NSRunLoop"),sel_registerName("mainRunLoop"));
        if(!loop)return;
        ze_link=((id(*)(id,SEL,id,SEL))objc_msgSend)((id)objc_getClass("CADisplayLink"),
            sel_registerName("displayLinkWithTarget:selector:"),(id)c,tick);
        if(!ze_link)return;
        ((void(*)(id,SEL,long))objc_msgSend)(ze_link,sel_registerName("setPreferredFramesPerSecond:"),60);
        ((void(*)(id,SEL,id,id))objc_msgSend)(ze_link,sel_registerName("addToRunLoop:forMode:"),
                                               loop,(id)kCFRunLoopCommonModes);
        dispatch_after_f(dispatch_time(DISPATCH_TIME_NOW,1900000000LL),dispatch_get_main_queue(),NULL,ze_end_link);
    });
    say("manet-z16e: listen=%u\n",rc);
}
