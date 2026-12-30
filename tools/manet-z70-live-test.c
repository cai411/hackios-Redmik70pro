#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include <assert.h>
#include "manet-z23-abi.h"
static uint32_t *c23_src;
static unsigned c23_pending,c23_seq;
#include "manet-z70-live.inc"
static uint32_t callers,reply;
static uint32_t planes[3][CA23_PITCH*CA23_HEIGHT];
static uint32_t accept(const uint32_t *a,const uint32_t *b,uint32_t *out){
    assert(a==planes[0] && b==planes[1] && out==planes[2]);
    callers++;
    return reply;
}
int main(void){
    uint32_t *p[3]={planes[0],planes[1],planes[2]};
    struct ca23_req job={(uintptr_t)p[0],(uintptr_t)p[1],(uintptr_t)p[2],
                         CA23_WIDTH,CA23_HEIGHT,CA23_PITCH,1,0,0};
    assert(!c70_issue(&job));
    p[2]=p[0];
    assert(!manet_c70_registration(p,accept));
    p[2]=planes[2];
    assert(manet_c70_registration(p,accept));
    assert(!manet_c70_registration(p,accept));
    struct ca23_req bad=job;
    bad.width--;assert(!c70_issue(&bad));
    bad=job;bad.height--;assert(!c70_issue(&bad));
    bad=job;bad.pitch=828;assert(!c70_issue(&bad));
    bad=job;bad.front=job.output;bad.output=job.front;assert(!c70_issue(&bad));
    c23_pending=2;assert(!c70_issue(&job));c23_pending=0;
    assert(!callers);
    reply=0x5305;
    assert(c70_issue(&job) && job.seq==5 && job.fence==reply && callers==1);
    assert(!c70_issue(&job) && callers==1);
    c23_seq=job.seq;
    job.seq=job.fence=0;
    reply=0x5308;
    assert(c70_issue(&job) && job.seq==8 && callers==2);
    job.seq=job.fence=0;
    assert(!c70_issue(&job) && !job.seq && !job.fence && c70_disabled);
    reply++;
    assert(!c70_issue(&job) && callers==3);
    assert(c70_attempts==3 && c70_done==2 && c70_fallback==1);
    puts("PASS typed desktop dispatch, full only, fallback and shared CA23 sequence");
}
