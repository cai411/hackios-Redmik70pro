"""Trace the sampled foreground and consume audited blends in the live call."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z35-user.py'))
base=prior['base']
stage=tools.parent/'out/z36-parts'
library=stage/'libhakios26.dylib'
library_pin='3850e2673deadb9e00fce97669c2f39d6eaa0fbefadd1254142dff4922c823c1'
def inputs():
    parts=prior['inputs']()
    parts['manet-z36-client.inc']=(tools/'manet-z36-client.inc').read_bytes()
    def edit(name,key,value):
        parts[name]=base['once'](parts[name],key.encode(),value.encode())
    c='manet-z32-client.inc'
    e='manet-z16e-render.inc'
    f='manet-z16f-render.inc'
    edit(c,'static int c32_probe(', '#include "manet-z36-client.inc"\nstatic int c32_probe(')
    edit(c,'    int hit=c32_row(&r,fg,bg,dst,g);','    int hit=c36_live(&r,fg,bg,dst,g) || c32_row(&r,fg,bg,dst,g);')
    edit(c,'    c33_dump();','    c36_dump();c33_dump();')
    edit(e,'        if(epoch24)c24_note','        c36_note(N,sd,d,n,NULL); \\\n        if(epoch24)c24_note')
    edit(e,'    c28_matrix_impl(dst,src,n,m);','''    struct c36_record *before=c32_hint && n<=828?c36_find(src,(unsigned)n):NULL;
    c28_matrix_impl(dst,src,n,m);
    if(n<=828)c36_note(5,NULL,dst,(unsigned)n,before);''')
    for k in (7,8,9):
        key=f'zf_draw({k-7},zc_ref{k},sd,n,d,f);'
        edit(f,key,key+f'c36_note({k},sd,d,n,NULL);')
    return parts

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

