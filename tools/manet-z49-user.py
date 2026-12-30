"""Dispatch a checked 828x1792 SW surface within its owning polygon."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z48-user.py'))
rows=prior['rows']
base=prior['base']
stage=tools.parent/'out/z49-final-parts'
library=stage/'libhakios26.dylib'
library_pin='004dae008012c1de8a302566c9a462f51e0cd889fa3c57b4d3117888b8274d47'
def inputs():
    parts=prior['inputs']()
    def edit(k,a,b):
        parts[k]=base['once'](parts[k],a.encode(),b.encode())
    parts['manet-z49-chain.inc']=(tools/'manet-z49-chain.inc').read_bytes()
    edit('manet-z40-state.inc','static _Thread_local unsigned c40_task,c40_token;','')
    k='manet-z23-client.inc'
    edit(k,'static struct c23_cached *c23_cache;','static struct c23_cached *c23_cache;\nstatic unsigned c48_width[C23_ROWS],c48_overlap[C23_ROWS];')
    edit(k,'static unsigned c24_epoch', '#include "manet-z49-chain.inc"\nstatic unsigned c24_epoch')
    edit(k,'        c47_checked+=r->width;',"""        unsigned width=r->width;
        if(c23_pending==1 && r->width==256 && r->height==128 && c48_width[y]){
            if(c48_width[y]<96 || c48_width[y]>=256){ZB_SET(c23_closed,1);return 0;}
            width=c48_width[y];c49_pad+=256-width;
        }
        c47_checked+=width;""")
    edit(k,'(uint8_t *)reference,r->width);','(uint8_t *)reference,width);')
    edit(k,'memcmp(reference,c23_dst+offset,4*r->width)','memcmp(reference,c23_dst+offset,4*width)')
    edit(k,'    say("manet-z48: saved=',r"""    say("manet-z49: first=%u reuse=%u tasks=%u links=%u area=%u pad=%u\n",
        c49_first,c49_reuse,c49_task_hits,c49_links,c49_area,c49_pad);
    say("manet-z48: saved=""")
    k='manet-z48-spans.inc'
    edit(k,'static unsigned c48_width[C23_ROWS],c48_overlap[C23_ROWS];','')
    edit(k,'            memcpy(d,s->out,4*n);',"""            c49_note(s,b,d);
            __atomic_fetch_add(s->used?&c49_reuse:&c49_first,n,__ATOMIC_RELAXED);
            memcpy(d,s->out,4*n);""")
    edit(k,'if(now<c23_next','if(c49_drain(g,now) || now<c23_next')
    edit(k,'    unsigned i=c23_count++;',"""    if(c23_count){
        unsigned prev=c23_count-1;
        if(c48_width[prev]==n && !memcmp(a,c23_src+prev*256,4*n) &&
           !memcmp(b,c23_base+prev*256,4*n))goto done;
    }
    unsigned i=c23_count++;""")
    edit('manet-z36-client.inc','if(n<32 || ZB_GET(c36_limit)','if(n<32 || c49_drain(g,c23_time()) || ZB_GET(c36_limit)')
    return parts
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

