"""Trace content through CA intermediates, with explicit provenance counts."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z28-user.py'))
base=prior['base']
stage=tools.parent/'out/z29-parts'
library=stage/'libhakios26.dylib'
library_pin='89ac51cf99e5b35cd5bf38c85d0c04c0404b81213cba955fbc0034b99277426a'
def inputs():
    parts=prior['inputs']()
    def edit(name,key,value):
        parts[name]=base['once'](parts[name],key.encode(),value.encode())

    ca='manet-z23-client.inc'
    c='manet-z24-client.inc'
    parts['manet-z29-clip.inc']=(tools/'manet-z29-clip.inc').read_bytes()
    edit(ca,'static int c23_collect(void){','static void c29_publish(void);\nstatic int c23_collect(void){')
    edit(ca,'    if(c24_pass && c23_pending==2)c24_publish();','    if(c24_pass && c23_pending==2)c24_publish();\n    if(c24_pass && c23_pending==3)c29_publish();')
    edit(c,'        if((epoch&C26_BUCKET) && (f->x || f->y))return;','')
    edit(c,'#include "manet-z28-pair.inc"','#include "manet-z29-clip.inc"\n#include "manet-z28-pair.inc"')
    edit(c,'c26_dump();c28_log();','c26_dump();c28_log();c29_log();')
    edit('manet-z28-pair.inc','            if(single && ZB_GET(c24_sent)!=before)ZB_ADD(c28_single_jobs);',
         '            if(single && ZB_GET(c24_sent)!=before)ZB_ADD(c28_single_jobs);\n            else if(single)hit=c29_clip(f,b,dst,g,epoch);')
    return parts

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')
