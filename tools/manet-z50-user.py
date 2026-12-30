"""Dispatch a checked 828x1792 SW surface within its owning polygon."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z49-user.py'))
rows=prior['rows']
base=prior['base']
stage=tools.parent/'out/z50-final-parts'
library=stage/'libhakios26.dylib'
library_pin='706ff69c0a9a1e477740d176aa841ebad343de15935ee9a616a952ac3eaf4e34'
rows=rows+[(0x45b63ac,0x6fc,0x17e08f53,'1a7eb35171fc7fccd2ca7a5186547d3f56dc80be49129660e76f63cbdc65139e','7f2303d5eb2bb86de923016dfc6f02a9')]
def inputs():
    parts=prior['inputs']()
    def edit(k,a,b):
        parts[k]=base['once'](parts[k],a.encode(),b.encode())
    for k in ('manet-z50-scope.inc','manet-z50-dispatch.inc'):
        parts[k]=(tools/k).read_bytes()
    k='manet-z49-chain.inc'
    edit(k,'static _Thread_local unsigned c40_task,c40_token;', '#include "manet-z50-scope.inc"\nstatic _Thread_local unsigned c40_task,c40_token;')
    edit(k,'    unsigned n=s->width;','    unsigned n=s->width;\n    c50_hit((uintptr_t)d,n);')
    k='manet-z40-state.inc'
    edit(k,'    return item.order;',"""    c50_target=(struct c50_tag){.base=q.ptr[d-q.view],.sid=d->sid,.serial=d->serial};
    return item.order;""")
    edit(k,'static void c40_dump(void){',r"""static void c40_dump(void){
    say("manet-z50: published=%u conflict=%u blocks=%u missed=%u cross=%u desktop=%u attributed=%u remote=%u temp=%u direct=%u pixels=%u\n",
        c50_published,c50_conflict,c50_blocks,c50_missed,c50_cross,c50_desk,c50_attributed,c50_remote,c50_temp,c50_direct,c50_pixels);""")
    k='manet-z40-context.inc'
    edit(k,'static void zc_draw10(', '#include "manet-z50-dispatch.inc"\nstatic void zc_draw10(')
    parts[k]=parts[k].replace(b'zc_ref10(vertices,n,',b'c50_polygon(vertices,n,')
    k='manet-z40-24B119.inc'
    parts[k]=parts[k].replace(b'[15]',b'[16]').replace(b'k<15;',b'k<16;').replace(b'first<15;',b'first<16;')
    entry='ZC_CONT("_zc_ref15:\\n","112")\n".byte '+','.join(hex(b) for b in bytes.fromhex(rows[-1][-1]))+'\\n"\n'
    edit(k,'ZC_CONT("","112"));',entry+'ZC_CONT("","120"));')
    edit(k,'0x76e1fd03}', '0x76e1fd03},\n        {0x45b63ac,0x6fc,0x17e08f53}')
    edit(k,'(uintptr_t)zc_draw14};','(uintptr_t)zc_draw14,(uintptr_t)zc_draw15};')
    edit(k,'10,11,12,13,14};','10,11,15,12,13,14};')
    edit(k,'first==10?12:15','first==10?13:16')
    return parts
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

