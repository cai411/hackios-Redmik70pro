"""Dispatch a checked 828x1792 SW surface within its owning polygon."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z41-user.py'))
rows=prior['rows']
base=prior['base']
stage=tools.parent/'out/z43-final-parts'
library=stage/'libhakios26.dylib'
library_pin='3e67135a6f7a94bc23c78d9d800ff764cdf13918cb5d1fa9d9e875a10f8ae364'
def inputs():
    parts=prior['inputs']()
    parts['manet-z41-plane.inc']=(tools/'manet-z43-plane.inc').read_bytes()
    # Leave the second slow-job allowance for a real polygon.
    k='manet-z23-client.inc'
    parts[k]=base['once'](parts[k],b'c23_sent>=(group==1?20:64)',b'c23_slow || c23_rows>=2*C23_ROWS')
    return parts
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

