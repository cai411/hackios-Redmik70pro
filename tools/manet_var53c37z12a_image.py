"""Rebuild only the z12 probe with a dedicated 128 KiB instruction buffer."""
from pathlib import Path
import runpy

common = runpy.run_path(str(Path(__file__).with_name("manet_var53c37z12_image.py")))
ROOT = common["ROOT"]
OUT = ROOT / "tmp/var53c37z12a"
PROBE = ROOT / "out/z12a-parts/libhakios26.dylib"
SHA = "0e321f0766f96baa082ed7ececb8a9edda3c40ca343d70e34a6e8edd9b2f7958"


def compile_probe():
    common["compile_probe"](PROBE, ["-DMANET_Z12A"])


def checked_inputs():
    return common["checked_inputs"](PROBE, SHA)


if __name__ == "__main__":
    if not PROBE.exists():
        compile_probe()
    common["write_image"](checked_inputs(), OUT)
