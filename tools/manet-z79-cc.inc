/* Run once between right swipe and pull-down. Use only the existing
 * controller. Do not present, activate, dismiss, or change gesture state. */
static unsigned c79_ups,c79_armed,c79_status,c79_warm,c79_views,c79_was,c79_hook;
static uint64_t c79_start,c79_end,c79_cpu_us,c79_layout,c79_pages;
struct c79_time { unsigned n; uint64_t first,total,peak; };
static struct c79_time c79_times[4];
static void (*c79_pan_orig)(id,SEL,id);
static void (*c79_present_orig)(id,SEL,BOOL,BOOL);
static void (*c79_load_orig)(id,SEL);
static void (*c79_module_orig)(id,SEL);
static void c79_record(unsigned i,uint64_t at){
    if(!at || c60_closed)return;
    struct c79_time *r=c79_times+i;
    uint64_t dt=z23_now()-at;
    if(!r->n++)r->first=at;
    r->total+=dt;
    if(dt>r->peak)r->peak=dt;
}
static void c79_pan(id self,SEL cmd,id gr){
    uint64_t t=pthread_main_np()?z23_now():0;
    c79_pan_orig(self,cmd,gr);c79_record(0,t);
}
static void c79_present(id self,SEL cmd,BOOL a,BOOL b){
    uint64_t t=pthread_main_np()?z23_now():0;
    c79_present_orig(self,cmd,a,b);c79_record(1,t);
}
static void c79_load(id self,SEL cmd){
    uint64_t t=pthread_main_np()?z23_now():0;
    c79_load_orig(self,cmd);c79_record(2,t);
}
static void c79_module(id self,SEL cmd){
    uint64_t t=pthread_main_np()?z23_now():0;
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
static void c79_observe(void){
#define WATCH79(i,clsname,key,types,fn) do { \
    Class cls=objc_getClass(clsname); SEL cmd=sel_registerName(key); \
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
#undef WATCH79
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
    say("manet-z79: ups=%u hook=%u status=%u loaded=%u views=%u warm=%u start=%llu end=%llu cpu=%llu layout=%llu page=%llu\n",
        c79_ups,c79_hook,c79_status,c79_was,c79_views,c79_warm,
        (unsigned long long)c79_start,(unsigned long long)c79_end,(unsigned long long)c79_cpu_us,
        (unsigned long long)c79_layout,(unsigned long long)c79_pages);
    for(unsigned i=0;i<4;i++){
        struct c79_time *r=c79_times+i;
        say("manet-z79t: op=%u count=%u first=%llu total=%llu peak=%llu\n",i,r->n,
           (unsigned long long)r->first,(unsigned long long)r->total,(unsigned long long)r->peak);
    }
}
