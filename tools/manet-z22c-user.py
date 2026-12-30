"""Predict an interior CA stripe from observed Y increments and submit asynchronously."""
from pathlib import Path
import sys,runpy
tools=Path(__file__).resolve().parent
root=tools.parent
stage=root/'out/z22c-parts'
library=stage/'libhakios26.dylib'
library_pin='56392b22bcb36993fa73d90d090f2ca2eb74ddd03c4c5231f8e4e601d9a9e66c'
prior=runpy.run_path(str(tools/'manet-z22b-user.py'))
base=prior['base']
once=base['once']

def inputs():
    parts=prior['inputs']()
    filename='manet-z22b-client.inc'
    client=parts.pop(filename).decode()
    key='static int za_run('
    client=once(client,key,'#include "manet-z22c-ahead.h"\n'+key)
    client=once(client,'    s->eligible+=n;', '''    s->eligible+=n;
    if(!zq_collect()){s->other++;s->delayed++;zq_pending++;return 0;}''')
    client=once(client,'        }else s->miss++;','''        }else{s->miss++;zq_dropped++;}
        /* A single job covers this projection. Do not repeatedly issue
         * the same blit while waiting for the next animation transform. */
        s->closed++;return 0;''')
    client=once(client,'        if(row>=0){','        if(row>=0){\n            zq_matched++;')
    client=once(client,'    uint64_t start=micros(mach_absolute_time());','''    double dy;unsigned count;
    if(n!=828 || !zq_learn(&v,n,&dy,&count)){
        zq_learning++;s->delayed++;return 0;
    }
    uint64_t start=micros(mach_absolute_time());''')
    client=once(client,'int reason=zbp_plan(&p,&v,n);','int reason=zq_plan(&p,&v,n,dy);')
    a=client.index('    struct ca22_req r=p.io;')
    b=client.index('\n}',a)
    client=client[:a]+'''    if(zq_calls<4){
        unsigned i=zq_calls++;
        zq_example[i].dx=v.key.dx;zq_example[i].dy=(int)(dy+.5);
        zq_example[i].y=v.y;zq_example[i].top=p.top;
        zq_example[i].rows=p.io.rows;zq_example[i].count=count;
    }
    za_live=p;
    zbp_count=zbp_tail(&v,n,&zbp_x);
    ZB_SET(zq_ready,0);
    za_state=1;
    s->stage_us+=micros(mach_absolute_time())-start;
    dispatch_async_f(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0),NULL,zq_work);
    return 0;'''+client[b:]
    client=once(client,'    for(unsigned i=0;i<3;i++){',r'''    if(!zq_collect()){
        say("manet-ca22c: unfinished\n");ZB_SET(za_lock,0);return;
    }
    zq_dump();
    for(unsigned i=0;i<3;i++){''')
    parts['manet-z22c-client.inc']=client.encode()
    parts['manet-z22c-ahead.h']=(tools/'manet-z22c-ahead.h').read_bytes()
    h='manet-z22a-stripe.h'
    parts[h]=once(parts[h],b'ZA_ROWS=256',b'ZA_ROWS=768')
    render='manet-z16e-render.inc'
    parts[render]=once(parts[render],filename.encode(),b'manet-z22c-client.inc')
    return parts

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')
