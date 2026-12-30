"""24B119 only. Extend the existing SW renderer's checked function table."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z39-user.py'))
base=prior['base']
stage=tools.parent/'out/z40-parts'
library=stage/'libhakios26.dylib'
library_pin='4f89297634af9a82a74b8bbbbbfa1526d80b28d0f312e7095210183696b6fb6f'
rows=[
 (0x45b6aa8,0x4dc,0xa52a43bf,'7c58f82a4379345f08cb1e7f09dc98d1e10a14f62738848ef16ccf98b071d5eb','7f2303d5fa67bba9f85f01a9f65702a9'),
 (0x45b6f84,0x17e4,0x2d73195,'90a819aaf32f82f3de4ea4d35b839406943bff6922d4d533bed2ed9ccd081a8c','7f2303d5e923b96dfc6f01a9fa6702a9'),
 (0x45b8a38,0x1d0,0x5da8616e,'9bbe376a512d246f08cd0eb6afbd72d7e547391927d7c6ff597ff89346db2aa7','7f2303d5ffc301d1fc6f01a9fa6702a9'),
 (0x45b8c08,0x74,0xa915b5f,'c89a264027b97e20150f0bde50d41f4717df4ab85deb6c3cde8212d99afafa44','7f2303d5f44fbea9fd7b01a9fd430091'),
 (0x45b977c,0xa8,0x76e1fd03,'f34e68e11c859150188379a5404ebf2500865f8cf3c766b09881f32fe8339578','7f2303d5f44fbea9fd7b01a9fd430091')]
def inputs():
    parts=prior['inputs']()
    for name in ('manet-z40-context.inc','manet-z40-state.inc'):
        parts[name]=(tools/name).read_bytes()
    def edit(name,key,value):
        parts[name]=base['once'](parts[name],key.encode(),value.encode())
    edit('manet-z36-client.inc','#include "manet-z37-client.inc"','#include "manet-z40-state.inc"\n#include "manet-z37-client.inc"')
    edit('manet-z36-client.inc','    ZB_ADD(c36_applied);','    if(c40_token)ZB_ADD(c40_active);\n    ZB_ADD(c36_applied);')
    edit('manet-z32-client.inc','    c37_dump();','    c40_dump();c37_dump();')
    name='manet-z40-24B119.inc'
    s=(tools/'manet-z16f-24B119.inc').read_text()
    s=s.replace('[10]','[15]').replace('k<10;','k<15;').replace('first<10;','first<15;')
    s=s.replace('k==6 || k==7?', 'k==6 || k==7 || k>=10?')
    parts[name]=s.encode()
    entries=''
    for k,(_,_,_,_,code) in enumerate(rows,10):
        entries+=f'ZC_CONT("_zc_ref{k}:\\n","{8*k-8}")\n".byte '+','.join(hex(b) for b in bytes.fromhex(code))+'\\n"\n'
    edit(name,'ZC_CONT("","72"));',entries+'ZC_CONT("","112"));')
    edit(name,'0x7a55fc9d}', '0x7a55fc9d},\n        '+',\n        '.join('{%#x,%#x,%#x}'%r[:3] for r in rows))
    edit(name,'(uintptr_t)zc_draw9};','(uintptr_t)zc_draw9,'+','.join('(uintptr_t)zc_draw'+str(i) for i in range(10,15))+'};')
    edit(name,'7,5,6};','7,5,6,10,11,12,13,14};')
    edit(name,'(first==5?8:10);','(first==5?8:first==8?10:first==10?12:15);')
    edit(name,'else zf_accept|=1u<<(k-7);','else if(k<10)zf_accept|=1u<<(k-7);else ZB_ADD(c40_installed);')
    edit('display.c','#include "manet-z16f-24B119.inc"','#include "manet-z40-context.inc"\n#include "manet-z40-24B119.inc"')
    return parts
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

