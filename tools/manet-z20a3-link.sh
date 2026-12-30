#!/usr/bin/env bash
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
base="$HOME/manet-build"
sdk=$base/iPhoneOS27.2.sdk
ld=$base/theos/toolchain/linux/iphone/bin/ld
tag=z20a3
pin=842eaa41761761515d674ea96482a938e2cf503f4b0dcf71b89cb6306d530f69
extra=(ca.o -framework CoreGraphics)
mkdir -p "$base/$tag"
cd "$base/$tag"
src=$base/z18/bridge-inputs/drivers/AdrenoMetal
test "$(git -C "$src" rev-parse HEAD)" = a28c12ee2abee7ad6297c43f54a2629a6c3c33d1
test -z "$(git -C "$src" status --porcelain)"
export PATH=$base/z17/deps/usr/bin:$PATH
export LD_LIBRARY_PATH=$base/z17/deps/usr/lib/x86_64-linux-gnu
python3 -B "$repo/tools/manet-z20a3-front.py" "$src/NativeBridgeMetalFrontend.mm"
clang++-21 -target arm64e-apple-ios27.2 -isysroot "$sdk" -std=c++17 -fobjc-arc -Oz -Wall -Wextra -Wno-deprecated-declarations -fstack-protector-strong -I "$base/z18/abi" -I "$base/z18/mesa/include" -I "$src" -I "$repo/tools" -c front.mm -o frontend.o > front.log 2>&1 || { head -35 front.log; exit 1; }
mkdir -p "$repo/out/$tag-parts"
obj="$repo/out/$tag-parts/bridge.arm64e.o"
if [[ $tag == z20a3 ]]; then
    obj="$repo/out/z19b-parts/bridge.arm64e.o"
    clang-21 -target arm64e-apple-ios27.2 -isysroot "$sdk" -fobjc-arc -fblocks -Oz -Wall -Wextra -Werror -c ca.m -o ca.o
fi
echo "$pin  $obj" | sha256sum -c -
printf '%s\n' _native_bridge_metal_open _native_bridge_metal_status _native_bridge_metal_first_problem _nmb_last_error _nmb_runtime_build > z19.exports
if [[ $tag == z20a3 ]]; then echo _manet_z20_layers >> z19.exports; fi
"$ld" -arch arm64e -platform_version ios 27.2 27.2 -syslibroot "$sdk" -bundle -fixup_chains -adhoc_codesign -x -dead_strip -undefined error -exported_symbols_list z19.exports -map z19.map -o ManetMetal19 frontend.o "$obj" "${extra[@]}" -lSystem -lobjc -lc++ -framework Foundation -framework Metal -framework IOSurface -framework CoreFoundation -framework QuartzCore -lz >link19.log 2>&1 || { head -32 link19.log; exit 1; }
llvm-nm-21 -gU ManetMetal19 | head -10
python3 -B - "$repo" "$tag" <<'PY'
from pathlib import Path
import sys,zlib,hashlib
data=Path("ManetMetal19").read_bytes()
sys.path.insert(0,sys.argv[1]+"/tools")
from test_tramp_signature import checked_pages
print(len(data),checked_pages(data),hashlib.sha256(data).hexdigest(),sum(len(zlib.compress(data[i:i+65536],9)) for i in range(0,len(data),65536)))
p=Path(sys.argv[1])/f'out/{sys.argv[2]}-parts/ManetMetal19'
if not p.exists():
 with p.open('xb') as f:f.write(data)
assert p.read_bytes()==data
PY

