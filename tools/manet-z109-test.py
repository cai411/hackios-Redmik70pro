"""Compile the actual idle path and run previous fixtures on the z109 stage."""
from pathlib import Path
import runpy,subprocess,tempfile,sys
t=Path(__file__).resolve().parent
u=runpy.run_path(str(t/'manet-z109-user.py'))
stage=u['stage']
for name,data in u['inputs']().items():
    assert (stage/name).read_bytes()==data,name

def focus():
    part=(stage/'manet-z87-focus.inc').read_text()
    src=r'''
#include <stdio.h>
#include <assert.h>
#include <stdint.h>
#include <string.h>
typedef unsigned id,SEL,Class;
static uint64_t stamp;
static unsigned c60_closed,c79_ups=3,c86_conn=7,init,missing;
static unsigned status[8],n=7,cost=500,loads;
static struct {unsigned active;} z23_clock;
static uint64_t z23_now(void){return stamp;}
#define object_getClass(o) (o)
#define sel_registerName(o) 2
#define c79_signature(o,s,t) ((o)&&!missing)
static id c79_get(id o,const char *key){return !strcmp(key,"window")?0:11;}
static unsigned c80_count(id obj){assert(obj==11);return n;}
static int c79_bool(id obj,const char *key){
    if(!strcmp(key,"isHidden"))return 0;
    if(!strcmp(key,"isCollapsedViewInitialized"))return init;
    assert(!strcmp(key,"isViewLoaded"));return obj==7?1:status[obj-30];
}
static int c79_call(id obj,const char *key){
    if(!strcmp(key,"layoutIfNeeded"))return obj==11;
    assert(!strcmp(key,"loadViewIfNeeded")&&!status[obj-30]);
    status[obj-30]=1;loads++;stamp+=cost;return 1;
}
static id objc_msgSend(id arr,SEL sel,unsigned long i){
    assert(arr==11 && sel==2 && i<n);return 30+i;
}
'''
    src+=part[part.index('static unsigned c86_found'):part.index('static void (*c86_collapse_orig')]
    src+=r'''
int main(void){

    assert(!c86_idle(1,0,3,1,2)&&!c86_idle(0,1,3,1,2)&&!c86_idle(0,0,4,1,2));
    assert(!c86_idle(0,0,3,0,2)&&!c86_idle(0,0,3,2,2));
    stamp=10;
    c86_buttons(8,50000);assert(!c86_found);
    init=1;c86_buttons(7,50000);assert(!loads);
    init=0;c86_found=0;missing=1;c86_buttons(7,50000);assert(!loads);
    missing=0;c86_found=0;n=13;c86_buttons(7,50000);assert(!loads);
    c86_found=0;n=7;status[1]=1;c86_buttons(7,50000);c86_buttons(7,50000);
    assert(loads==6 && c86_ready==1 && c86_loaded==6 && c86_prep_us==3000);
    assert(c87_compact==1 && c87_layout==1);
    c86_found=0;c86_buttons(7,50000);assert(c87_compact==8 && c87_layout==8 && loads==6);
    c86_found=0;cost=8000;memset(status,0,sizeof(status));c86_buttons(7,50000);
    assert(c86_stop && loads==9);
    puts("PASS collapsed views, exact class, loaded/initialized, unavailable selector, cap, deadline and one-shot");
}
'''
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/'focus.c'
        f.write_text(src)
        exe=f.with_suffix('.exe')
        subprocess.run(['clang','-std=c11',f,'-o',exe],check=True)
        subprocess.run([exe],check=True)

def fixture(name):
    path=t/('manet-z85-'+name+'.py')
    src=path.read_text().replace('z85-final-parts','z109-final-parts').replace('manet-z85-user.py','manet-z109-user.py')
    src=src.replace("(t/'manet-z85-cc.inc')","(stage/'manet-z87-cc.inc')").replace("(tools/'manet-z85-cc.inc')","(stage/'manet-z87-cc.inc')")
    src=src.replace('z109-final-parts/manet-z85-cc.inc','z109-final-parts/manet-z87-cc.inc')
    src=src.replace('#define c79_observe()', '#define c86_observe() ((void)0)\n#define c79_observe()')
    src=src.replace('src=path.read_text()',"""src=path.read_text().replace('z85-final-parts','z109-final-parts').replace('manet-z85-user.py','manet-z109-user.py')""")
    exec(compile(src,str(path),'exec'),dict(__file__=str(path),stage=stage))

if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    if sys.argv[1:]==['--graphics']:
        runpy.run_path(str(t/'manet-z109-strip-test.py'))
        runpy.run_path(str(t/'manet-z109-queue-test.py'))
        runpy.run_path(str(t/'manet-z109-deadline-test.py'))
        runpy.run_path(str(t/'manet-z109-layer-test.py'))
        runpy.run_path(str(t/'manet-z109-stack.py'))
        runpy.run_path(str(t/'manet-z109-dual-test.py'))
        runpy.run_path(str(t/'manet-z109-panel-test.py'))
        for item in ('stack-test','test','sample-test','fallback','replay'):fixture(item)
    elif not sys.argv[1:]:
        focus()
        for item in ('prep-test','cc-test','flush-test'):fixture(item)
    else:raise SystemExit('optional --graphics')
