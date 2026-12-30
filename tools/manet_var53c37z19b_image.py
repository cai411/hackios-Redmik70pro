"""Independent z19b volume using the same sealed z16f1 source as z19."""
from pathlib import Path
import runpy

base = runpy.run_path(str(Path(__file__).with_name('manet_var53c37z19_image.py')))
root = base['root']
pins = dict(base['pins'])
pins[base['bridge']] = ('ManetMetal19', 8, '433215ea5d16cfeb791467a54220270a9f0fa1d07a9dc6187104716b20691457')
pins[base['lib']] = ('libhakios26.dylib', 6, '028f7c52d57ac22200fd88d4078627eb37f3bc25e1f06fcf1b3b1c9374be8d95')
checked_inputs = base['checked_inputs']
build = base['build']
build.__globals__.update(parts=root/'out/z19b-parts', folder=root/'tmp/var53c37z19b', pins=pins)

if __name__ == '__main__':
    build()
