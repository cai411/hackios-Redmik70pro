"""Bound discovery separately from registration. Never spend an attempt on a null list."""
def discover(s):
    a=s.index('for (unsigned round = 0; screen == NULL && round < 24; round++)')
    b=s.index('        if(services<0)noReply37++;',a)
    s=s[:a]+r'''unsigned attempts=0;
    const uint64_t started=mach_absolute_time();
    for (unsigned round=0; !screen && round<36 && attempts<10 &&
            micros(mach_absolute_time()-started)<155000000; round++){
        int type = types[(round%3)==0];
        client=IOHIDEventSystemClientCreateWithType(NULL,type,NULL);
        if(!client){clients36++;sleep(1);continue;}
        IOHIDEventSystemClientScheduleWithDispatchQueue(client,queue);
        uint64_t scheduled=mach_absolute_time();
        int services=-1;
        unsigned stable=0;
        for(unsigned poll=0;poll<16;poll++){
            usleep(250000);
            CFArrayRef list=IOHIDEventSystemClientCopyServices(client);
            services=list?(int)CFArrayGetCount(list):-1;
            if(list)CFRelease(list);
            stable=services>0?stable+1:0;
            if(stable>=3)break;
        }
''' +s[b:]
    k='uint64_t attempting = mach_absolute_time();'
    assert s.count(k)==1
    s=s.replace(k,r'''if(stable<3){
            IOHIDEventSystemClientUnscheduleFromDispatchQueue(client,queue);
            CFRelease(client);client=NULL;
            continue;
        }
        attempts++;
        sleep(2);
        uint64_t attempting = mach_absolute_time();
        say("manet-c30: discovery37 round=%u attempt=%u type=%d services=%d\n",round,attempts,type,services);''')
    return s