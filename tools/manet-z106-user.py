from pathlib import Path
import runpy,sys
t=Path(__file__).resolve().parent
prior=runpy.run_path(str(t/'manet-z77-user.py'))
base=prior['base']
rows=prior['rows']
stage=t.parent/'out/z106-final-parts'
library=stage/'libhakios26.dylib'
library_pin='3f3ca3bd41ad686b24600e2269236f5bf0aaa5d7a26bac857295927060ea9ed4'
native_pin='cdecc92fd89469b23ca97877fd2694316b87ce1ae5c15aa14e9a8ed197238928'
native_bytes=13882718
discovery_pin=prior['discovery_pin']

def inputs():
    parts=runpy.run_path(str(t/'manet-z106-routing.py'))['attach'](prior['inputs']())
    return parts

if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    base['prepare'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
    if sys.argv[1:]==['--full']:
        base['pinned'](library,library_pin)
        base['verify'](True)
    elif not sys.argv[1:]:
        base['prepare']()
        for name,src,digest in [
            ('HakiosMetal',prior['stage']/'HakiosMetal',discovery_pin),
            ('NativeAdrenoMetal',t.parent/'out/z70-native/NativeAdrenoMetal',native_pin)]:
            blob=base['pinned'](src,digest)
            if name=='NativeAdrenoMetal' and len(blob)!=native_bytes:raise ValueError('plugin length')
            path=stage/name
            if not path.exists():
                with path.open('xb') as f:f.write(blob)
            if path.read_bytes()!=blob:raise ValueError('staged '+name)
    else:raise SystemExit('use --full for offline verification')
