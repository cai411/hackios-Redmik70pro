"""Package z16f in its own image using the pinned RAM2c snapshot layout."""
from pathlib import Path
import importlib.util

tools = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('z16f_layout', tools/'manet_var53c37z9_image.py')
layout = importlib.util.module_from_spec(spec)
spec.loader.exec_module(layout)
layout.PARTS = layout.ROOT/'out/z16f-parts'
layout.OUT = layout.ROOT/'tmp/var53c37z16f'
layout.PINS = {
    layout.LIB: ('libhakios26.dylib', 6, '71a25c2415e3f0c625f1e1b340343d36145c6c27fcb714a3a81512879ff413b4'),
    layout.PLUGIN: ('NativeAdrenoMetal-slim', 8, '6ffdf72702fdeca085ebc88823d602a59d3bdb63e828b73fe95f129ae1b90ad2'),
}
checked_inputs = layout.checked_inputs

if __name__ == '__main__':
    layout.build()
