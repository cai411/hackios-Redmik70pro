#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
base="$HOME/manet-build"
work="$base/var53c37z16b-clean"
dest="$root/dist/xnu27-var53c37z16b"
cd "$base"
test ! -e "$dest"
cmp var53c37z16-clean/xnu27-cc/BUILD/obj/mach.development.bcm2837 "$root/dist/xnu27-var53c37z16/mach.development.bcm2837"
test -z "$(git -C xnu27-cc status --porcelain --untracked-files=no)"
mkdir "$work"
cp -a var53c37z16-clean/hk "$work/"
tar --exclude=xnu27-cc/BUILD -cf - xnu27-cc | tar -xf - -C "$work"
cd "$work"
mkdir xnu27-cc-deps
for name in stage1 MacOSX26.5.sdk; do ln -s "$base/xnu27-cc-deps/$name" "xnu27-cc-deps/$name"; done
python3 -B "$root/tools/manet-var53c37z16b-board.py" hk/drivers/board
export TOOLCHAIN=cctools XNU_CLANG_DIR=/usr/lib/llvm-21/bin THEOS="$base/theos"
export PATH="$XNU_CLANG_DIR:$PATH" DARWIN_SDK="$base/iPhoneOS27.2.sdk" XNU_SDK_VERSION=27.2
export XNU_SRC="$work/xnu27-cc" XNUDEPS="$work/xnu27-cc-deps"
cd hk
bash kernel/build.sh -j6 > "$work/build.log" 2>&1 || { tail -30 "$work/build.log"; exit 1; }
image="$XNU_SRC/BUILD/obj/mach.development.bcm2837"
for key in 'manet-z16b: rows=' 'manet-c30: profB' 'manet-z16k: armed' 'manet-z15b: gate'; do grep -aq "$key" "$image"; done
mkdir "$dest"
cp "$image" "$dest/"
sha256sum "$image"
