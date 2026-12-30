#!/usr/bin/env bash
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
base=$HOME/manet-build
work=$base/var53c37z72-clean
dest=$repo/dist/xnu27-var53c37z72
test ! -e "$dest"
if [ ! -e "$work" ]; then
    mkdir "$work"
    cp -a "$base/var53c37z71-clean/"{hk,xnu27-cc-deps} "$work/"
    (cd "$base" && tar --exclude=xnu27-cc/BUILD -cf - xnu27-cc) | tar -xf - -C "$work"
fi
cd "$work"
python3 -B "$repo/tools/manet-z72-worker.py"
touch .z72-applied
export TOOLCHAIN=cctools XNU_CLANG_DIR=/usr/lib/llvm-21/bin THEOS="$base/theos"
export PATH="$XNU_CLANG_DIR:$PATH" DARWIN_SDK="$base/iPhoneOS27.2.sdk" XNU_SDK_VERSION=27.2
export XNU_SRC="$PWD/xnu27-cc" XNUDEPS="$PWD/xnu27-cc-deps"
log="$PWD/build-$(date +%Y%m%d-%H%M%S).log"
echo "$log"
cd hk
bash kernel/build.sh -j6 > "$log" 2>&1 || { grep -m12 'error:' "$log" || tail -30 "$log"; exit 1; }
image="$XNU_SRC/BUILD/obj/mach.development.bcm2837"
for key in 'manet-z72: desktop prefix before z11' 'manet-z71: pressure' 'manet-z70: upper-right' 'manet-z69: texture seq=' 'manet-c30: CA23 k ' 'manet-c30: CA22 k ' 'manet-c30: D32 records=' 'manet-c30: D31 ' 'manet-c30: d30 mapped=' 'manet-z29: duplicate=' 'manet-c30: desktop28 ' 'manet-z27k: method=21' 'manet-z27k: method=6' 'manet-z20p: solids=' 'manet-z18k: copy=' 'manet-z15: ticket=' 'manet-z16k: armed' 'manet-z15b: gate'; do
    grep -aqF "$key" "$image" || { echo "missing $key"; exit 1; }
done
mkdir "$dest"
cp "$image" "$dest/"
cp drivers/board/{goodix.c,manet_a750.h,manet_a750_map.h} "$dest/"
sha256sum "$image" "$dest/mach.development.bcm2837"
