/* cc -Wall -Werror tools/manet-a750-cx-test.c -o /tmp/manet-cx-test */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <stdarg.h>

static uint32_t regs[0x9800/4], mode;
static unsigned waits, fail, powered, restored;
#define NSEC_PER_USEC 1000
static bool PE_parse_boot_argn(const char *key, uint32_t *out, size_t n) {
    assert(!strcmp(key,"manet_cx") && n == sizeof(mode));
    *out=mode;
    return mode != 0;
}
static void delay_for_interval(unsigned us, unsigned scale) {
    assert(scale==1000 && ++waits<4100);
    if (us == 2) {
        assert(regs[0x9108/4]==0x22f800);
        if (fail!=1) regs[0x9168/4] |= 1u<<31;
    } else if (regs[0x9108/4] & 1) {
        if (fail!=2) regs[0x9168/4] &= ~(1u<<31);
    }
}
static void hakios_say(const char *message, ...) {
    va_list ap;
    va_start(ap,message);
    if (strstr(message,"CX on=")) powered=va_arg(ap,unsigned);
    if (strstr(message,"CX off=")) {
        for(int i=0;i<3;i++) (void)va_arg(ap,unsigned);
        restored=va_arg(ap,unsigned);
    }
    va_end(ap);
}
#include "manet-a750-cx.h"
int main(void) {
    for (int i=0;i<10;i++) {
        memset(regs,0,sizeof(regs));
        waits=powered=restored=0;
        mode=i==0 ? 0 : 1;
        fail=i==8 ? 1 : i==9 ? 2 : 0;
        regs[0x9108/4]=0x22f801;
        regs[0x905c/4]=0x888801;
        if (i==1) regs[0x9108/4]|=2;
        if (i==2) regs[0x9108/4]&=~1u;
        if (i==3) regs[0x9168/4]=1u<<31;
        if (i==4) regs[0x905c/4]=0;
        if (i==5) regs[0x931c/4]=1;
        if (i==6) regs[0x93f0/4]=1;
        uint32_t initial=regs[0x9108/4];
        manet_cx_cycle(regs);
        assert(regs[0x9108/4]==initial);
        assert(waits==(i<7 ? 0 : i==7 ? 2 : 2002));
        assert(powered==(i==7 || i==9));
        assert(restored==(i==7 || i==8));
    }
}
