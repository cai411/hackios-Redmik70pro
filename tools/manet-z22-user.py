"""z20f desktop + asynchronous A2D projection of CA mode 5 surfaces."""
from pathlib import Path
import runpy, sys
tools=Path(__file__).resolve().parent
root=tools.parent
stage=root/'out/z22-parts'
library=stage/'libhakios26.dylib'
library_pin='c58e4a43ee4a4db273c617085ae448a6f3cfa5fd08bd47df8d125370f12473a2'
base=runpy.run_path(str(tools/'manet-z21-user.py'))
once=base['once']

def inputs():
    # Reuse the existing pin checks without inheriting any CA21 changes.
    original=base['inputs']()
    parts={key:original[key] for key in ('display.c','pixels.o')}
    for name in ('manet-z16f1-client.inc','manet-z16f-render.inc',
                 'manet-z22-abi.h','manet-z22-geometry.h','manet-z22-client.inc'):
        parts[name]=(tools/name).read_bytes()
    ready=(tools/'manet-z16f1-ready.inc').read_text()
    ready=once(ready,'    zb_start((void *)','    z22_init();\n    zb_start((void *)')
    ready=once(ready,'    zf_dump();','    zf_dump();\n    z22_dump();')
    parts['manet-z16f1-ready.inc']=ready.encode()
    render=(tools/'manet-z16e-render.inc').read_text()
    render=once(render,'static void zd_sample(', '#include "manet-z22-client.inc"\nstatic void zd_sample(')
    key='    struct zd_stats *s=&zd_rows[g][mode][len];'
    render=once(render,key,'''    if(!k && mode==5 && n>512 && n<=1024 && !ZB_GET(zc_reject[0]) &&
       z22_project(g,ref,sd,n,dst,flags))return;
'''+key)
    parts['manet-z16e-render.inc']=render.encode()
    return parts

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')
