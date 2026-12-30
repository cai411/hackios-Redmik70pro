"""Cross-compile NativeMetal components only. No mock transport or install."""
from pathlib import Path
import subprocess as sp
import sys

root = Path(__file__).resolve().parents[1]
nm = root / "ref/NativeMetal-z6"
pin = "13fdbead63070f54d7f0a95dfbbac80874fc1c81"
if sp.check_output(["git","-C",nm,"rev-parse","HEAD"],text=True).strip()!=pin:
    sys.exit("NativeMetal revision differs")
out = root/"tmp"/"var53c37z6-objects"
out.mkdir(exist_ok=True)
flags = ["clang++","-target","arm64e-apple-ios27.2","-isysroot","D:/ios/work/sdk/iPhoneOS27.2.sdk",
         "-std=c++20","-Oz","-fblocks","-c"]
for inc in ["schema/include","cpp/pm4-a740/include","cpp/compiler-shim/include",
            "cpp/air-to-nir/include","cpp/pm4-a740/third_party/mesa-registers/generated"]:
    flags.extend(["-I",nm/inc])
sources = [nm/"objc/NativeAdrenoMetalV2/NativeAdrenoMetalV2.mm",
           *sorted((nm/"cpp/pm4-a740/src").glob("*.cpp")),
           nm/"cpp/compiler-shim/src/compiler_shim.cpp"]
for src in sources:
    target = out/(src.stem+".o")
    print(src.name,flush=True)
    with (out/(src.stem+".log")).open("w") as log:
        sp.run(flags+(["-fobjc-arc"] if src.suffix==".mm" else [])+[src,"-o",target],
               check=True,stderr=log)
print("Object files only. AIR/NIR/IR3, Rust and kernel transport not linked.")
