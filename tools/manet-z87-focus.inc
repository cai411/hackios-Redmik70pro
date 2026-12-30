/* z86: do not run _initializeCollapsedView early. It also forwards appearance
 * callbacks. Only ask existing button controllers to load their own views. */
static Class c86_conn,c86_glass;
static unsigned c85_phase;
static unsigned c86_found,c86_count,c86_ready,c86_loaded,c86_skip,c86_stop;
static unsigned c86_init,c86_layout,c87_compact,c87_layout,c87_attach,c87_hook;
static uint64_t c87_view_us,c87_attach_us;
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
        if(loaded==1){
            c86_ready++;
            /* The collapsed control is a separate, lazily requested view.
             * Never move it or synthesize an appearance callback here. */
            uint64_t t=z23_now();
            id compact=c79_get(item,"buttonViewForCollapsedConnectivityModule");
            if(compact){
                c87_compact++;
                if(c79_bool(compact,"isHidden")==0 && !c79_get(compact,"window") &&
                   c86_idle(c60_closed,z23_clock.active,c79_ups,z23_now(),until) &&
                   c79_call(compact,"layoutIfNeeded"))c87_layout++;
            }
            c87_view_us+=z23_now()-t;
        }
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
static void (*c87_add_orig)(id,SEL,id,id,BOOL);
static void c87_add(id obj,SEL cmd,id list,id view,BOOL forward){
    uint64_t at=(c84_root && c85_phase)?z23_now():0;
    c87_add_orig(obj,cmd,list,view,forward);
    if(at){c87_attach++;c87_attach_us+=z23_now()-at;}
}
static void c86_observe(void){
    c86_conn=objc_getClass("CCUIConnectivityModuleViewController");
    c86_glass=objc_getClass("_TtC5UIKitP33_0A8B4DB961B57EBA158E8356A5AC0B1F19GlassGroupLayerView");
    SEL add=sel_registerName("_addViewControllers:withSuperview:forwardingAppearanceMethods:");
    Method m=c79_signature(c86_conn,add,"v@@B");
    if(m && !c87_hook && m!=class_getInstanceMethod(class_getSuperclass(c86_conn),add)){
        c87_add_orig=(__typeof__(c87_add_orig))method_getImplementation(m);
        method_setImplementation(m,(IMP)c87_add);
        c87_hook=1;
    }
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
static void c86_report(void){
    say("manet-z87c: compact=%u layouts=%u time=%llu hook=%u add=%u attach=%llu\n",
        c87_compact,c87_layout,(unsigned long long)c87_view_us,c87_hook,c87_attach,(unsigned long long)c87_attach_us);
    say("manet-z86: hook=%u found=%u buttons=%u ready=%u loaded=%u skip=%u stop=%u prep=%llu init=%u elapsed=%llu\n",
        c86_hook,c86_found,c86_count,c86_ready,c86_loaded,c86_skip,c86_stop,
        (unsigned long long)c86_prep_us,c86_init,(unsigned long long)c86_init_us);
    say("manet-z86g: tx=%u calls=%u changed=%u already=%u restored=%u depth=%u elapsed=%llu after=%u later=%llu\n",
        0u,c86_layout,0u,0u,0u,0u,
        (unsigned long long)c86_glass_us,c86_after,(unsigned long long)c86_after_us);
}
