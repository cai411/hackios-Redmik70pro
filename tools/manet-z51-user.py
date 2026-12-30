"""Dispatch a checked 828x1792 SW surface within its owning polygon."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z50-user.py'))
rows=prior['rows']
base=prior['base']
stage=tools.parent/'out/z51-final-parts'
library=stage/'libhakios26.dylib'
library_pin='8dea1fb5ea1acfa071a2ea2ce743937119d371e0d1715cdcb0edae47f62d0af0'
def inputs():
    parts=prior['inputs']()
    def edit(k,a,b):
        parts[k]=base['once'](parts[k],a.encode(),b.encode())
    parts['manet-z51-history.inc']=(tools/'manet-z51-history.inc').read_bytes()
    k='manet-z50-scope.inc'
    edit(k,'uintptr_t owner,base;', 'uintptr_t owner,base,image;\n    unsigned pitch,width,height;')
    k='manet-z50-dispatch.inc'
    edit(k,'    if(t.task && t.owner!=','    if(!index && t.task && t.owner!=')
    edit(k,'    c50_current=slot?slot->tag:',"""    if(slot){
        const uint8_t *ctx=(const uint8_t *)c40_ptr(state);
        if(ctx && c24_word(ctx+0xa58)==32 && c24_word(ctx+0xa5c)==4){
            uintptr_t pitch=c40_ptr(ctx+0xa48);
            unsigned w=c24_word(ctx+0xa64)-c24_word(ctx+0xa60);
            unsigned h=c24_word(ctx+0xa6c)-c24_word(ctx+0xa68);
            if(w && w<=4096 && h && h<=4096 && pitch>=4*w && pitch<=65536 && !(pitch&3)){
                slot->tag.image=c40_ptr(ctx+0xa38);slot->tag.pitch=pitch;
                slot->tag.width=w;slot->tag.height=h;
            }
        }
    }
    c50_current=slot?slot->tag:""")
    k='manet-z23-client.inc'
    edit(k,'#include "manet-z48-spans.inc"','#include "manet-z51-history.inc"\n#include "manet-z48-spans.inc"')
    edit(k,'            memcpy(output,slot->out,1024);','            c51_write(slot,back,output,256);\n            memcpy(output,slot->out,1024);')
    edit(k,'c48_width[y]>=256','c48_width[y]>256')
    edit(k,'    say("manet-z49: first=',r"""    say("manet-z51: rows=%u chain=%u area=%u transparent=%u forward=%u final=%u stack=%u fixed=%u busy=%u\n",
        c51_rows,c51_chain,c51_area,c51_transparent,c51_forward,c51_final,c51_stack,c51_fixed,c51_busy);
    say("manet-z49: first=""")
    k='manet-z48-spans.inc'
    edit(k,'n<96 || n>=256','n<96 || n>256')
    edit(k,'            c49_note(s,b,d);','            c51_write(s,b,d,n);\n            c49_note(s,b,d);')
    k='manet-z47-direct.inc'
    edit(k,'    memcpy(d,p,n*4);','    c51_forwarded(source+y*pitch,x,p,d,n);\n    memcpy(d,p,n*4);')
    edit('manet-z16f-render.inc','n>=96 && n<256 &&','n>=96 && n<=256 &&')
    return parts
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

