"""Independent submission diagnostic. The z20a2 kernel advertises only host import."""
from pathlib import Path
import runpy

prior=runpy.run_path(str(Path(__file__).with_name('manet_var53c37z20a3_image.py')))
base=prior['base']
root=prior['root']
parts=root/'out/z20a6r1-parts'
pins=dict(prior['pins'])
pins[base['bridge']]=('ManetMetal19',8,'fed20fd48974250b7a51671e1c5e929e53b5177a45ccb7f61b77c8cecb12b748')
pins[base['turnip']]=('libmanetTurnip.dylib',6,'c37cc12d24e78b4fbb5e95a7d2e58ee4488990a9e95a8064961c61c99505d985')
build=base['build']
checked_inputs=base['checked_inputs']
build.__globals__.update(parts=parts,folder=root/'tmp/var53c37z20a6r1',pins=pins)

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
