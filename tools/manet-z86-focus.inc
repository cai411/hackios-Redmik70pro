/* z86: do not run _initializeCollapsedView early. It also forwards appearance
 * callbacks. Only ask existing button controllers to load their own views. */
static Class c86_conn,c86_glass,c86_tx;
static unsigned c85_phase;
extern void manet_z86_finally(void (^body)(void),void (^cleanup)(void));
static SEL c86_disabled,c86_disable;
static unsigned c86_found,c86_count,c86_ready,c86_loaded,c86_skip,c86_stop;
static unsigned c86_init,c86_layout,c86_muted,c86_already,c86_restored,c86_inside;
static uint64_t c86_prep_us,c86_init_us,c86_glass_us,c86_after_us;
static unsigned c86_after,c86_hook;
static int c86_idle(unsigned closed,unsigned active,unsigned ups,uint64_t now,uint64_t deadline){
    return !closed && !active && ups==3 && now && now<deadline;
}
static void c86_buttons(id vc,uint64_t until){
    if(c86_found || !c86_conn || object_getClass(vc)!=c86_conn)return;
    c86_found=1;
    uint64_t start=z23_now();
    if(!c86_idle(c60_closed,z23_clock.active,c79_ups,start,until) ||
       c79_bool(vc,"isViewLoaded")!=1 || c79_bool(vc,"isCollapsedViewInitialized")!=0 ||
       !c79_get(vc,"collapsedContainerView"))return;
    id buttons=c79_get(vc,"orderedButtonViewControllers");
    SEL at=sel_registerName("objectAtIndex:");
    unsigned n=c80_count(buttons);
    if(!n || n>12 || !c79_signature(object_getClass(buttons),at,"@Q"))return;
    c86_count=n;
    if(until>start+24000)until=start+24000;
    for(unsigned j=0;j<n;j++){
        if(!c86_idle(c60_closed,z23_clock.active,c79_ups,z23_now(),until)){
            c86_stop=1;break;
        }
        id item=((id(*)(id,SEL,unsigned long))objc_msgSend)(buttons,at,(unsigned long)j);
        int loaded=c79_bool(item,"isViewLoaded");
        if(loaded==1)c86_ready++;
        else if(loaded==0 && c79_call(item,"loadViewIfNeeded") &&
                c79_bool(item,"isViewLoaded")==1)c86_loaded++;
        else c86_skip++;
    }
    c86_prep_us=z23_now()-start;
}
static void (*c86_collapse_orig)(id,SEL);
static void c86_collapse(id obj,SEL cmd){
    uint64_t at=(c84_root && c85_phase)?z23_now():0;
    c86_collapse_orig(obj,cmd);
    if(at){c86_init++;c86_init_us+=z23_now()-at;}
}
static void (*c86_sub_orig)(id,SEL);
static void c86_sub(id obj,SEL cmd){
    int track=pthread_main_np() && !c60_closed && c79_ups==3 && c81_first && !c84_root;
    uint64_t at=track?z23_now():0;
    c86_sub_orig(obj,cmd);
    if(at){c86_after++;c86_after_us+=z23_now()-at;}
}
static void c86_observe(void){
    c86_conn=objc_getClass("CCUIConnectivityModuleViewController");
    c86_glass=objc_getClass("_TtC5UIKitP33_0A8B4DB961B57EBA158E8356A5AC0B1F19GlassGroupLayerView");
    Class meta=objc_getMetaClass("CATransaction");
    c86_disabled=sel_registerName("disableActions");
    c86_disable=sel_registerName("setDisableActions:");
    if(c79_signature(meta,c86_disabled,"B") && c79_signature(meta,c86_disable,"vB"))
        c86_tx=objc_getClass("CATransaction");
    /* Only replace implementations defined on these exact classes. */
#define C86_TIME(cls,key,fn,bit) do { \
    SEL sel=sel_registerName(key); Method m=c79_signature(cls,sel,"v"); \
    if(m && !(c86_hook&bit) && m!=class_getInstanceMethod(class_getSuperclass(cls),sel)){ \
        fn##_orig=(__typeof__(fn##_orig))method_getImplementation(m); \
        method_setImplementation(m,(IMP)fn);c86_hook|=bit; \
    } \
}while(0)
    C86_TIME(c86_conn,"_initializeCollapsedView",c86_collapse,1);
    C86_TIME(c86_glass,"layoutSubviews",c86_sub,2);
#undef C86_TIME
}
static int c86_target(unsigned root,unsigned interactive,unsigned phase,unsigned closed,
                      unsigned exact,unsigned inside){
    return root && interactive && !phase && !closed && exact && !inside;
}
static void c86_layout_glass(id obj,SEL cmd,void (*original)(id,SEL)){
    uint64_t at=z23_now();
    c86_layout++;c86_inside++;
    __block BOOL changed=NO;
    manet_z86_finally(^{
        if(c86_tx){
            if(((BOOL(*)(id,SEL))objc_msgSend)((id)c86_tx,c86_disabled))c86_already++;
            else {
                ((void(*)(id,SEL,BOOL))objc_msgSend)((id)c86_tx,c86_disable,YES);
                changed=YES;c86_muted++;
            }
        }
        original(obj,cmd);
    },^{
        if(changed){
            ((void(*)(id,SEL,BOOL))objc_msgSend)((id)c86_tx,c86_disable,NO);
            c86_restored++;
        }
        c86_inside--;c86_glass_us+=z23_now()-at;
    });
}
static void c86_report(void){
    say("manet-z86: hook=%u found=%u buttons=%u ready=%u loaded=%u skip=%u stop=%u prep=%llu init=%u elapsed=%llu\n",
        c86_hook,c86_found,c86_count,c86_ready,c86_loaded,c86_skip,c86_stop,
        (unsigned long long)c86_prep_us,c86_init,(unsigned long long)c86_init_us);
    say("manet-z86g: tx=%u calls=%u changed=%u already=%u restored=%u depth=%u elapsed=%llu after=%u later=%llu\n",
        !!c86_tx,c86_layout,c86_muted,c86_already,c86_restored,c86_inside,
        (unsigned long long)c86_glass_us,c86_after,(unsigned long long)c86_after_us);
}
