"""Separate z24 desktop sources. Never modify staged z23 files."""
from pathlib import Path
import runpy
import sys

tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z23-user.py'))
base=prior['base']
stage=tools.parent/'out/z24-parts'
library=stage/'libhakios26.dylib'
library_pin='d4a1dcaca0d94e6151634e13652c404322fe899fb66e28ba9570958b49f68eba'

def inputs():
    parts=prior['inputs']()
    runpy.run_path(str(tools/'manet-z24-wake-user.py'))['apply'](parts)
    def edit(name,key,value):
        parts[name]=base['once'](parts[name],key.encode(),value.encode())
    parts['manet-z24-client.inc']=(tools/'manet-z24-client.inc').read_bytes()
    key='#include "manet-z23-client.inc"'
    edit('manet-z16f1-client.inc',key,key+'\n#include "manet-z24-client.inc"')
    ca='manet-z23-client.inc'
    edit(ca,'static void c23_init(void){','''static uint64_t c24_touch_until;
static void c24_init(void);
static void c24_publish(void);
static void c23_init(void){''')
    edit(ca,'    ZB_SET(c23_active,1);','    c24_init();\n    ZB_SET(c23_active,1);')
    # Keep the same audit for direct and asynchronous jobs. In the latter
    # case publish ready only after the worker finishes the audit.
    edit(ca,'static void c23_issue(void *unused){','''static int c23_accept(void);
static void c23_store(unsigned index);
static int c24_pass;
static void c23_issue(void *unused){''')
    edit(ca,'''    if(c23_accept()){
        for(unsigned i=0;i<c23_count;i++)c23_store(i);
        c23_rows+=c23_count;
    }''','    if(c24_pass && c23_pending==2)c24_publish();')
    edit(ca,'    c23_answer=r;','''    c23_answer=r;
    if(c23_pending){
        c24_pass=c23_accept();
        if(c24_pass && c23_pending==1){
            for(unsigned i=0;i<c23_count;i++)c23_store(i);
            c23_rows+=c23_count;
        }
    }''')
    edit(ca,'    if(!c23_collect() || !c23_window() || c23_sent>=',
         '''    uint64_t now24=c23_time();
    if(now24<ZB_GET(c24_touch_until) || !c23_collect() || !c23_window() || c23_sent>=''')
    edit(ca,'c23_time()<c23_next','now24<c23_next')
    edit(ca,'if(c23_begin(group-1,C23_N,C23_ROWS)){',
         'if(c23_time()>=ZB_GET(c24_touch_until) && c23_begin(group-1,C23_N,C23_ROWS)){')
    edit(ca,'if(!c23_begin(group-1,w,h))goto done;',
         'if(c23_time()<ZB_GET(c24_touch_until) || !c23_begin(group-1,w,h))goto done;')
    edit(ca,'if(flags!=16 && flags!=0)return 0;',
         'if((flags!=16 && flags!=0) || c23_time()<ZB_GET(c24_touch_until))return 0;')
    edit('display.c','            zc_touch(t.type);',
         '''            if(t.type==HAKIOS_TOUCH_DOWN)ZB_SET(c24_touch_until,micros(read_at)+16667);
            zc_touch(t.type);''')
    key='zd_sample(N,zc_ref##N,sd,n,d,flags);'
    edit('manet-z16e-render.inc',key,'unsigned epoch24=ZB_GET(c24_epoch); \\\n        '+key+
         ' \\\n        if(epoch24)c24_note(N,sd,n,d,epoch24);')
    key='    if(n==256){ze_draw6'
    edit('manet-z16f-render.inc',key,'''    if(!mask && n && n<=CA23_WIDTH && !ZB_GET(zf_reject[3]) &&
       c24_pair(fg,bg,dst,(unsigned)n))return;
'''+key)
    key='int r = IOMobileFramebufferSwapBegin(fb, token);'
    edit('display.c',key,key+'\n    if(!r)c24_begin((uintptr_t)fb);')
    key='int r = IOMobileFramebufferSwapEnd(fb);'
    edit('display.c',key,'c24_end((uintptr_t)fb);\n    '+key+'\n    if(r && ZB_GET(c23_active))c24_stop();')
    edit('manet-z16f1-ready.inc','    c23_dump();','    c23_dump();\n    c24_dump();')
    return parts

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')
