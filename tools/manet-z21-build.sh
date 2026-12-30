#!/usr/bin/env bash
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
base=$HOME/manet-build
version=${1-z21}
case "$version" in
    z21) generator=manet-z21-board.py ;;
    z21a) generator=manet-z21a-source.py ;;
    z22) generator=manet-z22-board.py ;;
    z23) generator=manet-z23-board.py ;;
    z24d) generator=manet-z24d-board.py ;;
    z24p) generator=manet-z24d-board.py ;;
    *) exit 2 ;;
esac
work=$base/var53c37$version-clean
dest=$repo/dist/xnu27-var53c37$version
if [ ! -e "$work" ]; then
    mkdir "$work"
    source_version=z20f
    if [ "$version" = z24d ] || [ "$version" = z24p ]; then source_version=z23; fi
    cp -a "$base/var53c37$source_version-clean/"{hk,xnu27-cc-deps} "$work/"
    (cd "$base" && tar --exclude=xnu27-cc/BUILD -cf - xnu27-cc) | tar -xf - -C "$work"
fi
cd "$work"
test ! -e "$dest"
python3 -B "$repo/tools/$generator"
touch ".$version-applied"
export TOOLCHAIN=cctools XNU_CLANG_DIR=/usr/lib/llvm-21/bin THEOS="$base/theos"
export PATH="$XNU_CLANG_DIR:$PATH" DARWIN_SDK="$base/iPhoneOS27.2.sdk" XNU_SDK_VERSION=27.2
export XNU_SRC="$PWD/xnu27-cc" XNUDEPS="$PWD/xnu27-cc-deps"
log="$PWD/build-$(date +%Y%m%d-%H%M%S).log"
echo "$log"
cd hk
bash kernel/build.sh -j6 > "$log" 2>&1 || { grep -m12 'error:' "$log" || tail -30 "$log"; exit 1; }
image="$XNU_SRC/BUILD/obj/mach.development.bcm2837"
if [ "$version" = z21a ]; then grep -aqF 'manet-c30: CA21A k ' "$image"; fi
if [ "$version" = z23 ] || [ "$version" = z24d ] || [ "$version" = z24p ]; then grep -aqF 'manet-c30: CA23 k ' "$image"; fi
case "$version" in
    z22|z23|z24d|z24p) grep -aqF 'manet-c30: CA22 k ' "$image" ;;
    *) grep -aqF 'manet-c30: CA21 k ' "$image" ;;
esac
for key in 'manet-c30: D32 records=' 'manet-c30: D31 ' 'manet-c30: d30 mapped=' 'manet-z29: duplicate=' 'manet-c30: desktop28 ' 'manet-z27k: method=21' 'manet-z27k: method=6' 'manet-z20p: solids=' 'manet-z18k: copy=' 'manet-z15: ticket=' 'manet-z16k: armed' 'manet-z15b: gate'; do grep -aq "$key" "$image"; done
mkdir "$dest"
cp "$image" "$dest/"
if [ "$version" = z24p ]; then cp drivers/board/goodix.c "$dest/"; fi
for name in manet_a750.h manet_a750_map.h; do cp "drivers/board/$name" "$dest/"; done
sha256sum "$image" "$dest/mach.development.bcm2837"
