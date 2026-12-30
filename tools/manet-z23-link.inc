/* Single bounded display-link request. No forced redraws or synthetic swaps. */
#include "manet-z23-link-state.inc"
static struct z23_lease z23_clock;
static Class z23_target;
static SEL z23_selector;
static id z23_link;
static uint64_t z23_start,z23_first,z23_last,z23_peak,z23_down,z23_first_input;
static unsigned z23_ticks,z23_actions[6],z23_range;
static uint64_t z23_now(void){
    return mach_absolute_time()*clockL.numer/clockL.denom/1000;
}
static void z23_tick(id self,SEL selector,id link){
    (void)self;(void)selector;
    if(!link || link!=z23_link)return;
    uint64_t now=z23_now();
    if(!z23_ticks)z23_first=now;
    if(z23_last && now-z23_last>z23_peak)z23_peak=now-z23_last;
    if(z23_down && !z23_first_input)z23_first_input=now;
    z23_last=now;z23_ticks++;
}
static void z23_close(void *arg){
    unsigned gen=(unsigned)(uintptr_t)arg;
    if(!z23_link || z23_clock.generation!=gen)return;
    uint64_t now=z23_now();
    if(!z23_due(&z23_clock,gen,now)){
        dispatch_after_f(dispatch_time(DISPATCH_TIME_NOW,(int64_t)(z23_clock.until-now)*1000),
                         dispatch_get_main_queue(),arg,z23_close);
        return;
    }
    ((void(*)(id,SEL))objc_msgSend)(z23_link,sel_registerName("invalidate"));
    z23_link=nil;z23_clock.active=0;z23_clock.until=0;
    say("manet-z23w: link start=%llu down=%llu tick=%llu first=%llu last=%llu end=%llu n=%u peak=%llu range=%u\n",
        z23_start,z23_down,z23_first_input,z23_first,z23_last,now,z23_ticks,z23_peak,z23_range);
    say("manet-z23w: requests warm=%u drag=%u down=%u move=%u up=%u\n",
        z23_actions[1],z23_actions[2],z23_actions[3],z23_actions[4],z23_actions[5]);
}
static void z23_signal(unsigned action){
    uint64_t now=z23_now();
    unsigned gen=z23_renew(&z23_clock,action,now);
    if(!gen)return;
    if(!z23_link){
        if(action==Z23_UP)return;
        id loop=((id(*)(id,SEL))objc_msgSend)((id)objc_getClass("NSRunLoop"),sel_registerName("mainRunLoop"));
        id link=loop?((id(*)(id,SEL,id,SEL))objc_msgSend)((id)objc_getClass("CADisplayLink"),
            sel_registerName("displayLinkWithTarget:selector:"),(id)z23_target,z23_selector):nil;
        if(!link){z23_clock.active=0;say("manet-z23w: no link\n");return;}
        z23_start=now;z23_down=z23_first_input=z23_last=z23_peak=z23_first=0;
        z23_ticks=0;memset(z23_actions,0,sizeof(z23_actions));
        z23_link=link;
        SEL range=sel_registerName("setPreferredFrameRateRange:");
        z23_range=class_respondsToSelector(object_getClass(link),range);
        if(z23_range){
            /* Same C ABI as the SDK's CAFrameRateRange. */
            typedef struct {float min,max,target;} Z23Range;
            ((void(*)(id,SEL,Z23Range))objc_msgSend)(link,range,(Z23Range){60,60,60});
        }else{
            ((void(*)(id,SEL,long))objc_msgSend)(link,sel_registerName("setPreferredFramesPerSecond:"),60);
        }
        ((void(*)(id,SEL,id,id))objc_msgSend)(link,sel_registerName("addToRunLoop:forMode:"),
                                               loop,(id)kCFRunLoopCommonModes);
    }
    z23_actions[action]++;
    if(action==Z23_DOWN){z23_down=now;z23_first_input=0;}
    dispatch_after_f(dispatch_time(DISPATCH_TIME_NOW,(int64_t)(z23_clock.until-now)*1000),
                     dispatch_get_main_queue(),(void*)(uintptr_t)gen,z23_close);
}
static void z23_listen(void){
    static int tokens[5];
    z23_selector=sel_registerName("manetTick23:");
    z23_target=objc_allocateClassPair(objc_getClass("NSObject"),"ManetDisplayClock23",0);
    if(!z23_target)return;
    if(!class_addMethod(object_getClass((id)z23_target),z23_selector,(IMP)z23_tick,"v@:@")){
        objc_disposeClassPair(z23_target);return;
    }
    objc_registerClassPair(z23_target);
    const char *names[]={"org.manet.warm16f","org.manet.drag16f","org.manet.down23",
                         "org.manet.move23","org.manet.up23"};
    unsigned failures=0;
    for(unsigned i=0;i<5;i++){
        unsigned action=i+1;
        if(notify_register_dispatch(names[i],&tokens[i],dispatch_get_main_queue(),
            ^(int token){(void)token;z23_signal(action);}))failures|=1u<<i;
    }
    say("manet-z23w: listener_failures=%u\n",failures);
}
static void zf_prepare_drag(void *unused){
    (void)unused;notify_post("org.manet.drag16f");
}
