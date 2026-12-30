"""Use the z22 kernel with a bounded, crop-aware CA stripe client."""
from pathlib import Path
import sys,runpy
tools=Path(__file__).resolve().parent
root=tools.parent
stage=root/'out/z22a-parts'
library=stage/'libhakios26.dylib'
library_pin='780020531bf66bdb2961b9212ad28a066cb1f7c4ba0551519adf50b456062a92'
prior=runpy.run_path(str(tools/'manet-z22-user.py'))
base=prior['base']
once=base['once']

def inputs():
    parts=prior['inputs']()
    del parts['manet-z22-client.inc']
    for name in ('manet-z22a-client.inc','manet-z22a-stripe.h'):
        parts[name]=(tools/name).read_bytes()
    render='manet-z16e-render.inc'
    parts[render]=once(parts[render],b'"manet-z22-client.inc"',b'"manet-z22a-client.inc"')
    return parts

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')
