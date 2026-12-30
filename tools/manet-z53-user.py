"""Dispatch a checked translated SW surface within its owning polygon."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z52-user.py'))
rows=prior['rows']
base=prior['base']
stage=tools.parent/'out/z53-final-parts'
library=stage/'libhakios26.dylib'
library_pin='ba90e5563d30c5e3239dcff7e686b70890dae90725bc37f66604ae6dca31b41b'
def inputs():
    parts=prior['inputs']()
    parts['manet-z41-plane.inc']=(tools/'manet-z53-plane.inc').read_bytes()
    parts['manet-z53-operand.inc']=(tools/'manet-z53-operand.inc').read_bytes()
    def edit(k,a,b):
        parts[k]=base['once'](parts[k],a.encode(),b.encode())
    k='manet-z40-context.inc'
    edit(k,'    int job=blend && c41_begin(state,vertices,n);',"""    int learned=blend && c53_open(state,vertices,n);
    int job=learned && c53_submit();
    if(!job && blend)job=c41_begin(state,vertices,n);""")
    edit(k,'    if(job)c41_finish();','    if(job)c41_finish();\n    if(learned)c53_close();')
    edit(k,'job && !c52_partial','job && !c52_partial && !c53_job')
    for k in ['manet-z41-plane.inc','manet-z46-nearest.inc']:
        edit(k,'|| c52_partial ||','|| c53_job || c52_partial ||') if 'nearest' in k else edit(k,'|| c52_partial)goto','|| c53_job || c52_partial)goto')
    edit('manet-z16f-render.inc','    if(ZB_GET(c41_on) && !ZB_GET(zf_reject[3])','    if(c40_token && !ZB_GET(zf_reject[3]))c53_note(dst,bg,fg,n);\n    if(ZB_GET(c41_on) && !ZB_GET(zf_reject[3])')
    return parts
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

