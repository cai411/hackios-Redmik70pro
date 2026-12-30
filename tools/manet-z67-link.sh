#!/usr/bin/env bash
# Compile the unmodified NativeMetal encoder with AIR and the independent presenter.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
base="$HOME/manet-build"
sdk="$base/iPhoneOS27.2.sdk"
ld="$base/theos/toolchain/linux/iphone/bin/ld"
old="$repo/out/z16-parts"
variant=z67-native
if [[ ${1-} == --split ]]; then variant=z67b-native; shift; fi
if [[ ${1-} == --trace ]]; then variant=z68-native; shift; fi
if [[ ${1-} == --texture ]]; then variant=z69-native; shift; fi
if [[ ${1-} == --pair70 ]]; then variant=z70-native; shift; fi
out="$repo/out/$variant"
work="$base/$variant"
mkdir -p "$out" "$work"
cd "$work"
test ! -e "$out/NativeAdrenoMetal"
if [[ ${1-} != --verify-only ]]; then
src="$repo/out/z67-native/src"
objc="$out/src/objc/NativeAdrenoMetalV2/NativeAdrenoMetalV2.mm"
test -s "$out/native.pac.o"
test -s "$out/symbols"
if [[ $variant == z67-native ]]; then
    cmp "$objc" <(cat "$repo/ref/NativeMetal-z6/objc/NativeAdrenoMetalV2/NativeAdrenoMetalV2.mm"; echo; cat "$repo/tools/manet-z67-present.inc")
else
    grep -Fq 'manet_z67_pair((uint32_t)port, &_manetDisplay, &_dev)' "$objc"
    grep -Fq 'manet_z16_step(display,' "$objc"
fi
for rel in cpp/pm4-a740 cpp/compiler-shim schema/include; do
    diff -qr "$src/$rel" "$old/src/$rel"
done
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
            -I "$src/objc/NativeAdrenoMetalV2" -c "$objc" -o "$stem.o"
    else
        clang++-21 "${common[@]}" "${flags[@]}" -c "$air/src/$stem.cpp" -o "$stem.o"
    fi
}
objs=(NativeAdrenoMetalV2 air_to_nir ir3_pipeline air_to_nir_cabi mtlb_parser bitcode_reader air_metadata air_cache)
if [[ $variant != z67-native ]]; then
    compile_native_air NativeAdrenoMetalV2 >NativeAdrenoMetalV2.log 2>&1 || { tail -40 NativeAdrenoMetalV2.log; exit 1; }
    for name in "${objs[@]:1}"; do cp "$base/z67-native/$name.o" "$name.o"; done
else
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
fi
libs=()
for lib in freedreno/ir3/libfreedreno_ir3 freedreno/isa/libir3encode freedreno/isa/libir3decode \
    freedreno/common/libfreedreno_common compiler/nir/libnir compiler/isaspec/libisaspec compiler/libcompiler \
    util/libmesa_util c11/impl/libmesa_util_c11 util/libmesa_util_simd util/blake3/libblake3; do
    libs+=("$bld/src/$lib.a")
done
"$ld" -arch arm64e -platform_version ios 27.2 27.2 -syslibroot "$sdk" -fixup_chains -adhoc_codesign \
    -x -undefined error -F"$sdk/System/Library/PrivateFrameworks" -exported_symbols_list "$out/symbols" \
    -bundle -dead_strip -map native-air.map -o NativeAdrenoMetal "${objs[@]/%/.o}" \
    "$old"/{compiler_shim,descriptors_a740,emitter,gmem_a740,ib_writer,sysmem_3d,ubwc_a740}.o "$out/native.pac.o" \
    "${libs[@]}" -lSystem -lc++ -lobjc -lz -framework Foundation -framework CoreFoundation \
    -framework Metal -framework QuartzCore -framework IOSurface -framework IOKit -framework OSLog -weak_framework IOGPU
for func in nm_air_metallib_list_functions nm_air_compile nm_air_compiler_create nm_air_link_vs_fs; do
    grep -m1 -E "[[:space:]]_$func$" native-air.map
done
fi
python3 -B - "$repo" "$variant" <<'PY'
from pathlib import Path
import hashlib, sys, subprocess
root = Path(sys.argv[1])
out = root/'out'/sys.argv[2]
sys.path.insert(0, str(root / 'tools'))
from test_tramp_signature import checked_pages
name = 'NativeAdrenoMetal'
data = Path(name).read_bytes()
if b'AIR metallib loading requires cpp/air-to-nir compiler linked' in data:
    raise ValueError('AIR compiler disabled')
for blocked in (b'manet fixed pass mismatch',b'manet fixed pipeline required',b'manet_z15_receipt'):
    if blocked in data:
        raise ValueError(blocked)
link_map = Path('native-air.map').read_bytes().split(b'# Dead Stripped Symbols:')[0]
live = {row.split()[-1] for row in link_map.splitlines() if row.startswith(b'0x')}
if out.name != 'z67-native' and b'_manet_z67_pair' not in live:
    raise ValueError('missing paired connection')
# The upstream encoder commits pipeline state and primitives as one draw bundle.
# The legacy bare nm_v2_batch_draw_primitives entry is dead stripped here.
for fn in ('nm_v2_batch_commit_draw_bundle','nm_v2_batch_commit','nm_v2_batch_commit_with_seeds','manet_z16_present',
           'nm_air_compile','nm_air_compiler_create','nm_air_link_vs_fs'):
    if ('_'+fn).encode() not in live:
        raise ValueError(fn)
symbols = subprocess.check_output(['llvm-nm-21','-gU',name], text=True)
for symbol in (out/'symbols').read_text().splitlines():
    if not any(s.endswith(' '+symbol) for s in symbols.splitlines()):
        raise ValueError(symbol)
print(name, len(data), checked_pages(data), 'signed pages', hashlib.sha256(data).hexdigest())
with (out/name).open('xb') as f:
    f.write(data)
PY
