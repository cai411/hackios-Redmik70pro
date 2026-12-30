#!/usr/bin/env bash
# Offline candidate only. No publication, no changes to the pinned z64 image.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
base="$HOME/manet-build"
sdk="$base/iPhoneOS27.2.sdk"
ld="$base/theos/toolchain/linux/iphone/bin/ld"
old="$repo/out/z16-parts"
out="$repo/out/z64-air-offline"
work="$base/z64-air-offline"
mkdir -p "$out" "$work"
cd "$work"
test ! -e "$out/NativeAdrenoMetal-air"
printf '%s  %s\n' 9eec054240f328c3f2ccf46696e83b10e76d1534fa15d61dd980cb7223b8c766 \
  "$old/src/objc/NativeAdrenoMetalV2/NativeAdrenoMetalV2.mm" | sha256sum -c -
src="$old/src"
air="$src/cpp/air-to-nir"
mesa="$base/z20a7/mesa"
bld="$base/z20a7/ios"
test -s "$air/include/air_to_nir/air_to_nir_cabi.h"
grep -q b72ff1eb2138026ed6aba524770899faabf7d7c8 "$base/z20a7/unixnu/scripts/data/adreno-compiler-inputs.json"
# The Linux clang driver with the Darwin SDK does not supply INFINITY
# to all C++ translation units, including Metal's acceleration declarations.
cat > air_math.hpp <<'HPP'
#include <cmath>
#ifndef INFINITY
#define INFINITY (__builtin_inff())
#endif
HPP
common=(-target arm64e-apple-ios27.2 -isysroot "$sdk" -Oz -std=c++20 -fstack-protector-strong -fblocks -include air_math.hpp)
flags=(-DNM_AIR_HAS_MESA=1 -DNDEBUG -DUTIL_ARCH_LITTLE_ENDIAN=1 -DUTIL_ARCH_BIG_ENDIAN=0
       -DHAVE_PTHREAD=1 -DHAVE_TIMESPEC_GET=1 -DHAVE_STRUCT_TIMESPEC=1
       -I "$air/include" -I "$air/src" -isystem "$mesa/include")
for path in src src/compiler src/compiler/nir src/freedreno src/freedreno/common src/freedreno/ir3 src/freedreno/isa; do
    flags+=(-isystem "$mesa/$path" -isystem "$bld/$path")
done
compile_native_air() {
    local stem=$1
    if [[ $stem == NativeAdrenoMetalV2 ]]; then
        clang++-21 "${common[@]}" -fobjc-arc -I "$src/schema/include" -I "$src/cpp/pm4-a740/include" \
            -I "$src/cpp/compiler-shim/include" -I "$air/include" \
            -I "$src/cpp/pm4-a740/third_party/mesa-registers/generated" \
            -c "$src/objc/NativeAdrenoMetalV2/$stem.mm" -o "$stem.o"
    else
        clang++-21 "${common[@]}" "${flags[@]}" -c "$air/src/$stem.cpp" -o "$stem.o"
    fi
}
objs=(NativeAdrenoMetalV2 air_to_nir ir3_pipeline air_to_nir_cabi mtlb_parser bitcode_reader air_metadata air_cache)
for ((i=0;i<8;i+=4)); do
    pids=()
    for name in "${objs[@]:i:4}"; do
        (compile_native_air "$name" >"$name.log" 2>&1) &
        pids+=("$!")
    done
    rc=0
    for pid in "${pids[@]}"; do wait "$pid" || rc=1; done
    if ((rc)); then grep -m5 'error:' ./*.log || true; exit 1; fi
    printf 'compiled %s\n' "${objs[@]:i:4}"
done
libs=()
for lib in freedreno/ir3/libfreedreno_ir3 freedreno/isa/libir3encode freedreno/isa/libir3decode \
    freedreno/common/libfreedreno_common compiler/nir/libnir compiler/isaspec/libisaspec compiler/libcompiler \
    util/libmesa_util c11/impl/libmesa_util_c11 util/libmesa_util_simd util/blake3/libblake3; do
    libs+=("$bld/src/$lib.a")
done
"$ld" -arch arm64e -platform_version ios 27.2 27.2 -syslibroot "$sdk" -fixup_chains -adhoc_codesign \
    -x -undefined error -F"$sdk/System/Library/PrivateFrameworks" -exported_symbols_list "$old/z9.exports" \
    -bundle -dead_strip -map native-air.map -o NativeAdrenoMetal-air "${objs[@]/%/.o}" \
    "$old"/{compiler_shim,descriptors_a740,emitter,gmem_a740,ib_writer,sysmem_3d,ubwc_a740,native.pac}.o \
    "${libs[@]}" -lSystem -lc++ -lobjc -lz -framework Foundation -framework CoreFoundation \
    -framework Metal -framework QuartzCore -framework IOSurface -framework IOKit -framework OSLog -weak_framework IOGPU
for func in nm_air_metallib_list_functions nm_air_compile nm_air_compiler_create nm_air_link_vs_fs; do
    grep -m1 -E "[[:space:]]_$func$" native-air.map
done
python3 -B - "$repo" <<'PY'
from pathlib import Path
import hashlib, sys, subprocess
root = Path(sys.argv[1])
sys.path.insert(0, str(root / 'tools'))
from test_tramp_signature import checked_pages
name = 'NativeAdrenoMetal-air'
data = Path(name).read_bytes()
if b'AIR metallib loading requires cpp/air-to-nir compiler linked' in data:
    raise ValueError('AIR compiler disabled')
symbols = subprocess.check_output(['llvm-nm-21','-gU',name], text=True)
for symbol in (root/'out/z16-parts/z9.exports').read_text().splitlines():
    if not any(s.endswith(' '+symbol) for s in symbols.splitlines()):
        raise ValueError(symbol)
print(name, len(data), checked_pages(data), 'signed pages', hashlib.sha256(data).hexdigest())
with (root/'out/z64-air-offline'/name).open('xb') as f:
    f.write(data)
PY
