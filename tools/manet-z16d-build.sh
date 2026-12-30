#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
base="$HOME/manet-build"
work="$base/var53c37z16d-clean"
dest="$root/dist/xnu27-var53c37z16d"
cd "$base"
test ! -e "$dest"
cmp var53c37z16b-clean/xnu27-cc/BUILD/obj/mach.development.bcm2837 "$root/dist/xnu27-var53c37z16b/mach.development.bcm2837"
test -z "$(git -C xnu27-cc status --porcelain --untracked-files=no)"
log="$work/build.log"
if [ "${1:-}" = --resume ]; then
cd "$work"
test -e hk/kernel/patches/0011-manet-wake.patch
log="$work/build-$(date +%Y%m%d-%H%M%S).log"
else
mkdir "$work"
cp -a var53c37z16b-clean/hk "$work/"
tar --exclude=xnu27-cc/BUILD -cf - xnu27-cc | tar -xf - -C "$work"
cd "$work"
mkdir xnu27-cc-deps
for name in stage1 MacOSX26.5.sdk; do ln -s "$base/xnu27-cc-deps/$name" "xnu27-cc-deps/$name"; done
python3 -B "$root/tools/manet-var53c37z16d-board.py" hk/drivers/board
python3 -B "$root/tools/manet-z16d-wake.py"
fi
test ! -e "$log"
echo "z16d kernel log $log"
export TOOLCHAIN=cctools XNU_CLANG_DIR=/usr/lib/llvm-21/bin THEOS="$base/theos"
export PATH="$XNU_CLANG_DIR:$PATH" DARWIN_SDK="$base/iPhoneOS27.2.sdk" XNU_SDK_VERSION=27.2
export XNU_SRC="$work/xnu27-cc" XNUDEPS="$work/xnu27-cc-deps"
cd hk
bash kernel/build.sh -j6 > "$log" 2>&1 || { grep -m12 'error:' "$log" || tail -30 "$log"; exit 1; }
image="$XNU_SRC/BUILD/obj/mach.development.bcm2837"
for key in 'manet-z16b: rows=' 'manet-c30: profB' 'manet-z16k: armed' 'manet-z15b: gate'; do grep -aq "$key" "$image"; done
mkdir "$dest"
cp "$image" "$dest/"
sha256sum "$image"
