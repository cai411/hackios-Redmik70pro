"""Exercise the staged Control Center idle update with a simulated UIKit tree."""
from pathlib import Path
import runpy
import subprocess
import tempfile


def test():
    t = Path(__file__).resolve().parent
    source = runpy.run_path(str(t/'manet-z104-user.py'))['inputs']()
    attach = runpy.run_path(str(t/'manet-z105-cc.py'))['attach']
    parts = attach(source.copy())
    assert list(k for k in source if source[k] != parts[k]) == ['manet-z87-cc.inc']
    cc = parts['manet-z87-cc.inc'].decode()
    focus = parts['manet-z87-focus.inc'].decode()
    assert cc.count('manet-z105c: tried=%u done=%u us=%u') == 1
    assert cc.count('c105c_properties(') == 2
    try:
        attach(parts.copy())
    except ValueError:
        pass
    else:
        raise AssertionError('duplicate hook accepted')
    idle = focus[focus.index('static int c86_idle('):focus.index('static void c86_buttons(')]
    code = cc[cc.index('static unsigned c105c_tried'):cc.index('static void (*c80_op4_orig)')]
    report = next(s for s in cc.splitlines() if 'manet-z105c:' in s)
    src = r'''
#include <assert.h>
#include <stdint.h>
#include <string.h>
#include <stdio.h>
typedef unsigned id;
enum { cls=1,coord,ctrl,root,page,root_view,page_view };
static unsigned c60_closed,c79_ups=3,c79_status=8,c79_was=3,c79_views=3;
static unsigned main_thread=1,missing,late,disabled,alternative,calls,walks,lookups;
static int visible,dismissing,hidden=1;
static struct { unsigned active; } z23_clock;
static uint64_t stamp=100,c80_query,c80_layout;
static unsigned c80_recognizers,c80_headers;
static uint64_t z23_now(void){return stamp;}
static int pthread_main_np(void){return main_thread;}
static id objc_getClass(const char *name){
    assert(main_thread && !strcmp(name,"SBControlCenterCoordinator"));return cls;
}
static id c79_get(id obj,const char *key){
    assert(main_thread);lookups++;
    if(!obj)return 0;
    id result=0;
    if(!strcmp(key,"sharedInstanceIfExists")){assert(obj==cls);result=coord;}
    else if(!strcmp(key,"embeddedDisplayControlCenterController")){
        assert(obj==coord);result=alternative?0:ctrl;
    }else if(!strcmp(key,"_mostPresentableControlCenterController")){
        assert(obj==coord);result=ctrl;
    }else if(!strcmp(key,"viewController")){assert(obj==ctrl);result=root;}
    else if(!strcmp(key,"pagingViewController")){assert(obj==root);result=page;}
    else if(!strcmp(key,"viewIfLoaded")){
        assert(obj==root || obj==page);result=obj==root?root_view:page_view;
    }else assert(!strcmp(key,"queryAllTopLevelBlockingGestureRecognizers") ||
                 !strcmp(key,"overlayHeaderView") || !strcmp(key,"overlayHeaderBackgroundView") ||
                 !strcmp(key,"moduleContainerView"));
    return result==missing?0:result;
}
static int c79_bool(id obj,const char *key){
    if(!obj)return -1;
    if(!strcmp(key,"isHidden")){assert(obj==root_view);return hidden;}
    assert(obj==ctrl);
    if(!strcmp(key,"isVisible"))return visible;
    assert(!strcmp(key,"isPresentedOrDismissing"));
    if(late==1)stamp=200;
    if(late==2)z23_clock.active=1;
    if(late==3)c60_closed=1;
    if(late==4)c79_ups=4;
    return dismissing;
}
static void c105c_properties(id,id,uint64_t);
static int c79_call(id obj,const char *key){
    assert(obj==page_view && !strcmp(key,"updatePropertiesIfNeeded"));
    if(disabled)return 0;
    assert(!walks && calls==0);calls++;
    c105c_properties(root,page,200); /* Nested entry while the call is in progress. */
    stamp+=43;return 1;
}
static unsigned c80_count(id item){assert(!item);return 0;}
static void c80_walk(id item,unsigned depth,uint64_t until){
    assert(item==page && depth==7 && until==50100);walks++;
}
''' + idle + code + r'''
static void rejected(void){
    c105c_properties(root,page,200);
    assert(!c105c_tried && !c105c_done && !c105c_us && !calls);
}
int main(void){
    main_thread=0;rejected();main_thread=1;
    c60_closed=1;rejected();c60_closed=0;
    z23_clock.active=1;rejected();z23_clock.active=0;
    c79_ups=2;rejected();c79_ups=4;rejected();c79_ups=3;
    stamp=0;rejected();stamp=200;rejected();stamp=100;
    c79_status=7;rejected();c79_status=8;
    for(unsigned i=0;i<3;i++){
        c79_was=i;rejected();c79_was=3;c79_views=i;rejected();c79_views=3;
    }
    c105c_properties(0,page,200);c105c_properties(root,0,200);assert(!lookups);
    for(missing=coord;missing<=page_view;missing++)rejected();
    missing=0;
    c105c_properties(99,page,200);c105c_properties(root,99,200);
    assert(!c105c_tried && !calls);
    hidden=-1;rejected();hidden=0;rejected();hidden=1;
    visible=1;rejected();visible=-1;rejected();visible=0;
    dismissing=1;rejected();dismissing=-1;rejected();dismissing=0;
    for(late=1;late<=4;late++){
        rejected();stamp=100;z23_clock.active=0;c60_closed=0;c79_ups=3;
    }
    late=0;disabled=1;c105c_properties(root,page,200);
    disabled=0;c105c_properties(root,page,200);
    assert(c105c_tried==1 && !c105c_done && !calls);
    c105c_tried=0;alternative=1;c80_prepare(root,page);
    c105c_properties(root,page,200);
    assert(c105c_tried==1 && c105c_done==1 && calls==1 && walks==1);
    assert(!c80_query && !c80_recognizers && !c80_headers);
    assert(c80_layout==43 && c105c_us==43);
#define say printf
''' + report + r'''
    return 0;
}
'''
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp)/'props.c'
        f.write_text(src)
        exe = f.with_suffix('.exe')
        subprocess.run(['clang','-std=c11','-Wall','-Werror','-save-temps=obj',f,'-o',exe],
                       cwd=tmp,check=True)
        line = subprocess.check_output([exe],text=True)
        assert line == 'manet-z105c: tried=1 done=1 us=43\n',line
    print('PASS main queue, existing hidden hierarchy, idle deadline, reentry, selector and timing')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    test()
