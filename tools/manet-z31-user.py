"""Associate current blend spans with driver-confirmed BGRA views."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z30-user.py'))
base=prior['base']
stage=tools.parent/'out/z31-parts'
library=stage/'libhakios26.dylib'
library_pin='5e13f91ee8a9a14523e061c78eeba8c47d61e24ef43386118d36906e678ff1ea'
def inputs():
    parts=prior['inputs']()
    for name in ('manet-z31-client.inc','manet-z31-abi.h'):
        parts[name]=(tools/name).read_bytes()
    def edit(name,key,value):
        parts[name]=base['once'](parts[name],key.encode(),value.encode())
    c='manet-z24-client.inc'
    pair='manet-z28-pair.inc'
    edit(c,'#include "manet-z28-track.inc"','#include "manet-z28-track.inc"\n#include "manet-z31-client.inc"')
    edit(c,'    if(!info || c24_word(sd+56)!=65536)return;', '''    if(info)c31_sample(info,d,n);
    if(!info || c24_word(sd+56)!=65536)return;''')
    edit(c,'    c26_dump();','    c31_dump();\n    c26_dump();')
    edit(pair,'    if(!f && !b)return 0;', '''    if(!f && !b){
        if(ZB_GET(c31_queries)<8192)c31_bind(NULL,bg,dst,n);
        return 0;
    }''')
    edit(pair,'    if(f)ZB_ADD(c28_front);','''    unsigned binding=f && !b ? c31_bind(f,bg,dst,n):0;
    if(f)ZB_ADD(c28_front);''')
    edit(pair,'r->src=f?1:2;', 'r->src=binding?(((uintptr_t)binding<<2)|3):(f?1:2);')
    return parts

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

