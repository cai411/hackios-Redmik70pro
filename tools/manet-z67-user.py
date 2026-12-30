"""Pair the new native plugin with the z66 Metal discovery bundle."""
from pathlib import Path
import runpy,sys
tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z66-user.py'))
base=prior['base']
rows=prior['rows']
stage=tools.parent/'out/z67-final-parts'
library=stage/'libhakios26.dylib'
library_pin='9e0bbdb652ccd066b468df5e647fde297bf97afb9ffcf18ef19772b1c9b109d9'
discovery_pin=prior['discovery_pin']
native_pin='c27be19bc0978156d4381719bab19c7f90aa1011bc410ed294c369def3552c30'
def inputs():
    parts=prior['inputs']()
    k='manet-z16f1-ready.inc'
    parts[k]=base['once'](parts[k],b'ZF1_BYTES=13352082',b'ZF1_BYTES=13865982')
    # Retire the fixed z15 probe. Both queues now have dedicated ownership.
    k='probe25.m'
    parts[k]=base['once'](parts[k],b'z15_draw(d,q,h,log);c64_pipeline',b'c64_pipeline')
    return parts
if __name__=='__main__':
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:
        base['prepare']()
        for name,src,digest in [
            ('HakiosMetal',prior['stage']/'HakiosMetal',discovery_pin),
            ('NativeAdrenoMetal',tools.parent/'out/z67b-native/NativeAdrenoMetal',native_pin)]:
            blob=base['pinned'](src,digest)
            with (stage/name).open('xb') as f: f.write(blob)
    else:raise SystemExit('use --full for offline verification')
