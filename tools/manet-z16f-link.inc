/* Two additional main-runloop requests. Ticks observe delivery only.
 * Stop the warmup at DOWN and bound both links even if the gesture aborts. */
struct zf_cadence {
    id link;
    uint64_t start,first,last,peak;
    unsigned ticks,closed;
};
static struct zf_cadence zf_clocks[2];
static Class zf_target;
static SEL zf_selector;
static void zf_tick(id self,SEL cmd,id sender){
    (void)self;(void)cmd;
    for(unsigned j=0;j<2;j++){
        struct zf_cadence *a=&zf_clocks[j];
        if(!sender || a->link!=sender)continue;
        uint64_t now=ze_now();
        if(!a->ticks)a->first=now;
        if(a->last && now-a->last>a->peak)a->peak=now-a->last;
        a->last=now;a->ticks++;
    }
}
static void zf_end(void *p){
    struct zf_cadence *a=p;
    if(a->closed)return;
    a->closed=1;
    if(a->link)((void(*)(id,SEL))objc_msgSend)(a->link,sel_registerName("invalidate"));
    a->link=nil;
    say("manet-z16f: link %u %llu %llu %llu %u %llu %llu\n",
        (unsigned)(a-zf_clocks),a->start,a->first,a->last,a->ticks,a->peak,ze_now());
}
static void zf_begin(void *p){
    struct zf_cadence *a=p;
    if(a->closed || a->start)return;
    a->start=ze_now();
    id loop=((id(*)(id,SEL))objc_msgSend)((id)objc_getClass("NSRunLoop"),sel_registerName("mainRunLoop"));
    if(!loop){zf_end(a);return;}
    a->link=((id(*)(id,SEL,id,SEL))objc_msgSend)((id)objc_getClass("CADisplayLink"),
        sel_registerName("displayLinkWithTarget:selector:"),(id)zf_target,zf_selector);
    if(!a->link){zf_end(a);return;}
    ((void(*)(id,SEL,long))objc_msgSend)(a->link,sel_registerName("setPreferredFramesPerSecond:"),60);
    ((void(*)(id,SEL,id,id))objc_msgSend)(a->link,sel_registerName("addToRunLoop:forMode:"),
                                           loop,(id)kCFRunLoopCommonModes);
    dispatch_after_f(dispatch_time(DISPATCH_TIME_NOW,a==zf_clocks?5500000000LL:1750000000LL),
                     dispatch_get_main_queue(),a,zf_end);
}
static void zf_listen(void){
    static int t0,t1,t2;
    zf_selector=sel_registerName("manetInteractiveTick:");
    zf_target=objc_allocateClassPair(objc_getClass("NSObject"),"ManetGestureClock16F",0);
    if(!zf_target)return;
    if(!class_addMethod(object_getClass((id)zf_target),zf_selector,(IMP)zf_tick,"v@:@")){
        objc_disposeClassPair(zf_target);return;
    }
    objc_registerClassPair(zf_target);
    dispatch_queue_t q=dispatch_get_main_queue();
    uint32_t rc=notify_register_dispatch("org.manet.warm16f",&t0,q,^(int t){
        notify_cancel(t);zf_begin(&zf_clocks[0]);
    });
    rc|=notify_register_dispatch("org.manet.gesture16e",&t1,q,^(int t){
        notify_cancel(t);zf_end(&zf_clocks[0]);
    });
    rc|=notify_register_dispatch("org.manet.drag16f",&t2,q,^(int t){
        notify_cancel(t);zf_begin(&zf_clocks[1]);
    });
    say("manet-z16f: listen=%u\n",rc);
}
static void zf_prepare_drag(void *p){
    (void)p;notify_post("org.manet.drag16f");
}
