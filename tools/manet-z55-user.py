"""Dispatch a checked translated SW surface within its owning polygon."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z54-user.py'))
rows=prior['rows']
base=prior['base']
stage=tools.parent/'out/z55-final-parts'
library=stage/'libhakios26.dylib'
library_pin='cfb0f87c6f67cae633f397efa9f979d1025555515127427a1c1373c44818a35c'
def inputs():
    parts=prior['inputs']()
    def edit(k,a,b):
        parts[k]=base['once'](parts[k],a.encode(),b.encode())
    parts['manet-z53-operand.inc']=(tools/'manet-z55-operand.inc').read_bytes()
    parts['manet-z55-time.inc']=(tools/'manet-z55-time.inc').read_bytes()
    k='manet-z23-client.inc'
    edit(k,'static int c23_begin(', '#include "manet-z55-time.inc"\nstatic int c23_begin(')
    edit(k,'    c23_sent++;','    c55_prepare(c23_sent++,group);')
    edit(k,'    c23_answer=r;','    c55_done(&r,start,c23_elapsed);\n    c23_answer=r;')
    edit(k,'    say("manet-z51: rows=', '    c55_times();\n    say("manet-z51: rows=')
    for k in ['manet-z23-client.inc','manet-z24-client.inc','manet-z29-clip.inc',
              'manet-z32-client.inc','manet-z48-spans.inc']:
        edit(k,'dispatch_async_f(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0),NULL,c23_issue);',
               'do{c55_queue();dispatch_async_f(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0),NULL,c23_issue);}while(0);')
    edit('manet-z41-plane.inc','    if(c53_job)c53_applied+=n;', '    if(c53_job){c53_applied+=n;if(c53.e==&c55_plane)c55_adopt+=n;}')
    return parts
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

