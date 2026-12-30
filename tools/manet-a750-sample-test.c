#include <assert.h>
#include <stdint.h>
#include <stdarg.h>
#include <string.h>
#define NSEC_PER_USEC 1000
static uint64_t ticks;
static unsigned lines, first, second;
#ifdef MANET_CX_AO_TEST
static uint32_t counter[2]={UINT32_MAX-4,5};
static unsigned ao_lines;
#endif
static uint64_t mach_absolute_time(void) { return ticks; }
static void absolutetime_to_nanoseconds(uint64_t t, uint64_t *ns) { *ns=t*1000/24; }
static void delay_for_interval(unsigned us, unsigned scale) {
    assert(scale==1000 && !lines);
    ticks+=us*24;
    first++;
    second--;
#ifdef MANET_CX_AO_TEST
    if (!++counter[0]) counter[1]++;
#endif
}
static void hakios_say(const char *fmt, ...) {
    static const unsigned expected[]={0,10,50,100,250,500,1000,2000,5000,10000,20000};
    va_list ap;
    va_start(ap,fmt);
#ifdef MANET_CX_AO_TEST
    if (strstr(fmt, "AO sample=")) {
        assert(ao_lines<11 && va_arg(ap,unsigned)==ao_lines);
        assert(va_arg(ap,unsigned)==expected[ao_lines]+1000);
        assert(va_arg(ap,unsigned long long)==(6ULL<<32)-5+ao_lines);
        va_end(ap);
        ao_lines++;
        return;
    }
#endif
    assert(lines<11 && !strcmp(va_arg(ap,const char *),"GMU"));
    assert(va_arg(ap,unsigned)==lines);
    assert(va_arg(ap,unsigned)==expected[lines]+1000);
    assert(va_arg(ap,unsigned)==lines);
    assert(va_arg(ap,unsigned)==10-lines);
    va_end(ap);
    lines++;
}
#include "manet-a750-sample.h"
int main(void) {
    ticks=24000;
    second=10;
#ifdef MANET_CX_AO_TEST
    manet_sample_pair("GMU",&first,&second,0,counter);
    assert(ao_lines==11);
#else
    manet_sample_pair("GMU",&first,&second,0);
#endif
    assert(lines==11);
}
