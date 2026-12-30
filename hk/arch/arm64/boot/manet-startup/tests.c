#include "startup.h"
#include <assert.h>
#include <stdio.h>
static uint32_t ram[3200][1456];
int main(void){
    struct startup m={.fb={&ram[0][0],sizeof ram,1440,3200,1456*4,GOP_BGRX},.enabled=7};
    assert(!startup_open(&m,0,5));
    assert(startup_step(&m,4999,KEY_IDLE)==START_WAIT);
    assert(startup_step(&m,5000,KEY_IDLE)==START_IOS);
    assert(startup_step(&m,6000,KEY_POWER)==START_INVALID);
    assert(!startup_open(&m,100,15));
    assert(!startup_step(&m,1000,KEY_UP)&&m.choice==2);
    assert(!startup_step(&m,30000,KEY_IDLE)&&m.choice==2);
    assert(!startup_step(&m,30001,KEY_DOWN)&&m.choice==0);
    assert(!startup_step(&m,30002,KEY_DOWN)&&m.choice==1);
    assert(startup_step(&m,30003,KEY_POWER)==START_ANDROID);
    assert(!startup_open(&m,0,5));
    assert(startup_step(&m,5000,KEY_USB_TAKEOVER)==START_DIAG);
    m.enabled=4;
    assert(!startup_open(&m,0,5)&&m.choice==2);
    assert(!startup_step(&m,99999,KEY_IDLE));
    assert(startup_step(&m,99999,KEY_POWER)==START_DIAG);
    for(int y=0;y<3200;y++)for(int x=1440;x<1456;x++)assert(!ram[y][x]);
    m.fb.bytes--;assert(startup_open(&m,0,0)<0);
    m.fb.bytes++;m.fb.stride_bytes=5120;assert(startup_open(&m,0,0)<0);
    m.fb.stride_bytes=1456*4;m.fb.width=1264;assert(startup_open(&m,0,0)<0);
    puts("PASS: navigation, timeout, USB takeover, disabled targets, framebuffer bounds");
}
