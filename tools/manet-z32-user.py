"""Bind A2D jobs to the actual write target, independent of texture geometry."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z31-user.py'))
base=prior['base']
stage=tools.parent/'out/z32-parts'
library=stage/'libhakios26.dylib'
library_pin='fcf2d3c271665ba1f18a825887f0963204fc33aba52cb9ce9c2521b233b8c198'
def inputs():
    parts=prior['inputs']()
    parts['manet-z32-client.inc']=(tools/'manet-z32-client.inc').read_bytes()
    def edit(name,key,value):
        parts[name]=base['once'](parts[name],key.encode(),value.encode())
    c='manet-z24-client.inc'
    d='manet-z23-client.inc'
    pair='manet-z28-pair.inc'
    edit(d,'static void c29_publish(void);','static void c32_publish(void);\nstatic void c29_publish(void);')
    edit(d,'    if(c24_pass && c23_pending==3)c29_publish();','    if(c24_pass && c23_pending==3)c29_publish();\n    if(c24_pass && c23_pending==4)c32_publish();')
    edit(c,'static void c24_init(void){','static void c32_init(void);\nstatic void c24_init(void){\n    c32_init();')
    edit(c,'static void c24_stop(void){','#include "manet-z32-client.inc"\nstatic void c24_stop(void){')
    edit(c,'    c31_dump();','    c32_dump();c31_dump();')
    edit(pair,'n>CA23_WIDTH || !c28_pos ||','n>CA23_WIDTH ||')
    edit(pair,'    if(c28_last.dst==','    if(c32_probe(fg,bg,dst,n,g))return 1;\n    if(!c28_pos)return 0;\n    if(c28_last.dst==')
    return parts

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

