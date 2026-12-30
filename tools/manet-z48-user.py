"""Dispatch a checked 828x1792 SW surface within its owning polygon."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z47-user.py'))
rows=prior['rows']
base=prior['base']
stage=tools.parent/'out/z48-final-parts'
library=stage/'libhakios26.dylib'
library_pin='e42057fe260dea724f4cb439922bf3b85c2e39fd6e5cdb446b2952b5691af3eb'
def inputs():
    parts=prior['inputs']()
    k='manet-z23-client.inc'
    def edit(a,b):
        parts[k]=base['once'](parts[k],a.encode(),b.encode())
    parts['manet-z48-spans.inc']=(tools/'manet-z48-spans.inc').read_bytes()
    edit('unsigned lock,key,used;', 'unsigned lock,key,used,width,alpha;')
    edit('calloc(C23_SETS,sizeof(*c23_cache))','calloc(2*C23_SETS,sizeof(*c23_cache))')
    edit('static void c23_store(unsigned index){',"""static int c23_collect(void);
#include "manet-z48-spans.inc"
static void c23_store(unsigned index){
    if(c48_width[index]){c48_store(index);return;}""")
    edit('    memcpy(c23_src+c23_count*C23_N,front,1024);','    c48_width[c23_count]=0;\n    memcpy(c23_src+c23_count*C23_N,front,1024);')
    edit('    say("manet-ca23: sent=',r"""    say("manet-z48: saved=%u unique=%u hits=%u pixels=%u alpha=%u down=%u span=%u\n",
        c48_saved,c48_unique,c48_hits,c48_pixels,c48_alpha,c48_down,c48_end-c48_start);
    say("manet-ca23: sent=""")
    k='manet-z16f-render.inc'
    key='    int track=dst && bg && fg && n<=828 && c37_start((unsigned)n);'
    edit(key,'    if(n>=96 && n<256 && !ZB_GET(zf_reject[3]) && c48_span(fg,bg,dst,(unsigned)n,ZB_GET(zc_group)))return;\n'+key)
    return parts
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

