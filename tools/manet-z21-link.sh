#!/usr/bin/env bash
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
base="$HOME/manet-build"
sdk="$base/iPhoneOS27.2.sdk"
ld="$base/theos/toolchain/linux/iphone/bin/ld"
case "${1-z21}" in
    z21|z21a|z21b|z22|z22a|z22b|z22c|z22d|z23|z24) stage="$repo/out/${1-z21}-parts";;
    *) exit 2 ;;
esac
probe="$base/z20a/probe19.o"
library=libhakios26.dylib
cd "$stage"
test ! -e "$library"
test -s display.o
cmp "$base/z20a/$library" "$repo/out/z20a7-parts/$library"
sha256sum -c - <<EOF
15f94dceec190c813243c1fd7c41e51b04b7c7c882fbb7b167f0d25628e8b69c  $base/z20a/$library
aadc57e394d34fc2ff3a7c0daa25e09b872e6ea8707c6b6404be09c60143d774  $probe
8659669c7f7b9f382bd8638ca856cb0fce1440d73d3fc843aebeb1335fa170bb  pixels.o
EOF
"$ld" -arch arm64e -platform_version ios 27.2 27.2 -syslibroot "$sdk" -dylib \
    -install_name /hakios/lib/libhakios26.dylib -fixup_chains -adhoc_codesign -x -undefined error \
    -F"$sdk/System/Library/PrivateFrameworks" -o "$library" display.o pixels.o "$probe" \
    -lSystem -lobjc -framework Foundation -framework CoreFoundation -framework IOMobileFramebuffer \
    -framework IOSurface -framework IOKit -framework Accelerate
sha256sum "$library"
