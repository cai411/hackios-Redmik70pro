"""Keep full texture and complete inset rectangle accounting separate."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z29-user.py'))
base=prior['base']
stage=tools.parent/'out/z30-parts'
library=stage/'libhakios26.dylib'
library_pin='23ef64e1f4ccf5e88712af1b876bbfdc6cc73edb189a0899e63a763e73e91fd1'
def inputs():
    parts=prior['inputs']()
    def edit(name,key,value):
        parts[name]=base['once'](parts[name],key.encode(),value.encode())
    c='manet-z24-client.inc'
    pair='manet-z28-pair.inc'
    edit(c,'static void c24_publish(void){','''static unsigned c30_rows,c30_jobs,c30_ready,c30_used,c30_pixels,c30_whole;
static unsigned c30_w,c30_h,c30_current,c30_pending,c30_visible[2],c30_count[2];
static _Thread_local struct c24_row c30_pair[2];
static void c24_publish(void){''')
    edit(c,'    c24_exchange(q);\n    q->w=c23_request.width;', '''    c30_visible[c24_depth-2]=c30_pending;
    c30_count[c24_depth-2]=0;
    if(c30_pending)ZB_ADD(c30_ready);
    c24_exchange(q);
    q->w=c23_request.width;''')
    edit(c,'    if(q->w!=f->w','    if(c30_visible[f->depth+b->depth-2]!=c30_current)return 0;\n    if(q->w!=f->w')
    edit(c,'    struct c23_group *g=c23_groups+group-1;', '''    if(c30_current){
        ZB_ADD(c30_used);
        __atomic_fetch_add(&c30_pixels,n,__ATOMIC_RELAXED);
        unsigned *count=c30_count+q->depth-2;
        *count+=fresh;
        if(fresh && *count==q->w*q->h)ZB_ADD(c30_whole);
    }
    struct c23_group *g=c23_groups+group-1;''')
    edit(c,'    if(q->depth<3){','    if(!c30_current && q->depth<3){')
    edit(c,'    c24_depth=depth;', '''    c30_pending=c30_current;
    if(c30_current){ZB_ADD(c30_jobs);ZB_SET(c30_w,w);ZB_SET(c30_h,h);}
    c24_depth=depth;''')
    edit(pair,'        hit=c24_hit(f,b,dst,g,epoch);','''        /* Require every output row to cover exactly [1,width-1).
         * No halo pixels are read, synthesized, or included in counts. */
        c30_current=single && f->stride && !b->stride && f->x==1 && f->n+2==f->w &&
                    f->h>=4 && f->y>=1 && f->y+1<f->h;
        if(c30_current){
            ZB_ADD(c30_rows);
            for(unsigned i=0;i<2;i++){
                struct c24_row *r=c30_pair+i;
                memcpy(r,i?b:f,__builtin_offsetof(struct c24_row,data)+4*n);
                r->x=0;r->y--;r->w-=2;r->h-=2;
            }
            f=c30_pair;b=f+1;
        }
        hit=c24_hit(f,b,dst,g,epoch);''')
    edit(pair,'else if(single)hit=c29_clip','else if(single && !c30_current)hit=c29_clip')
    edit(c,'    c26_dump();','''    say("manet-z30: rows=%u jobs=%u ready=%u hits=%u pixels=%u covered=%u w=%u h=%u\\n",
        ZB_GET(c30_rows),ZB_GET(c30_jobs),ZB_GET(c30_ready),ZB_GET(c30_used),ZB_GET(c30_pixels),
        ZB_GET(c30_whole),ZB_GET(c30_w),ZB_GET(c30_h));
    c26_dump();''')
    return parts

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')
