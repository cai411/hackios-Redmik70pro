"""Bound input-driven CA wake and flush work and retire per-row profiling."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z60-user.py'))
rows=prior['rows']
base=prior['base']
stage=tools.parent/'out/z61-final-parts'
library=stage/'libhakios26.dylib'
library_pin='fbbd70bbdb8a49ffb674741a6b945f7d70cfb83ff496dc5a3f24041824fa7e74'
def inputs():
    parts=prior['inputs']()
    def edit(k,a,b):
        parts[k]=base['once'](parts[k],a.encode(),b.encode())
    # Always process events. Only the diagnostic history wraps.
    k='manet-z60-pacing.inc'
    edit(k,' || c60_n>=128','')
    edit(k,'c60_rows+c60_n-1','c60_rows+((c60_n-1)&127)')
    edit(k,'c60_rows+c60_n++;','c60_rows+((c60_n++)&127);\n    r->begin=r->done=0;')
    edit(k,'c60_n>32?c60_n-32:0','c60_n>64?c60_n-64:0')
    edit(k,'c60_rows+i;','c60_rows+(i&127);')
    for k in ('manet-z60-pacing.h','manet-z60-pacing.inc'):
        edit(k,'now-input>15000','now-input>33334')
    # Ignore speculative row matching on intermediate polygons during
    # group 2 only. Keep epochs, real targets and direct GPU probes.
    k='manet-z26-client.inc'
    edit(k,'static inline unsigned c26_scope(void){',"""static inline int c61_temporary(unsigned g){
    return g==2 && c50_current.task && !c50_current.desktop && !ZB_GET(c24_epoch);
}
static inline unsigned c26_scope(void){""")
    edit(k,'    if(!g || g>2 || !c23_window()', '    if(c61_temporary(g) || !g || g>2 || !c23_window()')
    edit('manet-z28-pair.inc','    if(!c28_pos)return 0;', '    if(!c28_pos || c61_temporary(g))return 0;')
    edit('manet-z16e-render.inc','    if(c28_pos && n &&','    if(c28_pos && !c61_temporary(ZB_GET(zc_group)) && n &&')
    # After one slow job, throttle further audited async batches.
    k='manet-z48-spans.inc'
    edit(k,'static int c48_span(',r"""static int c61_batch_ok(unsigned group,unsigned slow,uint64_t last,uint64_t now){
    return !slow || (slow==1 && group==2 && last && now>=last && now-last>=120000);
}
static int c48_span(""")
    edit(k,'       c23_slow || c23_failed ||',"""       !c61_batch_ok(g,c23_slow,c23_sent?c55_time[c23_sent-1].start+c55_time[c23_sent-1].elapsed:0,now) ||
       c23_failed ||""")
    edit('manet-z29-clip.inc','            unsigned p=c23_request.pitch,j=(f->y>r->y);',"""            c23_groups[g-1].sources+=2;
            c23_groups[g-1].pairs++;
            unsigned p=c23_request.pitch,j=(f->y>r->y);""")
    return parts
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

