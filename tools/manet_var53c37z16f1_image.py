"""Package z16f1 in its own image using the pinned RAM2c snapshot layout."""
from pathlib import Path
import importlib.util

tools = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('z16f1_layout', tools/'manet_var53c37z9_image.py')
layout = importlib.util.module_from_spec(spec)
spec.loader.exec_module(layout)
layout.PARTS = layout.ROOT/'out/z16f1-parts'
layout.OUT = layout.ROOT/'tmp/var53c37z16f1'
layout.PINS = {
    layout.LIB: ('libhakios26.dylib', 6, '6e329c40d368b39ec9f590f4728bbc887f4e97b8064cfc74d403bf57502f911b'),
    layout.PLUGIN: ('NativeAdrenoMetal-slim', 8, '6ffdf72702fdeca085ebc88823d602a59d3bdb63e828b73fe95f129ae1b90ad2'),
}
checked_inputs = layout.checked_inputs

if __name__ == '__main__':
    layout.build()
