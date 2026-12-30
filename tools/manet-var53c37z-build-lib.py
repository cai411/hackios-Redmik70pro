"""Link z without local symbols to stay inside the existing APFS extent."""
import argparse
import os
import struct
import subprocess
import sys

ROOT = r"C:\Users\Administrator\Documents\deepseek-harness\default-workspace\manet-bringup"
CLANG = r"C:\msys64\ucrt64\bin\clang.exe"
SDK = r"D:\ios\work\sdk\iPhoneOS27.2.sdk"
FW = os.path.join(SDK, "System", "Library", "Frameworks")
PFW = os.path.join(SDK, "System", "Library", "PrivateFrameworks")
UL = os.path.join(SDK, "usr", "lib")
tbd = lambda p: os.path.join(FW, p)

ap = argparse.ArgumentParser()
ap.add_argument("source")
ap.add_argument("output")
ap.add_argument("--optimize-size", action="store_true")
args = ap.parse_args()
out = os.path.abspath(args.output)
src = os.path.abspath(args.source)
assert src.startswith(os.path.join(ROOT, "tmp", "libsrc") + os.sep)
assert out.startswith(os.path.join(ROOT, "tmp") + os.sep)
cmd = [
    CLANG, "-target", "arm64-apple-ios16.0", "-isysroot", SDK,
    "-I", os.path.join(ROOT, "tmp", "libsrc"),
    ("-Oz" if args.optimize_size else "-O1"), "-dynamiclib", "-fuse-ld=lld", "-nostdlib", "-install_name",
    "/hakios/lib/libhakios26.dylib", "-Wl,-x", "-Wl,-fixup_chains", "-Wl,-adhoc_codesign",
    "-o", out, src,
    tbd("CoreFoundation.framework/CoreFoundation.tbd"),
    tbd("IOKit.framework/Versions/A/IOKit.tbd"),
    tbd("IOSurface.framework/IOSurface.tbd"),
    os.path.join(PFW, "IOMobileFramebuffer.framework", "IOMobileFramebuffer.tbd"),
    os.path.join(UL, "libobjc.A.tbd"), os.path.join(UL, "libSystem.B.tbd"),
]
z8 = os.path.basename(src) == "inject26.var53c37z8-ready.c"
z7 = os.path.basename(src) == "inject26.var53c37z7-ready.c"
if z8 or z7 or os.path.basename(src) == "inject26.var53c37z6-ready.c":
    cmd += ["-fobjc-arc", "-fblocks", os.path.join(ROOT,"tools","manet-var53c37z8.m" if z8 else "manet-var53c37z7.m" if z7 else "manet-var53c37z6.m"),
            tbd("Foundation.framework/Foundation.tbd")]
r = subprocess.run(cmd, capture_output=True, text=True)
print("clang rc", r.returncode)
print((r.stderr or "")[-3000:])
if r.returncode:
    sys.exit(r.returncode)
d = bytearray(open(out, "rb").read())
struct.pack_into("<I", d, 8, 0x80000002)
open(out, "wb").write(d)
rr = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "resign_adhoc.py"), "-q", out], capture_output=True, text=True)
print("resign rc", rr.returncode, (rr.stdout or "")[:200], (rr.stderr or "")[:300])
if rr.returncode: sys.exit(rr.returncode)
print("output", out, "size", os.path.getsize(out))
