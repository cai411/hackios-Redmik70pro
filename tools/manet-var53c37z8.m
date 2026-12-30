#define z6_probe system_metal_check
#include "manet-var53c37z6.m"
#undef z6_probe

static int txn(io_connect_t c, unsigned method, uint64_t *handle, Log log) {
    uint32_t req[4]={0x4e544e4c, method};
    if(method==12)memcpy(req+2,handle,8);
    uint8_t out[64]={0};
    size_t bytes=method==1?24:method==15?64:method==11?8:method==8?16:0;
    size_t got=bytes;
    kern_return_t k=IOConnectCallStructMethod(c,0,req,(method==11||method==12)?16:8,
                                             bytes?out:NULL,bytes?&got:NULL);
    if(k || got!=bytes){
        if(log)log("manet-z8: fail=%u kr=%x got=%zu\n",method,k,got);
        return 0;
    }
    if(method==11)memcpy(handle,out,8);
    if(log) {
        char hex[129];
        static const char digits[]="0123456789abcdef";
        for(unsigned i=0;i<bytes;i++){
            hex[2*i]=digits[out[i]>>4];
            hex[2*i+1]=digits[out[i]&15];
        }
        hex[2*bytes]=0;
        log("manet-z8: method=%u bytes=%u data=%s\n",method,(unsigned)bytes,bytes?hex:"-");
    }
    return 1;
}

void z6_probe(Log log) {
    io_service_t s=IOServiceGetMatchingService(0,IOServiceMatching("AGXAccelerator"));
    for(unsigned r=1;s && r<=3;r++) {
        io_connect_t c=0;
        uint64_t handle=0;
        kern_return_t kr=IOServiceOpen(s,mach_task_self(),0x4147,&c);
        if(kr){log("manet-z8: open_failed=%x\n",kr);break;}
        if(r==3) {
            // Exercise cleanup when the connection goes away without CloseQueue.
            txn(c,11,&handle,NULL);
            log("manet-z8: cleanup=%llu close=%x\n",(unsigned long long)handle,IOServiceClose(c));
            break;
        }
        uint32_t probe[2]={0x4e544e4c,0xffffffff};
        kr=IOConnectCallStructMethod(c,0,probe,8,NULL,NULL);
        log("manet-z8: round=%u open=0 probe=%x\n",r,kr);
        const unsigned calls[]={1,15,11,8,12};
        for(unsigned j=0;!kr && j<5;j++)
            if(!txn(c,calls[j],&handle,log))break;
        log("manet-z8: round=%u close=%x\n",r,IOServiceClose(c));
    }
    if(s)IOObjectRelease(s);
    system_metal_check(log);
}
