"""Exercise the actual event and deferred-flush functions against a fake clock."""
import runpy
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

t=Path(__file__).resolve().parent
u=runpy.run_path(str(t/'manet-z85-user.py'))
src=u['inputs']()['manet-z60-pacing.inc'].decode()
code=src[src.index('struct c60_row {'):src.index('static void c60_install_input')]
code=code.replace('((void(*)(id,SEL))objc_msgSend)((id)c60_tx,c60_flush_sel);','send_flush();')
code=code.replace('((long(*)(id,SEL))objc_msgSend)(event,c60_type)','event_type')
assert 'objc_msgSend' not in code
cc=(t/'manet-z85-cc.inc').read_text()
track=(cc[cc.index('static unsigned c79_ups'):cc.index('static void (*c79_pan_orig')]
       +cc[cc.index('static void c79_record('):cc.index('static void c79_pan(')])
src=r''' 
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "manet-z60-pacing.h"
typedef int id, SEL, Class;
static unsigned z23_link=1,event_type,issued,inside,cost=1000;
static uint64_t now=100000;
static struct { unsigned active; } z23_clock={1};
static uint64_t z23_now(void){return now;}
#define c78_cpu z23_now
#define pthread_main_np() 1
static void (*pending)(void*);
#define dispatch_async_f(q,arg,fn) do {assert(!pending);pending=fn;}while(0)
static void send_flush(void){assert(!inside);issued++;now+=cost;}
'''+code+r'''
'''+track+r'''
static unsigned duration,nested,source=1;
static void reset_first(void){
    c81_first=c81_return=c81_status=c81_begin=c81_done=0;
}
static void original(id obj,SEL cmd,id event){
    if(inside)return;
    inside=1;
    if(duration){
        c81_sources|=source;
        uint64_t outer=c81_enter();now+=10;
        uint64_t inner=c81_enter();now+=30;
        c79_record(5,inner);now+=duration-40;
        c79_record(4,outer);
        if(nested)c60_event(obj,cmd,event);
    }
    now+=50;inside=0;
}
static void run_queue(void){
    void (*fn)(void*)=pending;pending=NULL;assert(fn);fn(NULL);
}
int main(void){
    c79_ups=3;c60_tx=1;c60_original=original;c60_n=134;
    c60_event(1,1,1);assert(pending && !issued);
    duration=131864;c60_event(1,1,1);
    assert(c81_event==135 && c81_status==1 && !issued && c81_pending);
    assert(!c81_begin && !c81_done && !c83_overflow && c83_self[4]==duration-30 && c83_self[5]==30);
    assert(c81_union==duration && c81_span[5]==30 && !c81_level);
    run_queue();assert(issued==1 && !c60_queued);
    duration=0;now+=20000;c60_event(1,1,1);run_queue();assert(issued==2);
    duration=30000;now+=20000;c60_event(1,1,1);assert(issued==2 && pending);
    run_queue();assert(issued==3);
    reset_first();duration=16616;c60_event(1,1,1);assert(c81_status==1 && pending);
    run_queue();assert(issued==4);
    reset_first();duration=17000;c60_slow=2;c60_event(1,1,1);assert(!pending && issued==4);
    reset_first();c60_slow=0;z23_clock.active=0;c60_event(1,1,1);assert(!pending && issued==4);
    reset_first();z23_clock.active=1;nested=1;c60_event(1,1,1);
    assert(c81_status==1 && issued==4 && pending);run_queue();assert(issued==5);
    reset_first();nested=0;cost=10000;source=2;c60_event(1,1,1);
    assert(c81_status==1 && !c60_slow && pending && issued==5);run_queue();assert(issued==6 && c60_slow==1);
    reset_first();source=0;cost=1000;c60_event(1,1,1);
    assert(!c81_status && !c81_union && pending && issued==6);run_queue();
    reset_first();source=3;c79_ups=2;c60_event(1,1,1);assert(!c81_status && issued==7);
    puts("PASS event attribution, nested measurement, either entry, unrelated and earlier gestures");
    puts("PASS exclusive time, no inline flush, async coalescing, one-shot, fast path, slow guard, idle and nesting");
}
'''
with TemporaryDirectory() as d:
    f=Path(d)/'event.c'
    f.write_text(src)
    exe=f.with_suffix('.exe')
    subprocess.run(['clang','-std=c11','-I',t,f,'-o',exe],check=True)
    subprocess.run([exe],check=True)
