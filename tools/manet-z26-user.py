"""z26 swap diagnostics and bounded content-only sampling outside swaps."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z25-user.py'))
base=prior['base']
stage=tools.parent/'out/z26-parts'
library=stage/'libhakios26.dylib'
library_pin='af2432cb5f4311116d34462324121fe64e6a64974c456ff10d914ee2f3174b28'
def inputs():
    parts=prior['inputs']()
    def edit(name,key,value):
        parts[name]=base['once'](parts[name],key.encode(),value.encode())
    c='manet-z24-client.inc'
    parts['manet-z26-client.inc']=(tools/'manet-z26-client.inc').read_bytes()
    edit(c,'static void c24_init(void){','#include "manet-z26-client.inc"\nstatic void c24_init(void){')
    edit(c,'''static void c24_begin(uintptr_t fb){
    if(!ZB_GET(c23_active) || ZB_GET(c24_disabled))return;''','''static void c24_begin(uintptr_t fb){
    if(!ZB_GET(c23_active)){ZB_ADD(c26_inactive);return;}
    if(ZB_GET(c24_disabled)){ZB_ADD(c26_disabled);return;}''')
    edit(c,'''    if(!ZB_GET(c24_fb) && (!group || group>2 || !c23_window() ||
       c23_time()<ZB_GET(c24_touch_until)))return;''','''    if(!ZB_GET(c24_fb)){
        if(!group || group>2){ZB_ADD(c26_group);return;}
        if(!c23_window()){ZB_ADD(c26_closed);return;}
        if(c23_time()<ZB_GET(c24_touch_until)){ZB_ADD(c26_touch);return;}
    }''')
    edit('display.c','    if(!r)c24_begin((uintptr_t)fb);','''    ZB_ADD(c26_begin);
    if(!r)c24_begin((uintptr_t)fb);else ZB_ADD(c26_error);''')
    edit('display.c','c24_end((uintptr_t)fb);','ZB_ADD(c26_end);c24_end((uintptr_t)fb);')
    k='int r = IOMobileFramebufferSwapSetLayer(fb, layer, surface, bounds, frame, flags);'
    edit('display.c',k,k+'''
    if(!r && surface && ZB_GET(c23_active)){
        ZB_ADD(c26_layer);
        if(layer>0)ZB_ADD(c26_nonzero);
        ZB_SET(c26_sid,IOSurfaceGetID(surface));
    }''')
    edit('manet-z16e-render.inc','unsigned epoch24=ZB_GET(c24_epoch);',
         'unsigned epoch24=(N==1 || N==2)?c26_scope():ZB_GET(c24_epoch);')
    edit(c,'if(!epoch || epoch!=ZB_GET(c24_epoch) || ZB_GET(c24_disabled) || !c23_window())return;',
         'if(!epoch || (!(epoch&C26_BUCKET) && epoch!=ZB_GET(c24_epoch)) || ZB_GET(c24_disabled) || !c23_window())return;')
    edit(c,'ZB_ADD(c24_samples);','ZB_ADD(c24_samples);if(epoch&C26_BUCKET)ZB_ADD(c26_scope_rows);')
    edit(c,'ZB_ADD(c24_exact);','ZB_ADD(c24_exact);if(epoch&C26_BUCKET)ZB_ADD(c26_scope_exact);')
    edit(c,'    unsigned epoch=ZB_GET(c24_epoch);','''    unsigned epoch=c24_recent[0].epoch;
    if(!ZB_GET(c24_epoch) && ZB_GET(zb_active))ZB_ADD(c26_outside);''')
    edit(c,'    f->epoch=b->epoch=0;','''    f->epoch=b->epoch=0;
    if(epoch!=c26_scope()){ZB_ADD(c26_invalid);return 0;}
    ZB_ADD(c26_matched);''')
    edit(c,'       zb_partial(fg,bg,4*n) || zb_partial(fg,dst,4*n) || zb_partial(bg,dst,4*n) ||',
         '''       zb_partial(fg,bg,4*n) || zb_partial(fg,dst,4*n) || zb_partial(bg,dst,4*n)){
        ZB_ADD(c26_geometry);return 0;
    }
    if(''')
    edit(c,'if(epoch==ZB_GET(c24_epoch) && c23_window()', 'if(epoch==c26_scope() && c23_window()')
    edit(c,'epoch!=ZB_GET(c24_epoch) || ZB_GET(c24_disabled) || c23_pending','epoch!=c26_scope() || ZB_GET(c24_disabled) || c23_pending')
    edit(c,'ZB_ADD(c24_pairs);','ZB_ADD(c24_pairs);if(epoch&C26_BUCKET)ZB_ADD(c26_scope_pairs);')
    edit(c,'ZB_ADD(c24_sent);','ZB_ADD(c24_sent);if(epoch&C26_BUCKET)ZB_ADD(c26_scope_jobs);')
    edit(c,'        if(!hit)c24_capture','        if(hit && (epoch&C26_BUCKET))ZB_ADD(c26_hits);\n        if(!hit)c24_capture')
    edit(c,'    if(c24.n>=w &&','    if(!(epoch&C26_BUCKET) && c24.n>=w &&')
    edit(c,'static void c24_dump(void){','static void c24_dump(void){\n    c26_dump();')
    k='    if(!mask && n && n<=CA23_WIDTH && !ZB_GET(zf_reject[3]) &&'
    edit('manet-z16f-render.inc',k,'''    if(ZB_GET(zb_active)){
        ZB_ADD(c26_blends);
        if(mask)ZB_ADD(c26_masked);
        if(ZB_GET(zc_group)==2)ZB_ADD(c26_down);
    }
'''+k)
    return parts

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')
