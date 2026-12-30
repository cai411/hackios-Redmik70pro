"""Overlap initial HID client connection with backboardd main queue startup."""
def early(s):
    a=s.index('    unsigned waited37=0;')
    b=s.index('dispatch_queue_t queue = dispatch_queue_create("hakios.input"',a)
    s=s[:a]+'    gateH=mach_absolute_time();\n    '+s[b:]
    key='trace->clientUS=(unsigned)micros(mach_absolute_time()-beginH);'
    assert s.count(key)==1
    s=s.replace(key,key+r"""
        if(round==0)say("manet-c30: early37 client=%u main=%u elapsed_us=%u\n",
            client!=NULL,__atomic_load_n(&main37,__ATOMIC_ACQUIRE),(unsigned)micros(mach_absolute_time()-startH));""")
    # Only the client connection is allowed to overlap startup, not the service.
    key='dispatch_async_f(queue,&doneG[round],progressG);'
    assert s.count(key)==1
    s=s.replace(key,key+r"""
        if(round==0){
            for(unsigned k=0;k<150 && !__atomic_load_n(&main37,__ATOMIC_ACQUIRE);k++)usleep(100000);
            gateH=mach_absolute_time();
        }""")
    return s
