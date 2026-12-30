"""Reuse the already checked z68 client when the plugin has the same size."""
from pathlib import Path
from hashlib import sha256
import runpy,sys

tools=Path(__file__).resolve().parent
prior=runpy.run_path(str(tools/'manet-z68-user.py'))
inputs=prior['inputs']
rows=prior['rows']
base=prior['base']
stage=tools.parent/'out/z69-final-parts'
library=stage/'libhakios26.dylib'
library_pin=prior['library_pin']
discovery_pin=prior['discovery_pin']
native_pin='12b760e2a8a6b867634756c5c5c4d756886824d8bccb5ebb9db4fbfe7b00b6df'
native_bytes=prior['native_bytes']

def prepare():
    old=prior['stage']
    native=base['pinned'](tools.parent/'out/z69-native/NativeAdrenoMetal',native_pin)
    if len(native)!=native_bytes:raise ValueError('rebuild prewarm client')
    parts=inputs()
    parts['NativeAdrenoMetal']=native
    parts['HakiosMetal']=base['pinned'](old/'HakiosMetal',discovery_pin)
    parts[library.name]=base['pinned'](prior['library'],library_pin)
    parts['display.o']=(old/'display.o').read_bytes()
    stage.mkdir(exist_ok=True)
    for key,data in parts.items():
        target=stage/key
        if not target.exists():
            with target.open('xb') as stream:stream.write(data)
        if target.read_bytes()!=data:raise ValueError('different staged '+key)
    print('verified z68 client, z66 discovery, z69 native',sha256(native).hexdigest())
if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    if sys.argv[1:] not in ([],['--full']):raise SystemExit('use --full to rerun client tests')
    prepare()
    if sys.argv[1:]:
        base['verify'].__globals__.update(stage=stage,library=library,inputs=inputs,expected_library=library_pin)
        base['verify'](True)
