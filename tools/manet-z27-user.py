"""24B119 row 6 takes dst, back, front, count. There is no mask argument."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z26-user.py'))
base=prior['base']
stage=tools.parent/'out/z27-parts'
library=stage/'libhakios26.dylib'
library_pin='e01cf499b5c77dfc7d5b81cd6d3bcce35f445e05bbe38a49e671daf509045c3a'
def inputs():
    parts=prior['inputs']()
    def edit(name,key,value):
        parts[name]=base['once'](parts[name],key.encode(),value.encode())
    e='manet-z16e-render.inc'
    f='manet-z16f-render.inc'
    edit(e,'unsigned long,const uint32_t *);','unsigned long);')
    for name in [e,f]:
        edit(name,'unsigned long n,const uint32_t *mask){','unsigned long n){')
    edit(e,'zc_ref6(dst,back,front,n,mask);','zc_ref6(dst,back,front,n);')
    edit(f,'const uint32_t *fg,\n                     const uint32_t *mask){','const uint32_t *fg){')
    edit(f,'flags,NULL,NULL,NULL);','flags,NULL,NULL);')
    edit(f,'0,bg,fg,mask);','0,bg,fg);')
    edit(f,'ze_draw6(dst,bg,fg,n,mask);','ze_draw6(dst,bg,fg,n);')
    edit(f,'if(k==3)zc_ref6(dst,bg,fg,n,mask);','if(k==3)zc_ref6(dst,bg,fg,n);')
    edit(f,'    zc_ref6(dst,bg,fg,n,mask);','    zc_ref6(dst,bg,fg,n);')
    edit(f,'        if(mask)ZB_ADD(c26_masked);','')
    edit(f,'    if(!mask && n && n<=CA23_WIDTH && !ZB_GET(zf_reject[3]) &&',
         '    if(n && n<=CA23_WIDTH && ZB_GET(zb_active) && !ZB_GET(zf_reject[3]) &&')
    diag='manet-z26-client.inc'
    edit(diag,'c26_blends,c26_masked,','c26_blends,')
    edit(diag,'blends=%u masked=%u','blends=%u abi=4')
    edit(diag,'ZB_GET(c26_blends),ZB_GET(c26_masked),','ZB_GET(c26_blends),')
    edit('manet-z24-client.inc','    if(!ZB_GET(c24_epoch) && ZB_GET(zb_active))ZB_ADD(c26_outside);',
         '    if(!epoch)return 0;\n    if(epoch&C26_BUCKET)ZB_ADD(c26_outside);')
    if any(b',mask)' in parts[k] for k in (e,f)):raise ValueError('row ABI')
    return parts

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')
