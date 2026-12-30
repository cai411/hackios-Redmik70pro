#!/usr/bin/env bash
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
base=$HOME/manet-build
work=$base/var53c37z20f-clean
dest=$repo/dist/xnu27-var53c37z20f
if [ ! -e "$work" ]; then
    mkdir "$work"
    cp -a "$base/var53c37z20c-clean/"{hk,xnu27-cc-deps} "$work/"
    (cd "$base" && tar --exclude=xnu27-cc/BUILD -cf - xnu27-cc) | tar -xf - -C "$work"
fi
cd "$work"
if [ ! -f .z20f-applied ]; then
echo "06d279faded594c998f65a2c2fffaa9892b436e56ff5ddbe5734e0841fe48903  hk/drivers/board/manet-var53c1-ring.h" | sha256sum -c -
fi
test ! -e "$dest"
python3 -B "$repo/tools/manet-z20f-board.py"
touch .z20f-applied
export TOOLCHAIN=cctools XNU_CLANG_DIR=/usr/lib/llvm-21/bin THEOS="$base/theos"
export PATH="$XNU_CLANG_DIR:$PATH" DARWIN_SDK="$base/iPhoneOS27.2.sdk" XNU_SDK_VERSION=27.2
export XNU_SRC="$PWD/xnu27-cc" XNUDEPS="$PWD/xnu27-cc-deps"
log="$PWD/build-$(date +%Y%m%d-%H%M%S).log"
echo "$log"
cd hk
bash kernel/build.sh -j6 > "$log" 2>&1 || { grep -m12 'error:' "$log" || tail -30 "$log"; exit 1; }
image="$XNU_SRC/BUILD/obj/mach.development.bcm2837"
for key in 'manet-c30: D32 records=' 'manet-c30: D31 ' 'manet-c30: d30 mapped=' 'manet-z29: duplicate=' 'manet-c30: desktop28 ' 'manet-z27k: method=21' 'manet-z27k: method=6' 'manet-z20p: solids=' 'manet-z18k: copy=' 'manet-z15: ticket=' 'manet-z16k: armed' 'manet-z15b: gate'; do grep -aq "$key" "$image"; done
mkdir "$dest"
cp "$image" "$dest/"
for name in manet_a750.h manet_a750_map.h; do cp "drivers/board/$name" "$dest/"; done
sha256sum "$image" "$dest/mach.development.bcm2837"
