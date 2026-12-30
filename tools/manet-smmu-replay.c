/* Offline replay only. Input: var52m raw log on stdin. No MMIO. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "ArmSmmu4KStreams.h"

static uint32_t regs[0x1000/4], seen[0x1000/4];
static void record(unsigned off, unsigned v)
{
    unsigned k=off/4;
    if (seen[k] && regs[k]!=v) exit(2);
    seen[k]=1;
    regs[k]=v;
}
static int read_reg(void *ctx, size_t off, uint32_t *value)
{
    (void)ctx;
    if (off>=sizeof(regs) || (off&3) || !seen[off/4]) return -1;
    *value=regs[off/4];
    return 0;
}
static int deny_write(void *ctx,size_t off,uint32_t value)
{
    (void)ctx; (void)off; (void)value;
    abort();
}
static int deny_barrier(void *ctx) { (void)ctx; abort(); }

int main(void)
{
    char line[4096];
    unsigned a,b,c,d,e,summary=0;
    while (fgets(line,sizeof(line),stdin)) {
        char *p=strstr(line,"manet-gpu: SMMU ");
        if (!p) continue;
        p+=strlen("manet-gpu: SMMU ");
        if (sscanf(p,"IDR0=%x IDR1=%x",&a,&b)==2) {
            if (a!=0x4c017e18 || b!=0x40000016) return 2;
            record(0x20,a);
        } else if (sscanf(p,"IDR2=%x SCR0=%x GFSR=%x",&a,&b,&c)==3) {
            if (a!=0x5511 || c) return 2;
            record(0,b); record(0x48,c);
        } else if (sscanf(p,"slot=%u smr=%x s2cr=%x",&a,&b,&c)==3) {
            if (a>=24) return 2;
            record(0x800+4*a,b); record(0xc00+4*a,c);
        } else if (sscanf(p,"valid=%u sid5=%u changed=%u endfault=%x reset=%u",&a,&b,&c,&d,&e)==5) {
            if (c || d || e!=1) return 2;
            summary=1;
        } else if (!strncmp(p,"skipped",7)) return 2;
    }
    if (!summary || !seen[0] || !seen[8] || !seen[0x48/4]) return 2;
    for (unsigned i=0;i<24;i++)
        if (!seen[0x800/4+i] || !seen[0xc00/4+i]) return 2;
    ArmSmmu4KIo io={.register_bytes=sizeof(regs),.read32=read_reg,
                    .write32=deny_write,.barrier=deny_barrier};
    ArmSmmu4KStream stream={.slot=5,.sid=5};
    ArmSmmu4KStreamResult r;
    ArmSmmu4KStatus status=ArmSmmu4KCheckFaultedStreams(&io,&stream,1,2,&r);
    printf("offline SID5 slot5 CB2 status=%u reads=%u writes=%u verified=%u\n",
           (unsigned)status,r.reads,r.writes,r.streams_verified);
    return status!=ArmSmmu4KSuccess;
}
