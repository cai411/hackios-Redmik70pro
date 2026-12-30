#!/usr/bin/env bash
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
base=$HOME/manet-build
sdk=$base/iPhoneOS27.2.sdk
src=$base/z18/bridge-inputs/drivers/AdrenoMetal
test "$(git -C "$src" rev-parse HEAD)" = a28c12ee2abee7ad6297c43f54a2629a6c3c33d1
test -z "$(git -C "$src" status --porcelain)"
export PATH=$base/z17/deps/usr/bin:$PATH
export LD_LIBRARY_PATH=$base/z17/deps/usr/lib/x86_64-linux-gnu
cd "$base/z20a5"
out=$repo/out/z20a5-parts
test ! -e "$out/ManetMetal19"
test ! -e "$out/ManetMetal19.sha256"
python3 -B "$repo/tools/manet-z20a5-front.py" "$src/NativeBridgeMetalFrontend.mm"
cmp ca.m "$base/z20a3/ca.m"
clang++-21 -target arm64e-apple-ios27.2 -isysroot "$sdk" -std=c++17 -fobjc-arc -Oz -Wall -Wextra -Wno-deprecated-declarations -fstack-protector-strong -I "$base/z18/abi" -I "$base/z18/mesa/include" -I "$src" -I "$repo/tools" -c front.mm -o frontend.o > front.log 2>&1 || { grep -C2 'error:' front.log; exit 1; }
clang-21 -target arm64e-apple-ios27.2 -isysroot "$sdk" -fobjc-arc -fblocks -Oz -Wall -Wextra -Werror -c ca.m -o ca.o
obj="$out/bridge.arm64e.o"
echo "52c099f672317e4ccb58a92e3942cbd6f01db15fdef452c2ff1a1f453c470e1d  $obj" | sha256sum -c -
llvm-nm-21 -u "$obj" | grep -E '(^| )_manet_retained_pixels$'
printf '%s\n' _native_bridge_metal_open _native_bridge_metal_status _native_bridge_metal_first_problem _nmb_last_error _nmb_runtime_build _manet_z20_layers > z20.exports
"$base/theos/toolchain/linux/iphone/bin/ld" -arch arm64e -platform_version ios 27.2 27.2 -syslibroot "$sdk" -bundle -fixup_chains -adhoc_codesign -x -dead_strip -undefined error -exported_symbols_list z20.exports -map z20.map -o ManetMetal19 frontend.o "$obj" ca.o -framework CoreGraphics -lSystem -lobjc -lc++ -framework Foundation -framework Metal -framework IOSurface -framework CoreFoundation -framework QuartzCore -lz
llvm-nm-21 -gU ManetMetal19
python3 -B - "$repo" <<'PY'
from pathlib import Path
import sys,hashlib
repo=Path(sys.argv[1])
sys.path.insert(0,str(repo/'tools'))
from test_tramp_signature import checked_pages
data=Path("ManetMetal19").read_bytes()
digest=hashlib.sha256(data).hexdigest()
print(len(data), checked_pages(data), digest)
target=repo/'out/z20a5-parts/ManetMetal19'
with target.open('xb') as f:
    f.write(data)
if target.read_bytes()!=data:
    raise ValueError('Metal bundle readback failed')
with target.with_suffix('.sha256').open('x') as f:
    f.write(digest+'\n')
PY
