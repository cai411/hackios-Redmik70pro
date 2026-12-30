"""Dispatch a checked translated SW surface within its owning polygon."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z55-user.py'))
rows=prior['rows']
base=prior['base']
stage=tools.parent/'out/z56-final-parts'
library=stage/'libhakios26.dylib'
library_pin='43edcb7cc679a4373f76232e46830537a7c5d2e34abd83396d0978623616cab6'
def inputs():
    parts=prior['inputs']()
    def edit(k,a,b):
        parts[k]=base['once'](parts[k],a.encode(),b.encode())
    parts['manet-z56-clock.inc']=(tools/'manet-z56-clock.inc').read_bytes()
    k='manet-z23-client.inc'
    edit(k,'#include "manet-z55-time.inc"', '#include "manet-z56-clock.inc"\n#include "manet-z55-time.inc"')
    edit(k,'    c55_times();','    c56_dump();\n    c55_times();')
    k='manet-z16e-render.inc'
    edit(k,'if(type==HAKIOS_TOUCH_DOWN && ++downs<=4)ZB_SET(zc_group,downs==4?2:1);',
        'if(type==HAKIOS_TOUCH_DOWN && ++downs<=4){c56_arm(downs);ZB_SET(zc_group,downs==4?2:1);}')
    k='manet-z40-context.inc'
    edit(k,'    unsigned old=c40_token;', '    uint64_t t56=c56_start();\n    unsigned old=c40_token;')
    edit(k,'    c40_token=old;', '    if(c40_token)c56_mark(1,t56);\n    c40_token=old;')
    edit(k,'    unsigned old=c40_task;', '    uint64_t t56=c56_start();\n    unsigned old=c40_task;')
    edit(k,'    c40_task=old;', '    c56_mark(0,t56);\n    c40_task=old;')
    edit(k,'    void *image=zc_ref12(', '    uint64_t t56=c56_start();\n    void *image=zc_ref12(')
    edit(k,'    return image;', '    c56_mark(2,t56);\n    return image;')
    edit(k,'    zc_ref14(ctx,surface);','    uint64_t t56=c56_start();\n    zc_ref14(ctx,surface);\n    c56_mark(3,t56);')
    k='manet-z51-history.inc'
    for func in ['c51_write','c51_forwarded']:
        i=parts[k].index(b'{',parts[k].index(('static void '+func+'(').encode()))+1
        parts[k]=parts[k][:i]+b'\n    if(ZB_GET(c56_phase)==4 && ZB_GET(zc_group)==2)return;'+parts[k][i:]
    return parts
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

