"""Check z85 idle scheduling using mock scene and view state, without touching a phone."""
from pathlib import Path
import subprocess,tempfile
tools=Path(__file__).resolve().parent
text=(tools/'manet-z85-cc.inc').read_text()
assert text==(tools.parent/'out/z85-final-parts/manet-z85-cc.inc').read_text()
src=r'''
#include <stdint.h>
#include <assert.h>
#include <string.h>
#include <stdio.h>
typedef unsigned id;
static uint64_t stamp=500;
static void c80_prepare(id root,id page){assert(root && page);}
static unsigned visible,dismissing,missing,load,layout,c60_closed,caught;
static struct { unsigned active; } z23_clock;
static void (*pending)(void*);
static uint64_t z23_now(void){return ++stamp;}
#define c78_cpu z23_now
#define pthread_main_np() 1
#define dispatch_after_f(t,q,p,fn) do {assert(!pending && (t)==550000000LL);pending=(fn);}while(0)
#define dispatch_time(a,b) (b)
#define objc_getClass(name) 1
#define c79_observe() ((void)0)
static id c79_get(id obj,const char *key){
    if(!obj || missing)return 0;
    if(!strcmp(key,"viewIfLoaded"))return obj;
    return obj+1;
}
static int c79_bool(id obj,const char *key){
    if(!strcmp(key,"isVisible"))return visible;
    if(!strcmp(key,"isPresentedOrDismissing"))return dismissing;
    assert(!strcmp(key,"isViewLoaded"));return !!(load&(1u<<obj));
}
static int c79_call(id obj,const char *key){
    if(!strcmp(key,"loadViewIfNeeded")){assert(!(load&(1u<<obj)));load|=1u<<obj;}
    else{assert(!strcmp(key,"layoutIfNeeded"));layout++;}
    return 1;
}
int manet_z79_protected(void (*fn)(void)){if(caught)return 0;fn();return 1;}
'''
src+=text[text.index('static unsigned c79_ups'):text.index('static void (*c79_pan_orig')]
src+=text[text.index('static int c79_view('):text.index('static void c79_report(')]
src+=r'''
int main(void){
    c79_after_up();c79_after_up();assert(!pending);
    c79_after_up();assert(pending);
    stamp+=550000;
    pending(NULL);
    if(z23_clock.active || stamp>1100500){assert(!load && !layout && c79_status==1);}
    else if(caught)assert(!load && c79_status==9);
    else if(missing)assert(!load && c79_status==2);
    else if(visible || dismissing)assert(!load && !layout && c79_status==4);
    else assert(load==48 && c79_views==3 && layout==2 && c79_status==8);
    pending=NULL;
    c79_after_up();assert(!pending);
    return 0;
}
'''
with tempfile.TemporaryDirectory() as d:
    dir=Path(d)
    source=dir/'idle.c'
    cases=['','load=48;','visible=1;','dismissing=1;','missing=1;','caught=1;','z23_clock.active=1;','stamp+=600000;']
    for condition in cases:
        source.write_text(src.replace('    stamp+=550000;',condition+'    stamp+=550000;'))
        subprocess.run(['clang','-std=c11','idle.c','-o','idle.exe'],cwd=d,check=True)
        subprocess.run([str(dir/'idle.exe')],cwd=d,check=True)
    print('PASS',len(cases),'idle and busy cases, existing views, presentation, expiry and exception guards')
