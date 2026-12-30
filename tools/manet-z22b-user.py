"""Stage the phase-aware CA projection client on the z22 kernel."""
from pathlib import Path
import sys,runpy
tools=Path(__file__).resolve().parent
root=tools.parent
stage=root/'out/z22b-parts'
library=stage/'libhakios26.dylib'
library_pin='b68e5dca1c56dc21819a02e727c22d08d08fd0a9dea5f47bfe7c5b26c0f945c5'
prior=runpy.run_path(str(tools/'manet-z22a-user.py'))
base=prior['base']
once=base['once']

def inputs():
    parts=prior['inputs']()
    filename='manet-z22a-client.inc'
    client=parts.pop(filename).decode()
    client=once(client,'#include "manet-z22a-stripe.h"','#include "manet-z22b-phase.h"')
    client=once(client,'int reason=za_plan(','int reason=zbp_plan(')
    if client.count('za_line(')!=2:raise ValueError('unexpected row checks')
    client=client.replace('za_line(','zbp_line(')
    client=once(client,'static struct za_strip za_live;', '''static struct za_strip za_live;
static unsigned zbp_count,zbp_x,zbp_cpu[3];''')
    client=once(client,'    unsigned n=za_live.n;', '''    unsigned n=za_live.n;
    unsigned span=n-zbp_count;
    uint32_t edge=zbp_count?zbp_edge(v,zbp_x):0;''')
    client=once(client,'unsigned d=a[i]>b[i]?a[i]-b[i]:b[i]-a[i];',
                '''unsigned actual=i<span*4?a[i]:(edge>>(8*(i&3)))&255;
            unsigned d=actual>b[i]?actual-b[i]:b[i]-actual;''')
    client=once(client,'    memcpy(dst,p,n*4);','''    memcpy(dst,p,span*4);
    for(unsigned j=span;j<n;j++)dst[j]=edge;
    zbp_cpu[s-za_groups]+=zbp_count;''')
    for key in ('first_px','copy_px','reuse_px'):
        client=once(client,'s->'+key+'+=n;', 's->'+key+'+=span;')
    client=once(client,'za_live=p;','za_live=p;zbp_count=zbp_tail(&v,n,&zbp_x);')
    client=once(client,'    if(za_state==3 || !za_src', '    if(!g || za_state==3 || !za_src')
    # No early jobs. Keep two geometry samples and the legacy CPU accounting,
    # without retrying the submission path while the desktop is starting up.
    client=once(client,'    za_next=start+(g?26000:50000);','    za_next=start+18000;')
    client=once(client,'    say("manet-ca22a: sent=',r'''    say("manet-ca22b: edge0=%u edge1=%u edge2=%u\n",zbp_cpu[0],zbp_cpu[1],zbp_cpu[2]);
    say("manet-ca22a: sent=''')
    parts['manet-z22b-client.inc']=client.encode()
    parts['manet-z22b-phase.h']=(tools/'manet-z22b-phase.h').read_bytes()
    render='manet-z16e-render.inc'
    parts[render]=once(parts[render],filename.encode(),b'manet-z22b-client.inc')
    return parts

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')
