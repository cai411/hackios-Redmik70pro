"""Build the z21a RAM2c volume with the original z20a7 bridge, ICD and plugin."""
from pathlib import Path
import runpy

prior = runpy.run_path(str(Path(__file__).with_name('manet_var53c37z20a7_image.py')))
base = prior['base']
root = prior['root']
parts = root / 'out/z21a-parts'
pins = dict(prior['pins'])
pins[base['lib']] = ('libhakios26.dylib', 6, '18c2f16c99eed818ded17ca7559a764d9ef4015d5966832081df924e328734df')
build = base['build']
checked_inputs = base['checked_inputs']
build.__globals__.update(parts=parts, folder=root / 'tmp/var53c37z21a', pins=pins)


if __name__ == '__main__':
    if base['sha'](parts / pins[base['lib']][0]) != pins[base['lib']][2]:
        raise ValueError('Unverified z21a library')
    for key in (base['bridge'], base['turnip'], base['layout']['PLUGIN']):
        name, _, digest = pins[key]
        src = prior['parts'] / name
        if base['sha'](src) != digest:
            raise ValueError(src)
        dst = parts / name
        if not dst.exists():
            with dst.open('xb') as stream:
                stream.write(src.read_bytes())
        if base['sha'](dst) != digest:
            raise ValueError(dst)
    build()
