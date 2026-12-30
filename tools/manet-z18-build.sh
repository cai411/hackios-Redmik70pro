#!/usr/bin/env bash
# Run from the project root in WSL, with the pinned z17 inputs still present.
set -euo pipefail
repo=$PWD
base=$HOME/manet-build
cd "$base"
test -z "$(git -C xnu27-cc status --porcelain --untracked-files=no)"
cmp var53c37z16e-clean/xnu27-cc/BUILD/obj/mach.development.bcm2837 "$repo/dist/xnu27-var53c37z16e/mach.development.bcm2837"
if [[ ! -e var53c37z18-clean ]]; then
    mkdir var53c37z18-clean
    cp -a var53c37z16e-clean/hk var53c37z18-clean/
    tar --exclude=xnu27-cc/BUILD -cf - xnu27-cc | tar -xf - -C var53c37z18-clean
    mkdir var53c37z18-clean/xnu27-cc-deps
    for name in stage1 MacOSX26.5.sdk; do
        ln -s "$base/xnu27-cc-deps/$name" "var53c37z18-clean/xnu27-cc-deps/$name"
    done
fi
if [[ ! -e z18/mesa ]]; then
    mkdir -p z18
    cp -a z17/{mesa,abi,unixnu} z18/
    test "$(git -C z18/mesa write-tree)" = 4795507c4e120e6d27a8ccda17e8f64608575fcc
fi
if [[ ! -e "$repo/dist/xnu27-var53c37z18" ]]; then
cd ~/manet-build/var53c37z18-clean
python3 -B "$repo/tools/manet-z18-board.py"
base=$HOME/manet-build
export TOOLCHAIN=cctools XNU_CLANG_DIR=/usr/lib/llvm-21/bin THEOS="$base/theos"
export PATH="$XNU_CLANG_DIR:$PATH" DARWIN_SDK="$base/iPhoneOS27.2.sdk" XNU_SDK_VERSION=27.2
export XNU_SRC="$PWD/xnu27-cc" XNUDEPS="$PWD/xnu27-cc-deps"
log="$PWD/build-$(date +%Y%m%d-%H%M%S).log"
echo "$log"
cd hk
bash kernel/build.sh -j6 > "$log" 2>&1 || { grep -m12 'error:' "$log" || tail -30 "$log"; exit 1; }
image="$XNU_SRC/BUILD/obj/mach.development.bcm2837"
for key in 'manet-z18: blit=' 'manet-z18k: copy=' 'manet-z15: ticket=' 'manet-z16k: armed' 'manet-z15b: gate'; do grep -aq "$key" "$image"; done
dest="$repo/dist/xnu27-var53c37z18"
mkdir "$dest"
cp "$image" "$dest/"
sha256sum "$image"
fi
echo "2b8ea39de39482f0a708df1ec10d1cb165f1e2659e5fcc3c8a7b7cf31f21336e  $repo/dist/xnu27-var53c37z18/mach.development.bcm2837" | sha256sum -c -
cd "$base/z18"
export PATH="$base/z17/deps/usr/bin:/usr/lib/llvm-21/bin:$PATH"
export PYTHONPATH="$base/z17/deps/usr/lib/python3/dist-packages"
export LD_LIBRARY_PATH="$base/z17/deps/usr/lib/x86_64-linux-gnu"
python3 -B "$repo/tools/manet-z18-mesa.py"
test "$(git -C mesa write-tree)" = e9af1d92c323db2fc311f578d162b505e06137e3
git -C mesa diff --quiet
python3 -Bu "$repo/tools/manet-z17-build.py"
python3 -B "$repo/tools/manet-z18-link.py"
python3 -B "$repo/tools/manet-z18-host.py"
