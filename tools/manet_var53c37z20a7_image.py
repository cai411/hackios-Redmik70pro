"""Queue 3 bounded layer submission with z20a7 kernel."""
from pathlib import Path
import runpy

prior=runpy.run_path(str(Path(__file__).with_name('manet_var53c37z20a3_image.py')))
base=prior['base']
root=prior['root']
parts=root/'out/z20a7-parts'
pins=dict(prior['pins'])
pins[base['bridge']]=('ManetMetal19',8,'25a4679eb8083705700bf78a64119f03f9ecb5ef1fd4be2ce245b0aac9a12603')
pins[base['turnip']]=('libmanetTurnip.dylib',6,'137749b7fd4aff859509112cb7463411c6eeee6c259927c793d70a401cd39135')
build=base['build']
checked_inputs=base['checked_inputs']
build.__globals__.update(parts=parts,folder=root/'tmp/var53c37z20a7',pins=pins)

if __name__=='__main__':
    for key in (base['lib'],base['layout']['PLUGIN']):
        name,_,digest=pins[key]
        src=root/'out/z20a5-parts'/name
        if base['sha'](src)!=digest:
            raise ValueError(src)
        if not (parts/name).exists():
            with (parts/name).open('xb') as stream:
                stream.write(src.read_bytes())
    build()
