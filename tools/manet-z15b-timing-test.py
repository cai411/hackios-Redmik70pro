"""Exercise generated board branches with delayed swaps and a mocked GPU service."""
from pathlib import Path
import subprocess
import tempfile

board = Path.home()/'manet-build/var53c37z15b-clean/hk/drivers/board'
touch = (board/'goodix.c').read_text()
fb = (board/'../iokit/MiniIOMobileFramebuffer.cpp').read_text()
service = (board/'manet-var53c19-service.h').read_text()
worker = (board/'manet-var53c20-worker.h').read_text()
assert '__atomic_store_n(&c25_window,1,' not in worker
assert worker.index('cold26=c22_now();') < worker.index('bool ok=c19_submit(4,')
assert service.count('__atomic_store_n(&c25_window,1,') == 1


def section(src, start, end):
    i = src.index(start)
    return src[i:src.index(end, i)]


test = r'''
#include <stdbool.h>
#include <stdint.h>
#include <assert.h>
#include <stdio.h>
static unsigned ms, up, move, down, first, ready;
static unsigned manet_reader37=1,manet_link27=1,manet_moves35;
enum { HAKIOS_TOUCH_DOWN, HAKIOS_TOUCH_MOVE, HAKIOS_TOUCH_UP };
static unsigned long long micros_now(void) { return 1000ull*ms; }
unsigned manet_z4_status(void) { return ready; }
static void manet_profile_finish(void) {}
static void hakios_touch_post(int action,int id,unsigned x,unsigned y) {
    assert(id==9 && x<65536 && y<65536);
    if(action==HAKIOS_TOUCH_DOWN){ if(!down++)first=ms; }
    else if(action==HAKIOS_TOUCH_MOVE)move++;
    else up++;
}
''' + section(touch, 'unsigned manet_phase37,manet_frames37,', 'extern unsigned manet_link27,manet_reader37;') + r'''
static void display(unsigned requestV,unsigned appliedV,unsigned phaseX,unsigned phase,
                    unsigned checked,unsigned mismatch,unsigned fSwapsShown,bool activeK) {
    bool warmedZ15b;
''' + section(fb, '        warmedZ15b=requestV', '        IOLog("manet-c30: showV') + section(
    fb, '        if (phase==1 && warmedZ15b)', '        prevK=drawn;') + r'''
}
static void run(unsigned available, unsigned next_swap,unsigned physical,unsigned expected) {
    struct {unsigned downs;} s={0};
    unsigned duration_ms=270000;
    down=move=up=first=manet_phase37=manet_z4a_prime=manet_z15b_shown=0;
    manet_frames37=20;
''' + section(touch, '    unsigned planned37=0,', '    PE_parse_boot_argn("manet_auto"') + r'''
    enable37=37;
    for(ms=241000;ms<=260000;ms+=8){
        ready=ms>=available;
        if(physical && ms>=physical)s.downs=1;
        if(manet_z4a_prime && ms>=next_swap && !manet_z15b_shown)
            display(1,1,1,1,16,0,987,true);
''' + section(touch, '        if(enable37==37 && seq37<4)', '\t\tif (ms >= next)') + r'''
    }
    assert(first==expected);
    assert(!manet_phase37 && down==(expected?4:0) && move==24*down && up==down);
}
struct b5f_state { unsigned unused; };
static struct { unsigned online,busy,failed,done; struct b5f_state device; int power; } c19;
static unsigned c19_color,c16_warm,link27=1,c25_window;
static uint64_t cold26=100,z8_sleeps,z8_failures;
static uint64_t c22_now(void) { assert(!c25_window && c19.busy); return 110; }
#define hakios_say printf
static bool c19_idle(void) { return true; }
static bool c18_rebind(struct b5f_state *a,int *q) { assert(c25_window);return true; }
static bool c16_restart(struct b5f_state *a,int *q) { return true; }
static bool c19_render(struct b5f_state *a,int q) { return true; }
''' + section(service, 'static __attribute__((noinline)) bool c19_submit', 'static __attribute__((noinline)) bool c19_client') + r'''
int main(void) {
    display(1,1,1,1,15,0,1,true);
    display(1,1,1,1,16,1,2,true);
    display(1,0,1,1,16,0,3,true);
    display(1,1,1,2,16,0,4,true);
    display(2,2,1,1,16,0,5,true);
    display(1,1,1,1,16,0,6,false);
    assert(!manet_z15b_shown);
    run(242000,243925,0,244000);
    run(242000,244135,0,244136);
    run(242000,244818,0,244824);
    run(244250,244350,0,244360);
    run(242000,245500,0,0);
    run(246000,244000,0,0);
    run(242000,244800,244160,0);
    c19.online=1;c19.done=c16_warm=3;
    c19.busy=1;assert(!c19_submit(4,0xff2655b0) && !c25_window);
    c19.busy=0;assert(!c19_submit(5,0xff2655b0) && !c25_window);
    assert(!c19_submit(4,0) && !c25_window);
    assert(c19_submit(4,0xff2655b0) && c25_window && !c19.busy);
    c25_window=0;assert(!c19_submit(4,0xff2655b0) && !c25_window);
    puts("z15b: service ownership, delayed/invalid frames, timeout, physical input, 4x26 gestures OK");
}
'''

with tempfile.TemporaryDirectory() as tmp:
    for cc in ('gcc', 'clang-21'):
        exe = Path(tmp)/cc
        subprocess.run([cc, '-std=gnu11', '-Werror', '-O1', '-fsanitize=address,undefined',
                        '-fno-sanitize-recover=all', '-x', 'c', '-', '-o', exe],
                       input=test, text=True, check=True)
        print(cc, flush=True)
        subprocess.run([exe], check=True)
