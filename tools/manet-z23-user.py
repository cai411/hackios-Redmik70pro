"""Prepare the z23 image-level source-over and interactive display-link client."""
from pathlib import Path
import sys,runpy
tools=Path(__file__).resolve().parent
root=tools.parent
stage=root/'out/z23-parts'
library=stage/'libhakios26.dylib'
library_pin='21b30fb7ae79982867f7fa25b7c65fb3d85f62a19de29987ff85b789b362b973'
prior=runpy.run_path(str(tools/'manet-z22-user.py'))
base=prior['base']
once=base['once']
def inputs():
    # Start from z20f. This test does not mix CA22 projection jobs into
    # the CA23 queue or count their output as composition.
    original=base['inputs']()
    parts={k:original[k] for k in ('display.c','pixels.o')}
    for name in ('manet-z16e-render.inc','manet-z16f-render.inc','manet-z16f1-client.inc',
                 'manet-z16f1-ready.inc','manet-z23-abi.h','manet-z23-client.inc'):
        parts[name]=(tools/name).read_bytes()
    client=parts['manet-z16f1-client.inc'].decode()
    key='static ssize_t zb_blend('
    client=once(client,key,'static unsigned zc_group,c23_served;\n#include "manet-z23-client.inc"\n'+key)
    key='    unsigned key=zb_key(a->data,b->data);'
    client=once(client,key,key+'''
    if(c23_span(a->data,b->data,out->data,key,n)){
        ZB_ADD(c23_served);
        return 0;
    }''')
    client=once(client,'unsigned attempts=ZB_GET(zb_attempts),hits=',
                'unsigned attempts=ZB_GET(zb_attempts)-ZB_GET(c23_served),hits=')
    parts['manet-z16f1-client.inc']=client.encode()
    k='manet-z16e-render.inc'
    parts[k]=once(parts[k],b'static unsigned zc_group,zc_reject',b'static unsigned zc_reject')
    ready=parts['manet-z16f1-ready.inc']
    ready=once(ready,b'    zb_start((void *)',b'    c23_init();\n    zb_start((void *)')
    parts['manet-z16f1-ready.inc']=once(ready,b'    zf_dump();',b'    zf_dump();\n    c23_dump();')
    display=parts['display.c'].decode()
    key='} interposers[] __attribute__((section("__DATA,__interpose"))) = {'
    display=once(display,key,key+'\n    { (const void *)(uintptr_t)&c23_vimage, (const void *)(uintptr_t)&ZB_ORIG },')
    # Both names are present in this device's QuartzCore __TEXT. Logging
    # setenv success does not imply the compositor honored either request.
    key='\t\tmanet_y1_install();'
    display=once(display,key,r'''        int detached=setenv("CA_DISABLE_DETACHED","0",1);
        int idle=setenv("CA_DISABLE_DISPLAY_IDLE","1",1);
        say("manet-z23w: setenv detached=%d idle=%d\n",detached,idle);
'''+key)
    parts['display.c']=display.encode()
    runpy.run_path(str(tools/'manet-z23-wake-user.py'))['apply'](parts)
    return parts
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')
