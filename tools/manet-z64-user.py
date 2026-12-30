"""Keep z61 scheduling. Sample CA targets and compile a QuartzCore BGRA8 pipeline."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z61-user.py'))
rows=prior['rows']
base=prior['base']
stage=tools.parent/'out/z64-final-parts'
library=stage/'libhakios26.dylib'
library_pin='c5cf5bef28248922c986e493c20f9b3a3e0ef31f9db944adb73c78a97e2d33eb'
def inputs():
    parts=prior['inputs']()
    def edit(k,a,b):
        parts[k]=base['once'](parts[k],a.encode(),b.encode())
    for name in ('manet-z64-targets.inc','manet-z64-pipeline.inc'):
        parts[name]=(tools/name).read_bytes()
    k='manet-z26-client.inc'
    parts[k]=b'#include "manet-z64-targets.inc"\n'+parts[k]
    edit(k,'static void c26_dump(void){','static void c26_dump(void){\n#ifdef __APPLE__\n    c64_dump();\n#endif')
    edit('manet-z40-state.inc','    ZB_ADD(c40_confirm);','    c64_track(d->sid);\n    ZB_ADD(c40_confirm);')
    k='display.c'
    edit(k,'    nameL=arg;','    nameL=arg;\n    c64_preferences(nameL);')
    edit(k,'        ZB_ADD(c26_layer);','        c64_layer(IOSurfaceGetPixelFormat(surface));\n        ZB_ADD(c26_layer);')
    k='probe25.m'
    edit(k,'@protocol ManetNativeInit','#include "manet-z64-pipeline.inc"\n@protocol ManetNativeInit')
    edit(k,'        if(q && q.device==d)z15_draw(d,q,h,log);',
         '        if(q && q.device==d){z15_draw(d,q,h,log);c64_pipeline(q,"native",log);}')
    edit(k,'    if(z20_layers && z20_queue)z20_layers(z20_queue,log);',
         '    if(z20_layers && z20_queue){c64_pipeline(z20_queue,"bridge",log);z20_layers(z20_queue,log);}')
    return parts
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

