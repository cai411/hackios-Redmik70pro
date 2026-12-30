"""c37c: drain during registration, publish an immutable route, retain matched UP."""
def connected(s):
    a=s.index('static void *\ninput_thread(')
    b=s.index('static const int types[]',a)
    c=s.index('struct hakios_touch t;',b)
    d=s.index('dispatch_async_f(dispatch_get_main_queue(),NULL,main_ready37);',c)
    e=s.index('qos36=pthread_set_qos_class_self_np',d)
    f=s.index('struct hakios_touch records37',e)
    registration=s[d:e]
    registration=registration.replace('round < 40','round < 24').replace('sleep(round<4 ? 2 : 4);',r'''/* CopyServices is only a liveness hint. Empty is legal. */
        int services=-1;
        for(unsigned poll=0;poll<10;poll++){
            usleep(200000);
            CFArrayRef list=IOHIDEventSystemClientCopyServices(client);
            if(list){services=(int)CFArrayGetCount(list);CFRelease(list);}
            if(services>0 && round>0)break;
        }
        if(services<0)noReply37++;
        if(services>0)listed37++;
        if(round<3 || round%5==0)
            say("manet-c30: connect37 round=%u type=%d services=%d\n",round,type,services);''')
    registration=registration.replace('CFRelease(client);','IOHIDEventSystemClientUnscheduleFromDispatchQueue(client,queue);\n            CFRelease(client);')
    registration=registration.replace('sleep(round < 20 ? 1 : 2);','usleep(500000);')
    registration=registration.replace('sleep(18);','sleep(12);')
    registration=registration.replace('if (screen == NULL && direct_event_client == NULL) {\n\t\treturn NULL;\n\t}', 'if (!screen && !direct_event_client){say("manet-c30: connect37 no route\\n");return NULL;}')
    pre=s[c:d].replace('unsigned nulls36=0, unopened36=0, clients36=0;', 'pthread_t reg37;')
    intro=r'''extern CFArrayRef IOHIDEventSystemClientCopyServices(IOHIDEventSystemClientRef);
extern void IOHIDEventSystemClientUnscheduleFromDispatchQueue(IOHIDEventSystemClientRef,dispatch_queue_t);
static IOHIDServiceClientRef screen37,buttons37;
static unsigned nulls36,unopened36,clients36,noReply37,listed37;
static uint64_t ready37;
static int readerQos37;
static void *register37(void *unused){
    (void)unused;
    '''
    publish=r'''screen37=screen;buttons37=buttons;
    uint64_t stamp=mach_absolute_time();
    __atomic_store_n(&ready37,stamp,__ATOMIC_RELEASE);
    say("manet-c30: connect37 listed=%u no_reply=%u opened=%d\n",listed37,noReply37,screen!=NULL);
    say("manet-c30: hid36 reader=%d qos=%d client_null=%u create_null=%u unopened=%u at=%llu\n",
        screen!=NULL,readerQos37,clients36,nulls36,unopened36,(unsigned long long)stamp);
    return NULL;
}

/* Drop orphan moves and suppress a stale gesture until the next fresh DOWN.
 * A live finger must always receive its UP, even when delayed. */
static bool accept37(unsigned type,unsigned finger,uint64_t event,uint64_t ready,
                     uint64_t age_us,unsigned *live)
{
    if(finger>=MAX_FINGERS)return false;
    unsigned bit=1u<<finger;
    if(type==HAKIOS_TOUCH_DOWN){
        if(!ready || event<ready || age_us>250000 || (*live&bit))return false;
        *live|=bit;return true;
    }
    if(!(*live&bit))return false;
    if(type==HAKIOS_TOUCH_UP){*live&=~bit;return true;}
    return type==HAKIOS_TOUCH_MOVE && age_us<=250000;
}
static void *
input_thread(__unused void *arg)
{
    IOHIDServiceClientRef screen=NULL,buttons=NULL;
    '''
    start=r'''qos36=readerQos37=pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE,0);
    if(pthread_create(&reg37,NULL,register37,NULL)==0)pthread_detach(reg37);
    else (void)register37(NULL);
    unsigned live37=0,discard37=0;
    uint64_t reader36=0;
    '''
    s=s[:a]+intro+s[b:c]+registration+publish+pre+start+s[f:]
    s=s.replace('release_all(screen, buttons);\n\t\t\twaking = 0;', 'if(reader36)release_all(screen, buttons);\n            live37=0;\n\t\t\twaking = 0;')
    s=s.replace('            t=records37[j];',r'''            t=records37[j];
            if(!reader36){
                reader36=__atomic_load_n(&ready37,__ATOMIC_ACQUIRE);
                if(reader36){screen=screen37;buttons=buttons37;}
            }
            if(t.type>HAKIOS_TOUCH_UP && (!reader36 || t.time<reader36))continue;''')
    s=s.replace('                if(j && j+1<nr37',r'''                if(!accept37(t.type,t.finger,t.time,reader36,micros(lag),&live37)){
                    discard37++;
                    if(t.type==HAKIOS_TOUCH_UP)say("manet-c30: expired37 raw=%u dropped=%u\n",raw37,discard37);
                    continue;
                }
                if(j && j+1<nr37''')
    s=s.replace('if(t.type==HAKIOS_TOUCH_UP)\n                say("manet-c30: hid37 raw=',r'''if(t.type==HAKIOS_TOUCH_UP)
                say("manet-c30: route37 listed=%u no_reply=%u dropped=%u live=%u\n",listed37,noReply37,discard37,live37);
            if(t.type==HAKIOS_TOUCH_UP)
                say("manet-c30: hid37 raw=''')
    assert 'accept37(t.type' in s and 'route37 listed' in s and s.count('UnscheduleFromDispatchQueue')==2
    return s
