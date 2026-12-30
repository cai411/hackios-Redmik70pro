"""Package the dedicated z15 Rust bundle using the verified z9 APFS layout."""
from pathlib import Path
import importlib.util
import runpy

tools = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("z15_layout", tools/"manet_var53c37z9_image.py")
layout = importlib.util.module_from_spec(spec)
spec.loader.exec_module(layout)
layout.PARTS = layout.ROOT/"out/z15-parts"
layout.OUT = layout.ROOT/"tmp/var53c37z15"
layout.PINS = {
    layout.LIB: ("libhakios26.dylib", 6, "d7ef15f379cd762dd5b03206b729ecdbae1a04df8bc800babc60208d8b48a6b5"),
    layout.PLUGIN: ("NativeAdrenoMetal-slim", 8, "f56d00b77ba787b5eb20cc88a982a1f23c754c51937c1482f0ef75f7de21a4bc"),
}
checked_inputs = layout.checked_inputs


def compile_probe():
    compiler = runpy.run_path(str(tools/"manet_var53c37z12_image.py"))
    compiler["compile_probe"](layout.PARTS/"libhakios26.dylib", ["-DMANET_Z15"])


if __name__ == "__main__":
    layout.build()
