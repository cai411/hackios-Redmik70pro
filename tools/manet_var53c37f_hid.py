"""Classify the visible services before spending a registration attempt."""
HELPERS=r"""
extern CFTypeRef IOHIDServiceClientCopyProperty(IOHIDServiceClientRef, CFStringRef);
static int prop37f(IOHIDServiceClientRef service,CFStringRef key){
    CFTypeRef v=IOHIDServiceClientCopyProperty(service,key);
    int n=-1;
    if(v && CFGetTypeID(v)==CFNumberGetTypeID())
        CFNumberGetValue(v,kCFNumberIntType,&n);
    if(v)CFRelease(v);
    return n;
}
static unsigned classify37f(CFArrayRef list,unsigned round,bool log){
    unsigned sig=0;
    for(CFIndex i=0;i<CFArrayGetCount(list) && i<8;i++){
        IOHIDServiceClientRef h=(IOHIDServiceClientRef)CFArrayGetValueAtIndex(list,i);
        int p=prop37f(h,CFSTR("PrimaryUsagePage")),u=prop37f(h,CFSTR("PrimaryUsage"));
        sig+=((unsigned)p*65537u+(unsigned)u)*2654435761u;
        if(log){
            char label[64]="?";
            CFTypeRef name=IOHIDServiceClientCopyProperty(h,CFSTR("Product"));
            if(name && CFGetTypeID(name)==CFStringGetTypeID() &&
                !CFStringGetCString(name,label,sizeof(label),kCFStringEncodingUTF8))strcpy(label,"?");
            if(name)CFRelease(name);
            for(char *c=label;*c;c++)if((unsigned char)*c<32)*c='_';
            say("manet-c30: class37 round=%u index=%d page=%d usage=%d product=%s\n",round,(int)i,p,u,label);
        }
    }
    return sig;
}
static unsigned need37f(int count,unsigned attempts){
    if(count<=0)return 0;
    if(count>1)return 3;
    return attempts?16:8;
}
"""
def classify(s):
    def sub(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    sub("static void *register37(",HELPERS+"\nstatic void *register37(")
    sub("int type = types[(round%3)==0];","int type = types[(attempts%3)!=2];")
    sub("unsigned stable=0;","unsigned stable=0,lastSig=0;\n        int lastCount=-1;")
    sub("poll<16;poll++","poll<32 && micros(mach_absolute_time()-started)<155000000;poll++")
    sub("usleep(250000);\n            CFArrayRef list","usleep(500000);\n            CFArrayRef list")
    sub("""if(list)CFRelease(list);
            stable=services>0?stable+1:0;
            if(stable>=3)break;""",r"""unsigned sig=services>0?classify37f(list,round,false):0;
            if(services<=0)stable=0;
            else if(lastCount==services && lastSig==sig)stable++;
            else stable=1;
            lastSig=sig;lastCount=services;
            bool ready=stable && stable>=need37f(services,attempts);
            if(ready)classify37f(list,round,true);
            if(list)CFRelease(list);
            if(ready)break;""")
    sub("if(stable<3){","if(!stable || stable<need37f(services,attempts)){")
    sub("attempts++;\n        sleep(2);","attempts++;")
    sub("client = NULL;\n\t\t\tusleep(500000);","client = NULL;\n            sleep(attempts<3?1:3);")
    sub("if (n < 24 || t->type != HAKIOS_TOUCH_MOVE)", "if (t->type != HAKIOS_TOUCH_MOVE)")
    return s
