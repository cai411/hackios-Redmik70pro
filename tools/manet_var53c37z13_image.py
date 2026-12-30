"""Package the dedicated z13 Rust bundle using the verified z9 APFS layout."""
from pathlib import Path
import importlib.util
import runpy

tools = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("z13_layout", tools/"manet_var53c37z9_image.py")
layout = importlib.util.module_from_spec(spec)
spec.loader.exec_module(layout)
layout.PARTS = layout.ROOT/"out/z13-parts"
layout.OUT = layout.ROOT/"tmp/var53c37z13"
layout.PINS = {
    layout.LIB: ("libhakios26.dylib", 6, "cf6d8506f0d214ebce2ff90c2a948ba7442a9574c8af0af2c1d30a0261920b21"),
    layout.PLUGIN: ("NativeAdrenoMetal-slim", 8, "6f6b7e3eca100db67e944271e4f04a1a682ceac29745b3687768d7b92e5ee5d4"),
}
checked_inputs = layout.checked_inputs


def compile_probe():
    compiler = runpy.run_path(str(tools/"manet_var53c37z12_image.py"))
    compiler["compile_probe"](layout.PARTS/"libhakios26.dylib", ["-DMANET_Z13"])


if __name__ == "__main__":
    layout.build()
