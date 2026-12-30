"""Compile the actual idle path and run previous fixtures on the z86 stage."""
from pathlib import Path
import runpy,subprocess,tempfile,sys
t=Path(__file__).resolve().parent
u=runpy.run_path(str(t/'manet-z86-user.py'))
stage=u['stage']
for name,data in u['inputs']().items():
    assert (stage/name).read_bytes()==data,name

def focus():
    part=(stage/'manet-z86-focus.inc').read_text()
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
#define c79_get(o,key) 11
static unsigned c80_count(id obj){assert(obj==11);return n;}
static int c79_bool(id obj,const char *key){
    if(!strcmp(key,"isCollapsedViewInitialized"))return init;
    assert(!strcmp(key,"isViewLoaded"));return obj==7?1:status[obj-30];
}
static int c79_call(id obj,const char *key){
    assert(!strcmp(key,"loadViewIfNeeded")&&!status[obj-30]);
    status[obj-30]=1;loads++;stamp+=cost;return 1;
}
static id objc_msgSend(id arr,SEL sel,unsigned long i){
    assert(arr==11 && sel==2 && i<n);return 30+i;
}
'''
    src+=part[part.index('static unsigned c86_found'):part.index('static void (*c86_collapse_orig')]
    src+=part[part.index('static int c86_target'):part.index('static void c86_layout_glass')]
    src+=r'''
int main(void){
    for(unsigned v=0;v<64;v++)
        assert(c86_target(v&1,v&2,v&4,v&8,v&16,v&32)==(v==19));
    assert(!c86_idle(1,0,3,1,2)&&!c86_idle(0,1,3,1,2)&&!c86_idle(0,0,4,1,2));
    assert(!c86_idle(0,0,3,0,2)&&!c86_idle(0,0,3,2,2));
    stamp=10;
    c86_buttons(8,50000);assert(!c86_found);
    init=1;c86_buttons(7,50000);assert(!loads);
    init=0;c86_found=0;missing=1;c86_buttons(7,50000);assert(!loads);
    missing=0;c86_found=0;n=13;c86_buttons(7,50000);assert(!loads);
    c86_found=0;n=7;status[1]=1;c86_buttons(7,50000);c86_buttons(7,50000);
    assert(loads==6 && c86_ready==1 && c86_loaded==6 && c86_prep_us==3000);
    c86_found=0;cost=8000;memset(status,0,sizeof(status));c86_buttons(7,50000);
    assert(c86_stop && loads==9);
    puts("PASS 64 glass conditions, exact class, loaded/initialized, unavailable selector, cap, deadline and one-shot");
}
'''
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/'focus.c'
        f.write_text(src)
        exe=f.with_suffix('.exe')
        subprocess.run(['clang','-std=c11',f,'-o',exe],check=True)
        subprocess.run([exe],check=True)

def glass():
    # Substitute C++ closures and a mock CA transaction for the iOS runtime.
    # The original layout call, change flag, counts and cleanup come from the stage.
    part=(stage/'manet-z86-focus.inc').read_text()
    fn=part[part.index('static void c86_layout_glass'):part.index('static void c86_report')]
    fn=fn.replace('__block ','').replace('^{','[&](){')
    fn=fn.replace('((BOOL(*)(id,SEL))objc_msgSend)','getActions')
    fn=fn.replace('((void(*)(id,SEL,BOOL))objc_msgSend)','setActions')
    src=r'''
#include <cassert>
#include <cstdint>
#include <cstdio>
using id=unsigned;
using SEL=unsigned;
using BOOL=bool;
const BOOL YES=true,NO=false;
static unsigned c86_tx,c86_disabled=1,c86_disable=2,c86_layout,c86_muted,c86_already,c86_restored,c86_inside;
static uint64_t ticks,c86_glass_us;
static bool disabled,fail;
static unsigned called,changes;
static uint64_t z23_now(){return ++ticks;}
static BOOL getActions(id tx, SEL s){assert(tx==1 && s==1);return disabled;}
static void setActions(id tx, SEL s, BOOL x){assert(tx==1 && s==2 && x!=disabled);changes++;disabled=x;}
template<class Work,class Cleanup>void manet_z86_finally(Work w,Cleanup c){
    try {w();}catch(...){c();throw;}
    c();
}
static void layout(id obj,SEL sel){
    assert(obj==12 && sel==9 && c86_inside==1 && (!c86_tx || disabled));
    called++;
    if(fail)throw 7;
}
'''+fn+r'''
int main(){
    for(unsigned bits=0;bits<8;bits++){
        c86_tx=bits&1;disabled=!!(bits&2);fail=!!(bits&4);
        bool saved=disabled;
        try {c86_layout_glass(12,9,layout);assert(!fail);}
        catch(int value){assert(fail && value==7);}
        assert(disabled==saved && !c86_inside && called==bits+1 && c86_muted==c86_restored);
    }
    assert(c86_layout==8 && changes==4 && c86_already==2 && c86_muted==2);
    puts("PASS 8 mock transaction cases including original exception, existing disabled actions and missing API");
}
'''
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/'glass.cpp'
        f.write_text(src)
        exe=f.with_suffix('.exe')
        subprocess.run(['clang++','-std=c++17','-static',f,'-o',exe],check=True)
        subprocess.run([exe],check=True)

def fixture(name):
    path=t/('manet-z85-'+name+'.py')
    src=path.read_text().replace('z85-final-parts','z86-final-parts').replace('manet-z85-user.py','manet-z86-user.py')
    src=src.replace("(t/'manet-z85-cc.inc')","(stage/'manet-z86-cc.inc')").replace("(tools/'manet-z85-cc.inc')","(stage/'manet-z86-cc.inc')")
    src=src.replace('z86-final-parts/manet-z85-cc.inc','z86-final-parts/manet-z86-cc.inc')
    src=src.replace('#define c79_observe()', '#define c86_observe() ((void)0)\n#define c79_observe()')
    src=src.replace('src=path.read_text()',"""src=path.read_text().replace('z85-final-parts','z86-final-parts').replace('manet-z85-user.py','manet-z86-user.py')""")
    exec(compile(src,str(path),'exec'),dict(__file__=str(path),stage=stage))

if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    if sys.argv[1:]==['--graphics']:
        for item in ('stack-test','test','sample-test','fallback','replay'):fixture(item)
    elif not sys.argv[1:]:
        focus()
        glass()
        for item in ('prep-test','cc-test','flush-test'):fixture(item)
    else:raise SystemExit('optional --graphics')
