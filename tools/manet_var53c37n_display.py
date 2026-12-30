"""Request a bounded display link on SpringBoard's main run loop after release."""
LINK=r"""
static id linkN;
static uint64_t lastN, peakN, untilN, firstN;
static unsigned countN;
static void tickN(id self, SEL cmd, id link){
    (void)self;(void)cmd;(void)link;
    uint64_t now=mach_absolute_time()*clockL.numer/clockL.denom/1000;
    if(lastN && now-lastN>peakN)peakN=now-lastN;
    lastN=now;
    countN++;
}
static void stopN(void *arg){
    if((uintptr_t)arg!=untilN || !linkN)return;
    ((void(*)(id,SEL))objc_msgSend)(linkN,sel_registerName("invalidate"));
    linkN=nil;
    say("manet-c30: link37 start=%llu end=%llu ticks=%u peak=%llu\n",
        (unsigned long long)firstN,(unsigned long long)lastN,countN,(unsigned long long)peakN);
}
static void requestN(void){
    static Class target;
    SEL tick=sel_registerName("manetFrame37:");
    if(!target){
        Class c=objc_allocateClassPair(objc_getClass("NSObject"),"ManetFrame37",0);
        if(!c || !class_addMethod(object_getClass((id)c),tick,(IMP)tickN,"v@:@"))return;
        objc_registerClassPair(c);
        target=c;
    }
    if(!linkN){
        linkN=((id(*)(id,SEL,id,SEL))objc_msgSend)((id)objc_getClass("CADisplayLink"),
            sel_registerName("displayLinkWithTarget:selector:"),(id)target,tick);
        if(!linkN)return;
        ((void(*)(id,SEL,long))objc_msgSend)(linkN,sel_registerName("setPreferredFramesPerSecond:"),60);
        id loop=((id(*)(id,SEL))objc_msgSend)((id)objc_getClass("NSRunLoop"),sel_registerName("mainRunLoop"));
        peakN=lastN=countN=0;
        firstN=mach_absolute_time()*clockL.numer/clockL.denom/1000;
        ((void(*)(id,SEL,id,id))objc_msgSend)(linkN,sel_registerName("addToRunLoop:forMode:"),loop,(id)kCFRunLoopCommonModes);
    }
    ++untilN;
    dispatch_after_f(dispatch_time(DISPATCH_TIME_NOW,1600000000LL),dispatch_get_main_queue(),(void*)(uintptr_t)untilN,stopN);
}
"""
def display(s):
    a='static void beginL(void *arg){'
    b='nameL=arg;'
    k='if(t.type==HAKIOS_TOUCH_UP)\n                {\n                    touch_stats37'
    assert all(s.count(x)==1 for x in (a,b,k))
    s='#include <notify.h>\n'+s.replace(a,LINK+a)
    k2='if(mach_timebase_info(&clockL)!=KERN_SUCCESS || !clockL.denom)return;'
    assert s.count(k2)==1
    s=s.replace(k2,k2+r"""
    if(!strcmp(nameL,"sb")){
        int tokenN;
        uint32_t rc=notify_register_dispatch("org.manet.release37",&tokenN,dispatch_get_main_queue(),^(int t){(void)t; requestN();});
        say("manet-c30: listen37 rc=%u\n",rc);
    }""")
    return s.replace(k,k.replace('touch_stats37','notify_post("org.manet.release37");\n                    touch_stats37'))
