def reader(src):
    def edit(a,b):
        nonlocal src
        assert src.count(a)==1,a
        src=src.replace(a,b)
    edit("int qos36=pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE,0);","int qos36=0;")
    edit("round < 24;", "round < 40;")
    edit("sleep(round<4 ? 2 : 3);","sleep(round<4 ? 2 : 4);")
    edit('say("manet-c30: hid36 reader=', 'qos36=pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE,0);\n    uint64_t reader36=mach_absolute_time();\n    say("manet-c30: hid36 reader=')
    edit('unopened36,(unsigned long long)mach_absolute_time());','unopened36,(unsigned long long)reader36);')
    edit('pthread_mutex_lock(&touch_lock);\n\t\t\tsend_touch_locked(screen, &t, read_at);',
         'pthread_mutex_lock(&touch_lock);\n\t\t\tsend_touch_locked(screen, &t, read_at);\n'
         '            if(t.type==HAKIOS_TOUCH_UP) say("manet-c30: hid36 reader=%d qos=%d client_null=%u create_null=%u unopened=%u at=%llu\\n",screen!=NULL,qos36,clients36,nulls36,unopened36,(unsigned long long)reader36);')
    return src
