"""Bound creation retries, probe callback progress and leave reader time for input."""
def instrument(s):
    def sub(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    sub('bool created36;', 'bool created36;\n    unsigned requestsG,errorG;\n    uint64_t costG;')
    sub('static CFMutableSetRef asked;', 'static CFMutableSetRef asked;\n    __atomic_fetch_add(&((struct service *)refcon)->requestsG,1,__ATOMIC_RELAXED);')
    sub('service = IOHIDVirtualServiceClientCreateWithCallbacks(',r'''uint64_t callG=mach_absolute_time();
        errno=0;
        service = IOHIDVirtualServiceClientCreateWithCallbacks(''')
    sub('made->created36=service!=NULL;',"""made->errorG=service?0:(unsigned)errno;
        made->costG=mach_absolute_time()-callG;
        made->created36=service!=NULL;""")
    sub('static void *register37(void *unused){',"""static int probeFdG;
static unsigned doneG[36];
static void progressG(void *arg){ __atomic_store_n((unsigned *)arg,1,__ATOMIC_RELEASE); }
static void *register37(void *unused){""")
    sub('qos36=readerQos37=', 'probeFdG=dup(device);\n    qos36=readerQos37=')
    sub('sleep(12);\n    say("manet-c30: gate37','sleep(3);\n    say("manet-c30: gate37')
    sub('dispatch_queue_create("hakios.input", NULL)','dispatch_queue_create("hakios.input", dispatch_queue_attr_make_with_qos_class(DISPATCH_QUEUE_SERIAL,QOS_CLASS_USER_INTERACTIVE,0))')
    sub('uint64_t scheduled=mach_absolute_time();',"""dispatch_async_f(queue,&doneG[round],progressG);
        int pageG=-1,usageG=-1;
        uint64_t scheduled=mach_absolute_time();""")
    sub('if(ready && services>0)classify37f(list,round,true);',"""if(ready && services>0){
                IOHIDServiceClientRef h=(IOHIDServiceClientRef)CFArrayGetValueAtIndex(list,0);
                pageG=prop37f(h,CFSTR("PrimaryUsagePage"));
                usageG=prop37f(h,CFSTR("PrimaryUsage"));
                classify37f(list,round,true);
            }""")
    sub('say("hakios26: input: register round=',r"""if(probeFdG>=0 && attempt36){
            touch_stats37 reg={attempts,type,services,pageG,usageG,
                __atomic_load_n(&attempt36->requestsG,__ATOMIC_RELAXED),attempt36->errorG,
                (unsigned)micros(attempt36->costG),attempt36->created36,screen!=NULL,
                (unsigned)(micros(attempting-started)/1000),__atomic_load_n(&doneG[round],__ATOMIC_ACQUIRE)};
            if(ioctl(probeFdG,_IOW('H',38,touch_stats37),reg)<0)say("manet-c30: reg_error=%d\n",errno);
        }
        """+'say("hakios26: input: register round=')
    sub('if (screen == NULL) {\n\t\tdirect_event_client', 'if(probeFdG>=0)close(probeFdG);\n    if (screen == NULL) {\n\t\tdirect_event_client')
    sub('if (!ok || t->type != HAKIOS_TOUCH_MOVE)', 'if (!ok)')
    sub('if (t->type != HAKIOS_TOUCH_MOVE || !(n % 32))','if (touch_latency && t->type != HAKIOS_TOUCH_MOVE)')
    sub('if (t->type != HAKIOS_TOUCH_MOVE) {','if (touch_latency && t->type != HAKIOS_TOUCH_MOVE) {')
    sub('if (value == NULL && !CFSetContainsValue(asked, key) && CFSetGetCount(asked) < 40)', 'if (value == NULL && !CFSetContainsValue(asked, key) && CFSetGetCount(asked) < 2)')
    sub('static bool touch_latency;', '')
    sub('static unsigned direct_event_posts;', 'static bool touch_latency;\nstatic unsigned direct_event_posts;')
    return s
