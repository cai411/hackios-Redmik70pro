"""Build the separate z21b volume. Only the desktop library changes from z21a."""
from pathlib import Path
import runpy

tools=Path(__file__).resolve().parent
a=runpy.run_path(str(tools/'manet_var53c37z21a_image.py'))
base=a['base']
root=base['root']
client=runpy.run_path(str(tools/'manet-z21b-user.py'))
parts=client['stage']
pins=dict(a['pins'])
pins[base['lib']]=('libhakios26.dylib',6,client['library_pin'])
build=base['build']
checked_inputs=base['checked_inputs']
build.__globals__.update(parts=parts,folder=root/'tmp/var53c37z21b',pins=pins)

if __name__=='__main__':
    client['base']['pinned'](client['library'],client['library_pin'])
    for key in (base['bridge'],base['turnip'],base['layout']['PLUGIN']):
        name,_,digest=pins[key]
        data=client['base']['pinned'](a['parts']/name,digest)
        dst=parts/name
        if not dst.exists():
            with dst.open('xb') as f:f.write(data)
        client['base']['pinned'](dst,digest)
    build()
