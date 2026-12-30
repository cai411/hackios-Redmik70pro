#define z6_probe system_metal_check
#include "manet-var53c37z6.m"
#undef z6_probe

static void info_check(Log log) {
    io_service_t es=IOServiceGetMatchingService(0,IOServiceMatching("IOAcceleratorES"));
    io_service_t s=IOServiceGetMatchingService(0,IOServiceMatching("AGXAccelerator"));
    log("manet-z7: es=%u agx=%u\n",!!es,!!s);
    if(es) IOObjectRelease(es);
    if(!s)return;
    io_connect_t c=0;
    kern_return_t kr=IOServiceOpen(s,mach_task_self(),0x4147,&c);
    IOObjectRelease(s);
    log("manet-z7: open=%x\n",kr);
    if(kr)return;
    uint32_t req[]={0x4e544e4c,0xffffffff};
    uint32_t params[6]={}, info[16]={};
    size_t n=sizeof(params),m=sizeof(info);
    kern_return_t probe=IOConnectCallStructMethod(c,0,req,sizeof(req),NULL,NULL);
    req[1]=1;
    kern_return_t q=IOConnectCallStructMethod(c,0,req,sizeof(req),params,&n);
    req[1]=15;
    kern_return_t i=IOConnectCallStructMethod(c,0,req,sizeof(req),info,&m);
    log("manet-z7: probe=%x query=%x n=%u abi=%u flags=%x max=%x:%x\n",probe,q,(unsigned)n,params[0],params[3],params[5],params[4]);
    log("manet-z7: info=%x n=%u chip=%x gmem=%x base=%x:%x trap=%x:%x ubwc=%u va_size=%x:%x\n",i,(unsigned)m,info[0],info[1],info[3],info[2],info[5],info[4],info[13],info[9],info[8]);
    log("manet-z7: close=%x\n",IOServiceClose(c));
}
void z6_probe(Log log) {
    info_check(log);
    system_metal_check(log);
}
