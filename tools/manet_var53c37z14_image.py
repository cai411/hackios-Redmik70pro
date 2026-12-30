"""Package the dedicated z14 Rust bundle using the verified z9 APFS layout."""
from pathlib import Path
import importlib.util
import runpy

tools = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("z14_layout", tools/"manet_var53c37z9_image.py")
layout = importlib.util.module_from_spec(spec)
spec.loader.exec_module(layout)
layout.PARTS = layout.ROOT/"out/z14-parts"
layout.OUT = layout.ROOT/"tmp/var53c37z14"
layout.PINS = {
    layout.LIB: ("libhakios26.dylib", 6, "04d93f5ffd6756ca8ce3b594b569eb8c9b2c275746c1b9d8fae983cbccd0dc09"),
    layout.PLUGIN: ("NativeAdrenoMetal-slim", 8, "9d12d71c9f9082a3912b9895419582f8d8e131e45206fe813964d66c8c35c517"),
}
checked_inputs = layout.checked_inputs


def compile_probe():
    compiler = runpy.run_path(str(tools/"manet_var53c37z12_image.py"))
    compiler["compile_probe"](layout.PARTS/"libhakios26.dylib", ["-DMANET_Z14"])


if __name__ == "__main__":
    layout.build()
