#!/usr/bin/env bash
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
base="$HOME/manet-build"
sdk="$base/iPhoneOS27.2.sdk"
ld="$base/theos/toolchain/linux/iphone/bin/ld"
stage="$repo/out/z66-final-parts"
probe="$stage/probe25.o"
library=libhakios26.dylib
cd "$stage"
test ! -e "$library"
test -s display.o
cmp "$base/z20a/$library" "$repo/out/z20a7-parts/$library"
sha256sum -c - <<EOF
15f94dceec190c813243c1fd7c41e51b04b7c7c882fbb7b167f0d25628e8b69c  $base/z20a/$library
8659669c7f7b9f382bd8638ca856cb0fce1440d73d3fc843aebeb1335fa170bb  pixels.o
EOF
clang-21 -target arm64e-apple-ios27.2 -isysroot "$sdk" -fblocks -Oz -c -I "$repo/tools" \
 -I "$repo/ref/NativeMetal-z6/objc/NativeAdrenoMetalV2" -I "$base/z18/abi" -fobjc-arc \
 -DMANET_Z19B -DMANET_Z20A -DMANET_Z9A -DMANET_Z10 -DMANET_Z11 -DMANET_Z12 -DMANET_Z15 -DMANET_Z16 probe25.m -o probe25.o
"$ld" -arch arm64e -platform_version ios 27.2 27.2 -syslibroot "$sdk" -dylib \
    -install_name /hakios/lib/libhakios26.dylib -fixup_chains -adhoc_codesign -x -undefined error \
    -F"$sdk/System/Library/PrivateFrameworks" -o "$library" display.o pixels.o "$probe" \
    -lSystem -lobjc -framework Foundation -framework CoreFoundation -framework IOMobileFramebuffer \
    -framework Metal -framework IOSurface -framework IOKit -framework Accelerate
clang-21 -target arm64e-apple-ios27.2 -isysroot "$sdk" -fblocks -fobjc-arc -Oz -c \
    -I "$repo/ref/NativeMetal-z6/objc/NativeAdrenoMetalV2" -I "$base/z18/abi" \
    manet-z66-discovery.m -o discovery.o
"$ld" -arch arm64e -platform_version ios 27.2 27.2 -syslibroot "$sdk" -bundle \
    -fixup_chains -adhoc_codesign -x -undefined error -o HakiosMetal discovery.o \
    -lSystem -lobjc -framework Foundation -framework CoreFoundation -framework Metal -framework IOKit
llvm-nm-21 -gU HakiosMetal | grep -F '_OBJC_CLASS_$_HakiosMetalDevice'
sha256sum "$library" HakiosMetal
