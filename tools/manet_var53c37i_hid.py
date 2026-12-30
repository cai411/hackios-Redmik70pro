"""Observe client properties and resets. A missing key never vetoes creation."""
PROBE=r"""
extern CFTypeRef IOHIDEventSystemClientCopyProperty(IOHIDEventSystemClientRef,CFStringRef);
extern void IOHIDEventSystemClientRegisterResetCallback(IOHIDEventSystemClientRef,void (*)(void *,void *),void *,void *);
extern void IOHIDEventSystemClientUnregisterResetCallback(IOHIDEventSystemClientRef);
struct entryH {unsigned round,pre,post,preUS,postUS,clientUS,spanUS,early;};
static struct entryH historyH[10];
static unsigned resetsI[36];
static void resetI(void *target,void *context){
    (void)context;
    __atomic_fetch_add((unsigned *)target,1,__ATOMIC_RELAXED);
}
static unsigned propsI(IOHIDEventSystemClientRef client,unsigned *us){
    uint64_t start=mach_absolute_time();
    CFStringRef keys[]={CFSTR("HIDActivityState"),CFSTR("HIDLastActivityTimestamp"),CFSTR("HIDParameters")};
    unsigned mask=0;
    for(unsigned i=0;i<3;i++){
        CFTypeRef v=IOHIDEventSystemClientCopyProperty(client,keys[i]);
        if(v){mask|=1u<<i;CFRelease(v);}
    }
    *us=(unsigned)micros(mach_absolute_time()-start);
    return mask;
}
"""
def observe(s):
    def sub(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    def section(a,b,v):
        nonlocal s
        i=s.index(a)
        s=s[:i]+v+s[s.index(b,i):]
    section('extern kern_return_t bootstrap_look_up','static uint64_t startH,gateH;',PROBE)
    section('struct probeH a=v->before','    }\n}',r"""say("manet-c30: client37 n=%u round=%u pre=%u post=%u pre_us=%u post_us=%u client_us=%u span_us=%u early=%u resets=%u\n",
            i+1,v->round,v->pre,v->post,v->preUS,v->postUS,v->clientUS,v->spanUS,v->early,
            __atomic_load_n(&resetsI[v->round],__ATOMIC_ACQUIRE));
""")
    sub('trace->before=probeH();','trace->round=round;')
    sub('IOHIDEventSystemClientScheduleWithDispatchQueue(client,queue);',"""IOHIDEventSystemClientRegisterResetCallback(client,resetI,&resetsI[round],&resetsI[round]);
        IOHIDEventSystemClientScheduleWithDispatchQueue(client,queue);""")
    key='IOHIDEventSystemClientUnscheduleFromDispatchQueue(client,queue);'
    assert s.count(key)==2
    s=s.replace(key,'IOHIDEventSystemClientUnregisterResetCallback(client);\n            '+key)
    sub('trace->scheduled=probeH();',"""trace->pre=propsI(client,&trace->preUS);
        trace->early=__atomic_load_n(&resetsI[round],__ATOMIC_ACQUIRE);""")
    sub('trace->after=probeH();','trace->post=propsI(client,&trace->postUS);')
    sub('sleep(attempts<3?1:3);',"""if(!__atomic_load_n(&resetsI[round],__ATOMIC_ACQUIRE))sleep(attempts<3?1:3);""")
    sub('if(count<0)return attempts?20:4;', 'if(count<0)return attempts?20:1;')
    sub('static CFMutableSetRef asked;', '')
    section('if (asked == NULL)', 'return value ? CFRetain(value) : NULL;', '')
    section('if(log){','    }\n    return sig;', '')
    return s
