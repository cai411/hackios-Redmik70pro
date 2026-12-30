"""Independent z20a volume using the same sealed z16f1 source as z19."""
from pathlib import Path
import runpy

base = runpy.run_path(str(Path(__file__).with_name('manet_var53c37z19_image.py')))
root = base['root']
pins = dict(base['pins'])
pins[base['bridge']] = ('ManetMetal19', 8, '8842d8f485f7a984d9bb57c19f7389f93bb0a073fd00f54c10716eed38325743')
pins[base['lib']] = ('libhakios26.dylib', 6, '15f94dceec190c813243c1fd7c41e51b04b7c7c882fbb7b167f0d25628e8b69c')
checked_inputs = base['checked_inputs']
build = base['build']
build.__globals__.update(parts=root/'out/z20a-parts', folder=root/'tmp/var53c37z20a', pins=pins)

if __name__ == '__main__':
    build()
