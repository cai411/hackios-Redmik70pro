from pathlib import Path
import subprocess,tempfile

t=Path(__file__).parent
cc=(t/'manet-z84-cc.inc').read_text()
visit=cc[cc.index('static unsigned c83_seen'):cc.index('static void c80_prepare(')]
assert visit in (t.parent/'out/z84-final-parts/manet-z84-cc.inc').read_text()
src=r'''
#include <assert.h>
#include <stdint.h>
#include <string.h>
#include <stdio.h>
typedef unsigned id,SEL,Class;
static unsigned c60_closed,c79_ups=3,dirty,calls,stop_after,children;
static struct { unsigned active; } z23_clock;
static uint64_t stamp;
static uint64_t z23_now(void){return ++stamp;}
static id c79_get(id v,const char *s){
    if(!strcmp(s,"layer"))return v+100;
    assert(!strcmp(s,"subviews"));return v==1?900:0;
}
static int c79_bool(id layer,const char *s){
    assert(layer>=101 && !strcmp(s,"needsLayout"));return dirty && layer>101;
}
static int c79_call(id layer,const char *s){
    assert(dirty && layer>=1 && !strcmp(s,"layoutIfNeeded"));
    if(++calls==stop_after)z23_clock.active=1;
    return 1;
}
static unsigned c80_count(id items){return items==900?children:0;}
#define sel_registerName(key) 1
#define c79_signature(c,k,s) 1
static id objc_msgSend(id items,SEL at,unsigned long i){assert(i<children);return i+2;}
'''+visit+r'''
static void reset(void){
    c83_seen=c83_candidates=c83_dirty=c83_stop=c83_display=calls=stamp=stop_after=0;
    z23_clock.active=0;dirty=1;children=100;
}
int main(void){
    reset();c84_visit(1,18,12000);assert(calls==24 && c83_stop);
    reset();dirty=0;c84_visit(1,18,12000);assert(!calls && c83_candidates==101);
    reset();stop_after=3;c84_visit(1,18,12000);assert(calls==3 && c83_stop);
    reset();c84_visit(1,18,1);assert(!calls && c83_stop);
    reset();c84_visit(1,1,12000);assert(!calls && c83_seen==1);
    reset();c60_closed=1;c84_visit(1,18,12000);assert(!calls && c83_stop);
    reset();c60_closed=0;c79_ups=4;c84_visit(1,18,12000);assert(!calls && c83_stop);
    puts("PASS clean/dirty layout requests, cap, active gesture, expiry, depth, closed session and phase");
}
'''
with tempfile.TemporaryDirectory() as tmp:
    f=Path(tmp)/'prep.c'
    f.write_text(src)
    exe=f.with_suffix('.exe')
    subprocess.run(['clang','-std=c11',f,'-o',exe],check=True)
    subprocess.run([exe],check=True)
