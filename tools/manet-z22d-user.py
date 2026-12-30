"""Predict an interior CA stripe from observed Y increments and submit asynchronously."""
from pathlib import Path
import sys,runpy
tools=Path(__file__).resolve().parent
root=tools.parent
stage=root/'out/z22d-parts'
library=stage/'libhakios26.dylib'
library_pin='b25340a6f84a4d27719ce135eb695470bcd36f3c3b4c1520fcca4f3ec12cccca'
prior=runpy.run_path(str(tools/'manet-z22c-user.py'))
base=prior['base']
once=base['once']

def inputs():
    parts=prior['inputs']()
    filename='manet-z22c-client.inc'
    client=parts.pop(filename)
    client=once(client,b'#include "manet-z22c-ahead.h"',
                b'#include "manet-z22d-precision.h"\n#include "manet-z22c-ahead.h"')
    client=once(client,b'int row=zbp_line(',b'int row=zq_exact(')
    client=once(client,b'int reason=zq_plan(&p,&v,n,dy);',
                b'int reason=zq_plan(&p,&v,n,dy);\n    if(!reason)reason=zq_fit(&p,&v,n);\n    if(!reason)zq_vertical(&p,&v,dy);')
    parts['manet-z22d-client.inc']=client
    parts['manet-z22d-precision.h']=(tools/'manet-z22d-precision.h').read_bytes()
    render='manet-z16e-render.inc'
    parts[render]=once(parts[render],filename.encode(),b'manet-z22d-client.inc')
    return parts

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')
