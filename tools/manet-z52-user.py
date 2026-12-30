"""Dispatch a checked translated SW surface within its owning polygon."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z51-user.py'))
rows=prior['rows']
base=prior['base']
stage=tools.parent/'out/z52-final-parts'
library=stage/'libhakios26.dylib'
library_pin='31499d9ae6dee79757020f4bb7512d2dc69f9fecfcf57dd29182741f9b9dc438'
def inputs():
    parts=prior['inputs']()
    parts['manet-z41-plane.inc']=(tools/'manet-z52-plane.inc').read_bytes()
    for k,before,after in [
        ('manet-z46-nearest.inc','if(!ZB_GET(c41_on) || off','if(!ZB_GET(c41_on) || c52_partial || off'),
        ('manet-z40-context.inc','if(job || plain)','if((job && !c52_partial) || plain)')]:
        parts[k]=base['once'](parts[k],before.encode(),after.encode())
    return parts
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:base['prepare']()
    else:raise SystemExit('use --full for offline verification')

