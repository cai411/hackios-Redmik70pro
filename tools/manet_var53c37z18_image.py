"""Use the verified z16f1 base with independent z18 files and the z17 volume checks."""
from pathlib import Path
import runpy

tools=Path(__file__).resolve().parent
previous=runpy.run_path(str(tools/'manet_var53c37z17_image.py'))
build,checked_inputs=previous['build'],previous['checked_inputs']
pins=dict(previous['pins'])
for key,digest in [(previous['lib'],'192ac544bc2372ba9c52a54c9bd52e29aceed01c56e7f2c93e5d00f0e6b48884'),
                   (previous['turnip'],'7be3f80244f3924253d44ad0a0aae58cd8c19bdb57d51cc36bb5c9f4bf0fbab4')]:
    pins[key]=(*pins[key][:2],digest)
build.__globals__.update(parts=tools.parent/'out/z18-parts',folder=tools.parent/'tmp/var53c37z18',pins=pins)
if __name__=='__main__':
    build()
