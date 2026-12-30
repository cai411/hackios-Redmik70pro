"""Generate c36 only from the checked var51j text."""
def recover(src):
    def edit(a,b):
        nonlocal src
        assert src.count(a)==1,a
        src=src.replace(a,b)
    edit('#include <pthread.h>','#include <pthread.h>\n#include <pthread/qos.h>')
    edit('volatile bool opened;', 'bool opened;')
    edit('((struct service *)refcon)->opened = true;', '__atomic_store_n(&((struct service *)refcon)->opened,true,__ATOMIC_RELEASE);')
    # A fresh screen client and callback state per attempt. The server may
    # still call removed services, so never recycle their refcon.
    edit('attempt <= 20; attempt++','attempt <= (display ? 1 : 20); attempt++')
    edit('made->opened = false;', '__atomic_store_n(&made->opened,false,__ATOMIC_RELEASE);')
    edit('tenths < 20 && !made->opened', 'tenths < (display ? 40 : 20) && !__atomic_load_n(&made->opened,__ATOMIC_ACQUIRE)')
    edit('if (made->opened)', 'if (__atomic_load_n(&made->opened,__ATOMIC_ACQUIRE))')
    edit('round < 8;', 'round < 24;')
    edit('int type = types[round % 2];','int type = types[(round % 3)==2];')
    edit('sleep(2);\n\t\tuint64_t attempting', 'sleep(round<4 ? 2 : 3);\n\t\tuint64_t attempting')
    edit('pthread_setname_np("hakios input");',r'''pthread_setname_np("hakios input");
    unsigned nulls36=0, unopened36=0, clients36=0;
    int qos36=pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE,0);''')
    edit('say("hakios26: input: client null round=', 'clients36++;\n\t\t\tsay("hakios26: input: client null round=')
    edit('screen = make_service(client, "HakiOS touch screen", HID_PAGE_DIGITIZER, HID_USAGE_TOUCH_SCREEN, true);',
         '''struct service *attempt36=NULL;
        screen = make_service_kept(client, "HakiOS touch screen", HID_PAGE_DIGITIZER, HID_USAGE_TOUCH_SCREEN, true,&attempt36);
        if(!screen){
            if(attempt36 && attempt36->created36)unopened36++;else nulls36++;
        }''')
    edit('bool opened;', 'bool opened;\n    bool created36;')
    edit('if (service == NULL) {\n\t\t\tif (display)', 'made->created36=service!=NULL;\n\t\tif (service == NULL) {\n\t\t\tif (display)')
    edit('say("hakios26: input: reader start virtual=', r'''say("manet-c30: hid36 reader=%d qos=%d client_null=%u create_null=%u unopened=%u at=%llu\n",
        screen!=NULL,qos36,clients36,nulls36,unopened36,(unsigned long long)mach_absolute_time());
    say("hakios26: input: reader start virtual=''')
    # Avoid per-move console writes. Keep wall clock counters for every event.
    edit('if (n < 128 || t->type != HAKIOS_TOUCH_MOVE || !(n % 16)) {',r'''static unsigned samples36,slow36;
        static uint64_t sum36,peak36,dispatch36;
        if(t->type==HAKIOS_TOUCH_DOWN){samples36=slow36=0;sum36=peak36=dispatch36=0;}
        uint64_t lag36=read_at>=t->time?read_at-t->time:0;
        samples36++;sum36+=lag36;
        if(lag36>peak36)peak36=lag36;
        if(lag36>1200000)slow36++;
        if(after-before>dispatch36)dispatch36=after-before;
        if(t->type==HAKIOS_TOUCH_UP)
            say("manet-c30: hid36 up=%u virtual=%d samples=%u sum=%llu peak=%llu late=%u dispatch=%llu\n",
                n,screen!=NULL,samples36,(unsigned long long)sum36,(unsigned long long)peak36,slow36,
                (unsigned long long)dispatch36);
        if (t->type != HAKIOS_TOUCH_MOVE || !(n % 32)) {''')
    edit('if (!ok || t->type != HAKIOS_TOUCH_MOVE) {',r'''static unsigned failures36;
        if(!ok)failures36++;
        if(t->type==HAKIOS_TOUCH_UP)
            say("manet-c30: hid36 virtual_failures=%u\n",failures36);
        if (!ok || t->type != HAKIOS_TOUCH_MOVE) {''')
    a=src.index('\t\tif (t.type == HAKIOS_TOUCH_DOWN || t.type == HAKIOS_TOUCH_UP || count++ < 4)')
    b=src.index('\t\tif (t.type > HAKIOS_TOUCH_UP)',a)
    src=src[:a]+src[b:]
    edit('unsigned count = 0, waking = 0;', 'unsigned waking = 0;')
    a=src.index('\t\t\tif (t.type != HAKIOS_TOUCH_MOVE) {\n\t\t\t\tsay("hakios26: input: read type=')
    b=src.index('\t\t\tpthread_mutex_lock(&touch_lock);',a)
    src=src[:a]+src[b:]
    return src
