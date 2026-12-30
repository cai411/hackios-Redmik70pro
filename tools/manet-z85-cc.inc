/* Run once between right swipe and pull-down. Use only the existing
 * controller. Do not present, activate, dismiss, or change gesture state. */
static unsigned c79_ups,c79_armed,c79_status,c79_warm,c79_views,c79_was,c79_hook;
static uint64_t c79_start,c79_end,c79_cpu_us,c79_layout,c79_pages;
struct c79_time { unsigned n; uint64_t first,total,peak; };
static struct c79_time c79_times[31];
/* Only count a covered interval once, even if a callback invokes another
 * measured callback. Per-method totals still include nested calls. */
static unsigned c81_inside,c81_level,c81_n[31];
static uint64_t c81_span[31],c81_union;
/* Inclusive ranges may be nested. Charge time to the deepest
 * observed callback and verify the sum against the outer intervals. */
static uint64_t c83_children[32],c83_self[31];
static unsigned c83_overflow;
static uint64_t c84_at[31],c84_peak[31];
static uint64_t c81_enter(void){
    if(!pthread_main_np() || c60_closed)return 0;
    uint64_t t=z23_now();
    if(t && c81_inside){
        if(c81_level<32)c83_children[c81_level]=0;else c83_overflow=1;
        c81_level++;
    }
    return t;
}
static void (*c79_pan_orig)(id,SEL,id);
static void (*c79_present_orig)(id,SEL,BOOL,BOOL);
static void (*c79_load_orig)(id,SEL);
static void (*c79_module_orig)(id,SEL);
static void c79_record(unsigned i,uint64_t at){
    if(!at || c60_closed)return;
    struct c79_time *r=c79_times+i;
    uint64_t dt=z23_now()-at;
    if(i && c81_inside && c81_level){
        if(!c81_n[i] || dt>c84_peak[i]){c84_at[i]=at;c84_peak[i]=dt;}
        c81_n[i]++;c81_span[i]+=dt;
        if(!--c81_level)c81_union+=dt;
        if(!c83_overflow){
            if(c83_children[c81_level]>dt)c83_overflow=1;
            else c83_self[i]+=dt-c83_children[c81_level];
            if(c81_level)c83_children[c81_level-1]+=dt;
        }
    }
    if(!r->n++)r->first=at;
    r->total+=dt;
    if(dt>r->peak)r->peak=dt;
}
static unsigned c81_sources;
static void c81_start_event(void){
    if(c79_ups!=3 || c81_first || c60_closed)return;
    c81_inside=1;c81_level=c81_sources=0;c81_union=0;
    c83_overflow=0;memset(c83_self,0,sizeof(c83_self));
    memset(c81_n,0,sizeof(c81_n));memset(c81_span,0,sizeof(c81_span));
}
static void c81_end_event(struct c60_row *r){
    if(!c81_inside)return;
    c81_inside=0;
    if(!c81_sources || c81_level || c60_closed){
        c81_union=0;memset(c81_n,0,sizeof(c81_n));return;
    }
    c81_first=r->start;c81_return=r->end;
}
static void c79_pan(id self,SEL cmd,id gr){
    uint64_t t=pthread_main_np()?z23_now():0;
    if(t && c81_inside)c81_sources|=1;
    c79_pan_orig(self,cmd,gr);c79_record(0,t);
}
/* No retained UI references. Only identify the actual root on the
 * presenting thread during the marked event. */
static _Thread_local id c84_root;
static _Thread_local unsigned c85_interactive;
static unsigned c85_attempt,c85_wrap,c85_animated,c85_called,c85_hooks;
static Class c85_ui;
static SEL c85_without;
static id c84_view(id);
static void c79_present(id self,SEL cmd,BOOL a,BOOL b){
    uint64_t t=c81_enter();
    id saved=c84_root;
    if(t && c81_inside)c84_root=c84_view(self);
    unsigned prior=c85_interactive;c85_interactive=!!b;
    c79_present_orig(self,cmd,a,b);c85_interactive=prior;
    c84_root=saved;c79_record(1,t);
}
static void c79_load(id self,SEL cmd){
    uint64_t t=c81_enter();
    c79_load_orig(self,cmd);c79_record(2,t);
}
static void c79_module(id self,SEL cmd){
    uint64_t t=c81_enter();
    c79_module_orig(self,cmd);c79_record(3,t);
}
static Method c79_signature(Class cls,SEL sel,const char *types){
    Method m=cls?class_getInstanceMethod(cls,sel):NULL;
    if(!m || method_getNumberOfArguments(m)!=strlen(types)+1)return NULL;
    char type[48]={0};
    method_getReturnType(m,type,sizeof(type));
    if(type[0]!=types[0])return NULL;
    for(unsigned i=1;types[i];i++){
        method_getArgumentType(m,i+1,type,sizeof(type));
        if(type[0]!=types[i])return NULL;
    }
    return m;
}
static id c79_get(id obj,const char *key){
    SEL sel=sel_registerName(key);
    if(!obj || !c79_signature(object_getClass(obj),sel,"@"))return nil;
    return ((id(*)(id,SEL))objc_msgSend)(obj,sel);
}
static int c79_bool(id obj,const char *key){
    SEL sel=sel_registerName(key);
    if(!obj || !c79_signature(object_getClass(obj),sel,"B"))return -1;
    return !!((BOOL(*)(id,SEL))objc_msgSend)(obj,sel);
}
static int c79_call(id obj,const char *key){
    SEL sel=sel_registerName(key);
    if(!obj || !c79_signature(object_getClass(obj),sel,"v"))return 0;
    ((void(*)(id,SEL))objc_msgSend)(obj,sel);return 1;
}

/* Only operate on the existing, hidden hierarchy after checking presentation
 * state. Leave transition, visibility and gesture dependencies to the OS. */
static uint64_t c80_query,c80_layout;
static unsigned c80_items,c80_recognizers,c80_headers,c80_controllers;
static unsigned c80_count(id obj){
    if(!obj || !c79_signature(object_getClass(obj),sel_registerName("count"),"Q"))return 0;
    unsigned long n=((unsigned long(*)(id,SEL))objc_msgSend)(obj,sel_registerName("count"));
    return n>4096?0:(unsigned)n;
}
static void c80_walk(id vc,unsigned depth,uint64_t deadline){
    if(!vc || !depth || c80_controllers>=96 || z23_now()>=deadline)return;
    c80_controllers++;
    id view=c79_get(vc,"viewIfLoaded");
    if(view && c79_call(view,"layoutIfNeeded"))c80_items++;
    id list=c79_get(vc,"childViewControllers");
    unsigned n=c80_count(list);
    SEL at=sel_registerName("objectAtIndex:");
    if(!n || !c79_signature(object_getClass(list),at,"@Q"))return;
    for(unsigned i=0;i<n && c80_controllers<96 && z23_now()<deadline;i++){
        id child=((id(*)(id,SEL,unsigned long))objc_msgSend)(list,at,(unsigned long)i);
        c80_walk(child,depth-1,deadline);
    }
}
static id c84_view(id obj){return c79_get(obj,"viewIfLoaded");}
/* z84 found no pending layouts in the hidden tree. Keep the original
 * counters at zero and don't traverse 243 clean layers again. */
static unsigned c83_seen,c83_candidates,c83_dirty,c83_display,c83_stop;
static uint64_t c83_prepare_us;
static void c80_prepare(id root,id page){
    uint64_t t=z23_now();
    id items=c79_get(page,"queryAllTopLevelBlockingGestureRecognizers");
    c80_recognizers=c80_count(items);
    c80_query=z23_now()-t;
    t=z23_now();
    const char *views[]={"overlayHeaderView","overlayHeaderBackgroundView","moduleContainerView"};
    for(unsigned i=0;i<3;i++){
        id view=c79_get(root,views[i]);
        if(view && c79_call(view,"layoutIfNeeded"))c80_headers++;
    }
    c80_walk(page,7,t+50000);
    c80_layout=z23_now()-t;

}
static void (*c80_op4_orig)(id,SEL);
static void c80_op4(id obj,SEL cmd){
    uint64_t at=c81_enter();
    c80_op4_orig(obj,cmd);c79_record(4,at);
}
static void (*c80_op5_orig)(id,SEL);
static void c80_op5(id obj,SEL cmd){
    uint64_t at=c81_enter();
    c80_op5_orig(obj,cmd);c79_record(5,at);
}
static void (*c80_op6_orig)(id,SEL);
static void c80_op6(id obj,SEL cmd){
    uint64_t at=c81_enter();
    c80_op6_orig(obj,cmd);c79_record(6,at);
}
static void (*c80_op7_orig)(id,SEL);
static void c80_op7(id obj,SEL cmd){
    uint64_t at=c81_enter();
    c80_op7_orig(obj,cmd);c79_record(7,at);
}
static void (*c80_op8_orig)(id,SEL);
static void c80_op8(id obj,SEL cmd){
    uint64_t at=c81_enter();
    c80_op8_orig(obj,cmd);c79_record(8,at);
}
static void (*c80_op9_orig)(id,SEL);
static void c80_op9(id obj,SEL cmd){
    uint64_t at=c81_enter();
    c80_op9_orig(obj,cmd);c79_record(9,at);
}
static void (*c80_op10_orig)(id,SEL);
static void c80_op10(id obj,SEL cmd){
    uint64_t at=c81_enter();
    if(at && c81_inside)c81_sources|=2;
    c80_op10_orig(obj,cmd);c79_record(10,at);
}
static void (*c80_op11_orig)(id,SEL);
static void c80_op11(id obj,SEL cmd){
    uint64_t at=c81_enter();
    c80_op11_orig(obj,cmd);c79_record(11,at);
}
static void (*c80_op12_orig)(id,SEL);
static void c80_op12(id obj,SEL cmd){
    uint64_t at=c81_enter();
    c80_op12_orig(obj,cmd);c79_record(12,at);
}
static void (*c80_op13_orig)(id,SEL);
static void c80_op13(id obj,SEL cmd){
    uint64_t at=c81_enter();
    c80_op13_orig(obj,cmd);c79_record(13,at);
}
static void (*c80_op14_orig)(id,SEL);
static void c80_op14(id obj,SEL cmd){
    uint64_t at=c81_enter();
    c80_op14_orig(obj,cmd);c79_record(14,at);
}
/* Use a typed wrapper only if the runtime encoding matches. In
 * particular, neither of these methods is assumed to return void. */
static id (*c83_uuid_orig)(id,SEL,BOOL,BOOL);
static id c83_uuid(id obj,SEL cmd,BOOL a,BOOL b){
    uint64_t at=c81_enter();
    id saved=c84_root;
    if(at && c81_inside)c84_root=c84_view(obj);
    unsigned prior=c85_interactive;c85_interactive=!!b;
    id r=c83_uuid_orig(obj,cmd,a,b);c85_interactive=prior;
    c84_root=saved;
    c79_record(1,at);return r;
}
static id (*c83_prepare_orig)(id,SEL);
static id c83_prepare(id obj,SEL cmd){
    uint64_t at=c81_enter();
    id r=c83_prepare_orig(obj,cmd);
    c79_record(8,at);return r;
}
static void (*c83_op15_orig)(id,SEL);
static void c83_op15(id obj,SEL cmd){
    uint64_t at=c81_enter();
    c83_op15_orig(obj,cmd);c79_record(15,at);
}
static void (*c83_op16_orig)(id,SEL,BOOL x0);
static void c83_op16(id obj,SEL cmd,BOOL x0){
    uint64_t at=c81_enter();
    c83_op16_orig(obj,cmd,x0);c79_record(16,at);
}
static void (*c83_op17_orig)(id,SEL,BOOL x0);
static void c83_op17(id obj,SEL cmd,BOOL x0){
    uint64_t at=c81_enter();
    c83_op17_orig(obj,cmd,x0);c79_record(17,at);
}
static void (*c83_op18_orig)(id,SEL,long long x0);
static void c83_op18(id obj,SEL cmd,long long x0){
    uint64_t at=c81_enter();
    c83_op18_orig(obj,cmd,x0);c79_record(18,at);
}
static void (*c83_op19_orig)(id,SEL,id x0);
static void c83_op19(id obj,SEL cmd,id x0){
    uint64_t at=c81_enter();
    c83_op19_orig(obj,cmd,x0);c79_record(19,at);
}
static void (*c83_op20_orig)(id,SEL,BOOL x0);
static void c83_op20(id obj,SEL cmd,BOOL x0){
    uint64_t at=c81_enter();
    c83_op20_orig(obj,cmd,x0);c79_record(20,at);
}
static void (*c83_op21_orig)(id,SEL,id x0,long long x1);
static void c83_op21(id obj,SEL cmd,id x0,long long x1){
    uint64_t at=c81_enter();
    c83_op21_orig(obj,cmd,x0,x1);c79_record(21,at);
}
/* Scope these counters to the first presentation. Class objects live
 * for the process lifetime; never retain child objects across calls.
 * A single nesting stack charges each us to exactly one observed call. */
struct c85_bucket {Class cls;unsigned kind,count,repeat;uint64_t self,peak;};
struct c85_mark {uint64_t at,nested;unsigned slot;};
static struct c85_mark c85_stack[64];
static struct c85_bucket c85_bins[96];
static uintptr_t c85_views[128];
static unsigned c85_size,c85_depth,c85_drop,c85_nviews,c85_phase;
static unsigned c85_begin(unsigned kind,Class cls,uintptr_t token){
    if(!cls || c85_depth>=64){c85_drop++;return 0;}
    unsigned i=0;
    while(i<c85_size && (c85_bins[i].kind!=kind || c85_bins[i].cls!=cls))i++;
    if(i==c85_size){
        if(i>=96){c85_drop++;return 0;}
        c85_size++;c85_bins[i].kind=kind;c85_bins[i].cls=cls;
    }
    if(token){
        unsigned j=0;
        for(;j<c85_nviews;j++)if(c85_views[j]==token)break;
        if(j<c85_nviews)c85_bins[i].repeat++;
        else if(j<128)c85_views[c85_nviews++]=token;
    }
    c85_stack[c85_depth++]=(struct c85_mark){z23_now(),0,i};
    return c85_depth;
}
static void c85_end(unsigned mark){
    if(!mark)return;
    if(mark!=c85_depth){c85_drop++;return;}
    struct c85_mark r=c85_stack[--c85_depth];
    uint64_t dt=z23_now()-r.at;
    if(c85_depth)c85_stack[c85_depth-1].nested+=dt;
    struct c85_bucket *b=c85_bins+r.slot;
    if(r.nested>dt){c85_drop++;return;}
    b->count++;b->self+=dt-r.nested;
    if(dt>b->peak)b->peak=dt;
}
static int c85_should_wrap(unsigned start,unsigned interactive,unsigned active,unsigned available,unsigned used){
    return start && interactive && active && available && !used;
}
static void (*c85_appear_orig)(id,SEL,BOOL,BOOL);
static void c85_appear(id obj,SEL cmd,BOOL appears,BOOL animated){
    unsigned m=(c84_root && c85_phase && appears)?c85_begin(1,object_getClass(obj),0):0;
    c85_appear_orig(obj,cmd,appears,animated);
    if(m)c85_end(m);
}
static void (*c85_finish_orig)(id,SEL);
static void c85_finish(id obj,SEL cmd){
    unsigned m=(c84_root && c85_phase)?c85_begin(2,object_getClass(obj),0):0;
    c85_finish_orig(obj,cmd);
    if(m)c85_end(m);
}
static void (*c84_op22_orig)(id,SEL,BOOL x0);
static void c84_op22(id obj,SEL cmd,BOOL x0){
    uint64_t at=(obj==c84_root)?c81_enter():0;
    c84_op22_orig(obj,cmd,x0);if(at)c79_record(22,at);
}
static void (*c84_op23_orig)(id,SEL);
static void c84_op23(id obj,SEL cmd){
    uint64_t at=(obj==c84_root)?c81_enter():0;
    unsigned m=(c84_root && obj!=c84_root)?c85_begin(c85_phase?4:3,object_getClass(obj),(uintptr_t)obj):0;
    c84_op23_orig(obj,cmd);
    if(m)c85_end(m);
    if(at)c79_record(23,at);
}
static void (*c84_op24_orig)(id,SEL,id x0);
static void c84_op24(id obj,SEL cmd,id x0){
    uint64_t at=(c84_root!=nil)?c81_enter():0;
    c84_op24_orig(obj,cmd,x0);if(at)c79_record(24,at);
}
static void (*c84_op25_orig)(id,SEL,id x0,id x1);
static void c84_op25(id obj,SEL cmd,id x0,id x1){
    uint64_t at=(c84_root!=nil)?c81_enter():0;
    c84_op25_orig(obj,cmd,x0,x1);if(at)c79_record(25,at);
}
static void (*c84_op26_orig)(id,SEL);
static void c84_op26(id obj,SEL cmd){
    uint64_t at=(c84_root!=nil)?c81_enter():0;
    c84_op26_orig(obj,cmd);if(at)c79_record(26,at);
}
static void (*c84_op27_orig)(id,SEL,BOOL x0,BOOL x1);
static void c84_op27(id obj,SEL cmd,BOOL x0,BOOL x1){
    uint64_t at=(c84_root!=nil)?c81_enter():0;
    if(!at){c84_op27_orig(obj,cmd,x0,x1);return;}
    unsigned wrap=c85_should_wrap(x0,c85_interactive,c81_inside && !c60_closed,
                                   c85_ui && c85_without,c85_attempt);
    c85_phase++;
    if(x0){c85_attempt++;c85_animated=!!x1;}
    if(wrap){
        c85_wrap++;
        void (^work)(void)=^{
            c85_called++;
            c84_op27_orig(obj,cmd,x0,x1);
        };
        ((void(*)(id,SEL,void(^)(void)))objc_msgSend)((id)c85_ui,c85_without,work);
    }else c84_op27_orig(obj,cmd,x0,x1);
    c85_phase--;c79_record(27,at);
}
static void (*c84_op28_orig)(id,SEL,id x0);
static void c84_op28(id obj,SEL cmd,id x0){
    uint64_t at=(c84_root!=nil)?c81_enter():0;
    c84_op28_orig(obj,cmd,x0);if(at)c79_record(28,at);
}
static void (*c84_op29_orig)(id,SEL,id x0);
static void c84_op29(id obj,SEL cmd,id x0){
    uint64_t at=(c84_root!=nil)?c81_enter():0;
    c84_op29_orig(obj,cmd,x0);if(at)c79_record(29,at);
}
static void (*c84_op30_orig)(id,SEL,id x0,id x1);
static void c84_op30(id obj,SEL cmd,id x0,id x1){
    uint64_t at=(c84_root!=nil)?c81_enter():0;
    c84_op30_orig(obj,cmd,x0,x1);if(at)c79_record(30,at);
}
static void c79_observe(void){
#define WATCH79(i,clsname,key,types,fn) do { \
    Class cls=(i==24)?objc_getMetaClass(clsname):objc_getClass(clsname); SEL cmd=sel_registerName(key); \
    Method m=c79_signature(cls,cmd,types); \
    if(m && !(c79_hook&(1u<<i))){ \
        fn##_orig=(__typeof__(fn##_orig))method_getImplementation(m); \
        if(!class_addMethod(cls,cmd,(IMP)fn,method_getTypeEncoding(m)))method_setImplementation(m,(IMP)fn); \
        c79_hook|=1u<<i; \
    } \
}while(0)
    WATCH79(0,"SBControlCenterController","_handleStatusBarPullDownGesture:","v@",c79_pan);
    WATCH79(1,"CCUIMainViewController","_beginPresentationAnimated:interactive:","vBB",c79_present);
    WATCH79(2,"CCUIMainViewController","loadView","v",c79_load);
    WATCH79(3,"CCUIContentModuleContainerViewController","loadView","v",c79_module);
    WATCH79(4,"CCUIMainViewController","_becomeActive","v",c80_op4);
    WATCH79(5,"CCUIMainViewController","_setupPanGestureFailureRequirements","v",c80_op5);
    WATCH79(6,"CCUIMainViewController","_updateAskToAirDropModuleVisibility","v",c80_op6);
    WATCH79(7,"CCUIMainViewController","_updateSensorActivityStatusForHeaderPocketView","v",c80_op7);
    WATCH79(8,"CCUIOverlayStatusBarPresentationProvider","prepareForPresentation","v",c80_op8);
    WATCH79(9,"CCUIOverlayStatusBarPresentationProvider","_setUpStretchSources","v",c80_op9);
    WATCH79(10,"SBControlCenterController","_willPresent","v",c80_op10);
    WATCH79(11,"CCUIContentModuleContainerViewController","willBecomeActive","v",c80_op11);
    WATCH79(12,"CCUIContentModuleContainerViewController","viewWillLayoutSubviews","v",c80_op12);
    WATCH79(13,"CCUIMainViewController","viewWillLayoutSubviews","v",c80_op13);
    WATCH79(14,"CCUIOverlayStatusBarPresentationProvider","layoutViews","v",c80_op14);
    WATCH79(15,"SBControlCenterController","_willBeginTransition","v",c83_op15);
    WATCH79(16,"CCUIContentModuleContainerViewController","viewWillAppear:","vB",c83_op16);
    WATCH79(17,"CCUIContentModuleContainerViewController","viewDidAppear:","vB",c83_op17);
    WATCH79(18,"CCUIMainViewController","setPresentationState:","vq",c83_op18);
    WATCH79(19,"CCUIMainViewController","setTransitionState:","v@",c83_op19);
    WATCH79(20,"CCUIMainViewController","_setPresentationPanGestureActive:","vB",c83_op20);
    WATCH79(21,"SBControlCenterController","controlCenterViewController:didChangePresentationState:","v@q",c83_op21);
    WATCH79(1,"CCUIMainViewController","_beginPresentationAnimated:interactive:","@BB",c83_uuid);
    WATCH79(8,"CCUIOverlayStatusBarPresentationProvider","prepareForPresentation","@",c83_prepare);
    WATCH79(22,"UIView","setHidden:","vB",c84_op22);
    WATCH79(23,"UIView","layoutIfNeeded","v",c84_op23);
    WATCH79(24,"UIView","performWithoutAnimation:","v@",c84_op24);
    WATCH79(25,"CCUIAnimationRunner","runAnimationBatch:withCompletionBlock:","v@@",c84_op25);
    WATCH79(26,"CCUIStatusBar","prepareForPresentation","v",c84_op26);
    WATCH79(27,"CCUIMainViewController","ccui_safelyBeginAppearanceTransitionForChildViewControllers:animated:","vBB",c84_op27);
    WATCH79(28,"CCUIMainViewController","enumerateOverlayModuleViewsWithBlock:","v@",c84_op28);
    WATCH79(29,"CCUIMainViewController","enumerateOverlayModuleContentContainerViewsWithBlock:","v@",c84_op29);
    WATCH79(30,"CCUIAnimationRunner","additivelyRunAnimationBatch:withCompletionBlock:","v@@",c84_op30);
#undef WATCH79
    c85_ui=objc_getClass("UIView");
    SEL noanim=sel_registerName("performWithoutAnimation:");
    Method block=c79_signature(objc_getMetaClass("UIView"),noanim,"v@");
    char arg[32]={0};
    if(block)method_getArgumentType(block,2,arg,sizeof(arg));
    if(!strcmp(arg,"@?"))c85_without=noanim;
#define WATCH85(bit,key,types,fn) do { \
    Class cls=objc_getClass("UIViewController");SEL cmd=sel_registerName(key); \
    Method m=c79_signature(cls,cmd,types); \
    if(m && !(c85_hooks&bit)){ \
        fn##_orig=(__typeof__(fn##_orig))method_getImplementation(m); \
        if(!class_addMethod(cls,cmd,(IMP)fn,method_getTypeEncoding(m)))method_setImplementation(m,(IMP)fn); \
        c85_hooks|=bit; \
    } \
}while(0)
    WATCH85(1,"beginAppearanceTransition:animated:","vBB",c85_appear);
    WATCH85(2,"endAppearanceTransition","v",c85_finish);
#undef WATCH85
}
static int c79_view(id vc,unsigned bit){
    if(!vc)return 0;
    int loaded=c79_bool(vc,"isViewLoaded");
    if(loaded<0)return 0;
    if(loaded)c79_was|=bit;
    if(!loaded && !c79_call(vc,"loadViewIfNeeded"))return 0;
    id view=c79_get(vc,"viewIfLoaded");
    if(!view)return 0;
    c79_views|=bit;
    uint64_t now=z23_now();
    c79_call(view,"layoutIfNeeded");
    c79_layout+=z23_now()-now;
    return 1;
}
extern int manet_z79_protected(void (*fn)(void));
static void c79_prepare_ui(void){
            c79_observe();
            id coord=c79_get((id)objc_getClass("SBControlCenterCoordinator"),"sharedInstanceIfExists");
            id ctrl=c79_get(coord,"embeddedDisplayControlCenterController");
            if(!ctrl)ctrl=c79_get(coord,"_mostPresentableControlCenterController");
            c79_status=!coord?2:!ctrl?3:4;
            if(ctrl && !c79_bool(ctrl,"isVisible") && !c79_bool(ctrl,"isPresentedOrDismissing")){
                id root=c79_get(ctrl,"viewController");
                c79_status=root?6:5;
                if(c79_view(root,1)){
                    c79_status=7;
                    uint64_t t=z23_now();
                    id page=c79_get(root,"pagingViewController");
                    if(page && c79_view(page,2))c79_status=8;
                    c79_pages=z23_now()-t;
                    if(c79_status==8)c80_prepare(root,page);
                }
            }
 }
static void c79_prepare(void *unused){
    (void)unused;
    if(c60_closed || !pthread_main_np() || z23_clock.active || c79_ups!=3 ||
       z23_now()-c79_end>1100000){c79_status=1;return;}
    c79_start=z23_now();uint64_t cpu=c78_cpu();
    if(!manet_z79_protected(c79_prepare_ui))c79_status=9;
    c79_end=z23_now();uint64_t end=c78_cpu();
    c79_cpu_us=cpu && end>=cpu?end-cpu:0;
    c79_warm=c79_times[3].n;
}
static void c79_after_up(void){
    if(++c79_ups!=3 || c79_armed || c60_closed)return;
    c79_armed=1;c79_end=z23_now();
    dispatch_after_f(dispatch_time(DISPATCH_TIME_NOW,550000000LL),dispatch_get_main_queue(),NULL,c79_prepare);
}
static void c79_report(void){
    say("manet-z85: hooks=%u block=%u attempts=%u animated=%u wraps=%u called=%u bins=%u drop=%u depth=%u\n",
        c85_hooks,!!c85_without,c85_attempt,c85_animated,c85_wrap,c85_called,c85_size,c85_drop,c85_depth);
    for(unsigned i=0;i<c85_size;i++){
        struct c85_bucket *b=c85_bins+i;
        say("manet-z85t: k=%u calls=%u repeat=%u self=%llu peak=%llu class=%s\n",
            b->kind,b->count,b->repeat,(unsigned long long)b->self,(unsigned long long)b->peak,class_getName(b->cls));
    }
    say("manet-z79: ups=%u hook=%u status=%u loaded=%u views=%u warm=%u start=%llu end=%llu cpu=%llu layout=%llu page=%llu\n",
        c79_ups,c79_hook,c79_status,c79_was,c79_views,c79_warm,
        (unsigned long long)c79_start,(unsigned long long)c79_end,(unsigned long long)c79_cpu_us,
        (unsigned long long)c79_layout,(unsigned long long)c79_pages);
    say("manet-z80: recognizers=%u headers=%u controllers=%u views=%u query=%llu layout=%llu\n",
        c80_recognizers,c80_headers,c80_controllers,c80_items,(unsigned long long)c80_query,(unsigned long long)c80_layout);
    say("manet-z81: first=%llu returned=%llu event=%u state=%u begin=%llu done=%llu queued=%u\n",
        (unsigned long long)c81_first,(unsigned long long)c81_return,c81_event,c81_status,
        (unsigned long long)c81_begin,(unsigned long long)c81_done,c81_pending);
    say("manet-z81: union=%llu depth=%u sources=%u\n",(unsigned long long)c81_union,c81_level,c81_sources);
    say("manet-z83: seen=%u candidates=%u dirty=%u displayed=%u elapsed=%llu stopped=%u overflow=%u\n",
        c83_seen,c83_candidates,c83_dirty,c83_display,(unsigned long long)c83_prepare_us,c83_stop,c83_overflow);
    for(unsigned i=0;i<31;i++){
        if(c81_n[i])say("manet-z84: op=%u offset=%llu peak=%llu\n",i,
            (unsigned long long)(c84_at[i]-c81_first),(unsigned long long)c84_peak[i]);
        if(c81_n[i])say("manet-z83t: op=%u exclusive=%llu\n",i,(unsigned long long)c83_self[i]);
        if(c81_n[i])say("manet-z81p: op=%u count=%u total=%llu\n",i,c81_n[i],(unsigned long long)c81_span[i]);
        struct c79_time *r=c79_times+i;
        say("manet-z79t: op=%u count=%u first=%llu total=%llu peak=%llu\n",i,r->n,
           (unsigned long long)r->first,(unsigned long long)r->total,(unsigned long long)r->peak);
    }
}
