"""Independent z20a3 volume using the same sealed z16f1 source as z19."""
from pathlib import Path
import runpy

base = runpy.run_path(str(Path(__file__).with_name('manet_var53c37z19_image.py')))
root = base['root']
pins = dict(base['pins'])
pins[base['bridge']] = ('ManetMetal19', 8, 'cf00a9df0036fc2a8f5ea7b1fb4f4548c40fd3f4867aaebda50cedc036873ba8')
pins[base['lib']] = ('libhakios26.dylib', 6, '15f94dceec190c813243c1fd7c41e51b04b7c7c882fbb7b167f0d25628e8b69c')
pins[base['turnip']] = ('libmanetTurnip.dylib', 6, 'a4db524a76007dbb9cb6908029d79a10bc55c8773b54a343fb8ab03b747a4e7a')
checked_inputs = base['checked_inputs']
build = base['build']
build.__globals__.update(parts=root/'out/z20a3-parts', folder=root/'tmp/var53c37z20a3', pins=pins)

if __name__ == '__main__':
    # Only the late-loaded Metal bundle changes from z20a2.
    for name in (base['turnip'],base['lib'],base['layout']['PLUGIN']):
        filename,_,digest=pins[name]
        src=root/'out/z20a2-parts'/filename
        dst=root/'out/z20a3-parts'/filename
        if base['sha'](src)!=digest:
            raise ValueError(src)
        if not dst.exists():
            with dst.open('xb') as stream:stream.write(src.read_bytes())
    build()
