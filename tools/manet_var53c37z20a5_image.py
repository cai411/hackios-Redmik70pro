"""Pack the z20a5 Metal and Turnip builds with the unchanged z20a3 client."""
from pathlib import Path
import runpy
import re

base = runpy.run_path(str(Path(__file__).with_name('manet_var53c37z20a3_image.py')))
layout = base['base']
root = base['root']
parts = root/'out/z20a5-parts'
pins = dict(base['pins'])
pins[layout['turnip']] = ('libmanetTurnip.dylib', 6, '3958d48a0ff7c2accf7802afda1e6263aefec097fb0fa0ef593cb93510e34873')
receipt = parts/'ManetMetal19.sha256'


def metal_digest(path):
    pin = path.read_text(encoding='ascii').strip()
    if not re.fullmatch('[a-f0-9]{64}', pin):
        raise ValueError('invalid Metal link receipt')
    if pin == base['pins'][layout['bridge']][2]:
        raise ValueError('z20a3 bundle cannot verify z20a5')
    return pin


def configure():
    pins[layout['bridge']] = ('ManetMetal19', 8, metal_digest(receipt))

def checked_inputs():
    configure()
    return base['checked_inputs']()

build = base['build']
build.__globals__.update(parts=parts, folder=root/'tmp/var53c37z20a5', pins=pins)

if __name__ == '__main__':
    configure()
    for name in (layout['lib'], layout['layout']['PLUGIN']):
        filename, _, digest = pins[name]
        src = root/'out/z20a3-parts'/filename
        dest = parts/filename
        if layout['sha'](src) != digest:
            raise ValueError(src)
        if not dest.exists():
            with dest.open('xb') as f:
                f.write(src.read_bytes())
    build()
