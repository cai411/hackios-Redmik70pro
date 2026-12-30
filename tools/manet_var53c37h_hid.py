"""Inspect the local HID server endpoint without sending messages to it."""
HELPER=r"""
extern kern_return_t bootstrap_look_up(mach_port_t,const char *,mach_port_t *);
struct probeH {int lookup,receive,status;unsigned seq,pending;};
struct entryH {struct probeH before,scheduled,after;unsigned clientUS,spanUS;};
static struct entryH historyH[10];
static struct probeH probeH(void){
    struct probeH r={-1,-1,-1,0,0};
    mach_port_t p=MACH_PORT_NULL;
    r.lookup=bootstrap_look_up(bootstrap_port,"com.apple.iohideventsystem",&p);
    if(!r.lookup && MACH_PORT_VALID(p)){
        mach_port_type_t t=0;
        if(mach_port_type(mach_task_self(),p,&t)==KERN_SUCCESS){
            r.receive=(t&MACH_PORT_TYPE_RECEIVE)!=0;
            if(r.receive){
                mach_port_status_t st={0};
                mach_msg_type_number_t n=MACH_PORT_RECEIVE_STATUS_COUNT;
                r.status=mach_port_get_attributes(mach_task_self(),p,MACH_PORT_RECEIVE_STATUS,
                    (mach_port_info_t)&st,&n);
                if(!r.status){r.seq=st.mps_seqno;r.pending=st.mps_msgcount;}
            }
        }
        mach_port_deallocate(mach_task_self(),p);
    }
    return r;
}
static uint64_t startH,mainH,gateH;
static void reportH(void *unused){
    (void)unused;
    uint64_t mainAt=__atomic_load_n(&mainH,__ATOMIC_ACQUIRE);
    say("manet-c30: timing37 main_us=%llu gate_us=%llu\n",
        (unsigned long long)(mainAt>=startH?micros(mainAt-startH):0),
        (unsigned long long)micros(gateH-startH));
    for(unsigned i=0;i<countG;i++){
        struct entryH *v=&historyH[i];
        struct probeH a=v->before,b=v->scheduled,c=v->after;
        say("manet-c30: port37 n=%u before=%d,%d,%d,%u,%u scheduled=%d,%d,%d,%u,%u after=%d,%d,%d,%u,%u client_us=%u span_us=%u\n",
            i+1,a.lookup,a.receive,a.status,a.seq,a.pending,b.lookup,b.receive,b.status,b.seq,b.pending,
            c.lookup,c.receive,c.status,c.seq,c.pending,v->clientUS,v->spanUS);
    }
}
"""
def timing(s):
    def sub(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    sub('static unsigned main37;', 'static unsigned main37;\nstatic uint64_t mainH;')
    sub('__atomic_store_n(&main37,1u,','__atomic_store_n(&mainH,mach_absolute_time(),__ATOMIC_RELEASE);\n    __atomic_store_n(&main37,1u,')
    sub('static int boostG;', 'static int boostG;\n'+HELPER.replace('startH,mainH,gateH','startH,gateH'))
    sub('dispatch_async_f(dispatch_get_main_queue(),NULL,main_ready37);','startH=mach_absolute_time();\n    dispatch_async_f(dispatch_get_main_queue(),NULL,main_ready37);')
    sub('sleep(3);\n    say("manet-c30: gate37','gateH=mach_absolute_time();\n    say("manet-c30: gate37')
    sub('client=IOHIDEventSystemClientCreateWithType(NULL,type,NULL);',"""struct entryH *trace=&historyH[countG];
        trace->before=probeH();
        uint64_t beginH=mach_absolute_time();
        client=IOHIDEventSystemClientCreateWithType(NULL,type,NULL);
        trace->clientUS=(unsigned)micros(mach_absolute_time()-beginH);""")
    sub('uint64_t attempting = mach_absolute_time();','trace->scheduled=probeH();\n        uint64_t attempting = mach_absolute_time();')
    sub('if(countG<10 && attempt36){',"""trace->spanUS=(unsigned)micros(mach_absolute_time()-attempting);
        trace->after=probeH();
        if(countG<10 && attempt36){""")
    sub('if(reader36 && t.type==HAKIOS_TOUCH_UP)submitG(device);','')
    key='say("manet-c30: ack_error=%d\\n",errno);'
    assert s.count(key)==2
    s=s.replace(key,key+'\n                    if(reader36)submitG(device);')
    sub('submitted=true;', 'submitted=true;\n    dispatch_async_f(dispatch_get_global_queue(QOS_CLASS_DEFAULT,0),NULL,reportH);')
    sub('if(t.type==HAKIOS_TOUCH_UP) say("manet-c30: hid36 reader=', 'if(touch_latency && t.type==HAKIOS_TOUCH_UP) say("manet-c30: hid36 reader=')
    sub('if(count<0)return attempts?20:10;', 'if(count<0)return attempts?20:4;')
    # Keep the existing APFS extent. reg37 already carries these diagnostics.
    for key in ['say("hakios26: input: register round=', 'say("hakios26: input: fresh client round=', 'say("manet-c30: discovery37 round=']:
        i=s.index(key)
        s=s[:i]+s[s.index(';',i)+1:]
    return s
