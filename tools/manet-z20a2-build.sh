#!/usr/bin/env bash
# One exact return deadline for both board checks and the RAM capture profile.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
base=$HOME/manet-build
cd "$base"
work="$base/var53c37z20a2-clean"
dest="$repo/dist/xnu27-var53c37z20a2"
test ! -e "$dest"
test -z "$(git -C xnu27-cc status --porcelain --untracked-files=no)"
echo "648922ac916951209bc595b3e581c97c36b4e02aa5d44b9a14428e9da51db822  var53c37z20-clean/xnu27-cc/BUILD/obj/mach.development.bcm2837" | sha256sum -c -
if [[ ! -e "$work" ]]; then
    mkdir "$work"
    cp -a var53c37z20-clean/hk "$work/"
    tar --exclude=xnu27-cc/BUILD -cf - xnu27-cc | tar -xf - -C "$work"
    mkdir "$work/xnu27-cc-deps"
    for name in stage1 MacOSX26.5.sdk; do ln -s "$base/xnu27-cc-deps/$name" "$work/xnu27-cc-deps/$name"; done
fi
cd "$work"
if [[ ! -e "$base/z20a2/mesa" ]]; then
    mkdir -p "$base/z20a2"
    cp -a "$base"/z18/{mesa,abi,unixnu} "$base/z20a2/"
fi
test "$(git -C "$base/z20a2/mesa" write-tree)" = e9af1d92c323db2fc311f578d162b505e06137e3
python3 -B "$repo/tools/manet-z20-import.py"
export TOOLCHAIN=cctools XNU_CLANG_DIR=/usr/lib/llvm-21/bin THEOS="$base/theos"
export PATH="$XNU_CLANG_DIR:$PATH" DARWIN_SDK="$base/iPhoneOS27.2.sdk" XNU_SDK_VERSION=27.2
export XNU_SRC="$PWD/xnu27-cc" XNUDEPS="$PWD/xnu27-cc-deps"
log="$PWD/build-$(date +%Y%m%d-%H%M%S).log"
echo "$log"
cd hk
bash kernel/build.sh -j6 > "$log" 2>&1 || { grep -m12 'error:' "$log" || tail -30 "$log"; exit 1; }
image="$XNU_SRC/BUILD/obj/mach.development.bcm2837"
for key in 'manet-z20k: import=' 'manet-z20: ready prime' 'manet-z18: blit=' 'manet-z18k: copy=' 'manet-z15: ticket=' 'manet-z16k: armed' 'manet-z15b: gate'; do grep -aq "$key" "$image"; done
mkdir "$dest"
cp "$image" "$dest/"
for name in manet_a750.h manet_a750_map.h; do cp "drivers/board/$name" "$dest/"; done
sha256sum "$image"
