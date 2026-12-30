"""Dispatch a checked translated SW surface within its owning polygon."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z53-user.py'))
rows=prior['rows']
base=prior['base']
stage=tools.parent/'out/z54-final-parts'
library=stage/'libhakios26.dylib'
library_pin='16c8b8f10fe273d4ece354a47cabf754922263b8a2d35bc67ca72be641885204'
def inputs():
    parts=prior['inputs']()
    parts['manet-z54-match.inc']=(tools/'manet-z54-match.inc').read_bytes()
    def edit(k,a,b):
        parts[k]=base['once'](parts[k],a.encode(),b.encode())
    k='manet-z41-plane.inc'
    edit(k,'static int c41_consume(', '#include "manet-z54-match.inc"\nstatic int c41_consume(')
    i=parts[k].index(b'    unsigned x=off%3328/4,y=off/3328;',parts[k].index(b'static int c41_consume('))
    j=parts[k].index(b'    memcpy(dst,c23_dst+i,4*n);',i)
    parts[k]=parts[k][:i]+b"""    unsigned x=off%3328/4,y=off/3328;
    if(y<c52_y || y>=c52_y+c52_h || x+n<=c52_x || x>=c52_x+c52_w)goto end;
    unsigned lo=x<c52_x?c52_x-x:0,hi=x+n>c52_x+c52_w?c52_x+c52_w-x:n;
    if((lo || hi!=n) && !c53_job)goto end;
    unsigned i=(y-c52_y)*c52_pitch+x+lo-c52_x;
    if(!c54_match(dst,bg,fg,n,&lo,&hi,&i))goto end;
    dst+=lo;off+=4*lo;n=hi-lo;
"""+parts[k][j:]
    edit(k,'    c53_dump();','    c54_dump();\n    c53_dump();')
    k='manet-z40-context.inc'
    edit(k,'    int job=learned && c53_submit();',"""    if(blend){
        size_t len=0;
        uintptr_t cache=(uintptr_t)_dyld_get_shared_cache_range(&len);
        c54_op(state,cache,len,learned);
    }
    int job=learned && c53_submit();""")
    k='manet-z53-operand.inc'
    edit(k,'    int l=828,t=1792,r=0,b=0,clip[4];','    float l=4097,t=4097,r=-4097,b=-4097;int clip[4];')
    edit(k,'        if(x!=(int)x || y!=(int)y)return 0;','')
    edit(k,'    if(l>=r || t>=b || (r-l)*(b-t)<1024)return 0;',"""    if(l>=r || t>=b)return 0;
    /* Only retain whole pixels inside the clipped quad. */
    l=(int)l+(l>(int)l);t=(int)t+(t>(int)t);r=(int)r;b=(int)b;
    if(l>=r || t>=b || (r-l)*(b-t)<1024)return 0;""")
    edit(k,"""    unsigned x=off%3328/4-c53.l,y=off/3328-c53.t;
    if(y>=e->h || x>=e->w || x+n>e->w){ZB_ADD(c53_off);return;}""","""    unsigned x=off%3328/4,y=off/3328-c53.t;
    if(y>=e->h || x+n>828 || x+n<=c53.l || x>=c53.l+e->w){ZB_ADD(c53_off);return;}
    if(x<c53.l){unsigned skip=c53.l-x;fg+=skip;bg+=skip;n-=skip;x=c53.l;}
    x-=c53.l;if(x+n>e->w)n=e->w-x;""")
    return parts
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

