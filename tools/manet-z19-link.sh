#!/usr/bin/env bash
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
base="$HOME/manet-build"
sdk=$base/iPhoneOS27.2.sdk
ld=$base/theos/toolchain/linux/iphone/bin/ld
tag=z19
pin=38e88fd8677e92aec29f26fdff239761ec3091dff69367eb15bae1a3bbc6838a
flags=()
extra=()
if [[ ${1:-} == z19b || ${1:-} == z20a ]]; then
    tag=z19b
    pin=842eaa41761761515d674ea96482a938e2cf503f4b0dcf71b89cb6306d530f69
    flags=(-DMANET_Z19B)
    if [[ $1 == z20a ]]; then
        tag=z20a
        flags+=(-DMANET_Z20A)
        extra=(ca.o -framework CoreGraphics)
    fi
elif (( $# )); then exit 2; fi
mkdir -p "$base/$tag"
cd "$base/$tag"
src=$base/z18/bridge-inputs/drivers/AdrenoMetal
test "$(git -C "$src" rev-parse HEAD)" = a28c12ee2abee7ad6297c43f54a2629a6c3c33d1
test -z "$(git -C "$src" status --porcelain)"
export PATH=$base/z17/deps/usr/bin:$PATH
export LD_LIBRARY_PATH=$base/z17/deps/usr/lib/x86_64-linux-gnu
clang++-21 -target arm64e-apple-ios27.2 -isysroot "$sdk" -std=c++17 -fobjc-arc -Oz -Wall -Wextra -Wno-deprecated-declarations -fstack-protector-strong -I "$base/z18/abi" -I "$base/z18/mesa/include" -c "$src/NativeBridgeMetalFrontend.mm" -o frontend.o > front.log 2>&1 || { head -35 front.log; exit 1; }
mkdir -p "$repo/out/$tag-parts"
obj="$repo/out/$tag-parts/bridge.arm64e.o"
if [[ $tag == z20a ]]; then
    obj="$repo/out/z19b-parts/bridge.arm64e.o"
    clang-21 -target arm64e-apple-ios27.2 -isysroot "$sdk" -fobjc-arc -fblocks -Oz -Wall -Wextra -Werror -c "$repo/tools/manet-z20-ca.m" -o ca.o
fi
echo "$pin  $obj" | sha256sum -c -
printf '%s\n' _native_bridge_metal_open _native_bridge_metal_status _native_bridge_metal_first_problem _nmb_last_error _nmb_runtime_build > z19.exports
if [[ $tag == z20a ]]; then echo _manet_z20_layers >> z19.exports; fi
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

tools=$repo/tools
old=$repo/out/z16f1-parts
dest=$repo/out/$tag-parts
echo "da1732c66db42ceae19e0cea2e78ebedbcc103264c68e0acc67b2f212c61ea73  $tools/manet-z16f1-probe.m" | sha256sum -c -
sed 's/^void z6_probe(Log log)/static void prior_probe(Log log)/' "$tools/manet-z16f1-probe.m" >probe19.m
echo '#include "manet-z19-metal.inc"' >>probe19.m
clang-21 -target arm64e-apple-ios27.2 -isysroot "$sdk" -fblocks -Oz -c -I "$tools" \
 -I "$repo/ref/NativeMetal-z6/objc/NativeAdrenoMetalV2" -I "$base/z18/abi" -fobjc-arc \
 "${flags[@]}" -DMANET_Z9A -DMANET_Z10 -DMANET_Z11 -DMANET_Z12 -DMANET_Z15 -DMANET_Z16 probe19.m -o probe19.o
"$ld" -arch arm64e -platform_version ios 27.2 27.2 -syslibroot "$sdk" -dylib \
 -install_name /hakios/lib/libhakios26.dylib -fixup_chains -adhoc_codesign -x -undefined error \
 -F"$sdk/System/Library/PrivateFrameworks" -o libhakios26.dylib "$old/display.o" "$old/pixels.o" probe19.o \
 -lSystem -lobjc -framework Foundation -framework CoreFoundation -framework IOMobileFramebuffer \
 -framework IOSurface -framework IOKit -framework Accelerate
for path in libhakios26.dylib "$old/NativeAdrenoMetal-slim" "$repo/out/z18-parts/libmanetTurnip.dylib"; do
    dst="$dest/${path##*/}"
    test -e "$dst" || cp -n "$path" "$dst"
    cmp "$path" "$dst"
    sha256sum "$dst"
done
