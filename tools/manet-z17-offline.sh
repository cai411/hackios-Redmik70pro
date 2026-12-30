#!/usr/bin/env bash
# Run from the project in WSL. All sources and packages must already be local.
set -euo pipefail
repo=$(pwd)
src="$repo/out/z17"
work="$HOME/manet-build/z17"
mkdir -p "$work"/{deps,abi}
cd "$work"
while read -r tool path hash; do
    test -n "$hash"
    echo "$hash  packages/$tool.deb" | sha256sum -c -
    if [[ ! -e deps/.extracted ]]; then
        dpkg-deb -x "packages/$tool.deb" deps
    fi
done <"$src/packages.txt"
touch deps/.extracted
export PATH="$work/deps/usr/bin:$PATH"
export PYTHONPATH="$work/deps/usr/lib/python3/dist-packages"
export LD_LIBRARY_PATH="$work/deps/usr/lib/x86_64-linux-gnu"
echo "55633c52a04de97e7bb3eb2ab8f69a90ee8ce9d6122188c3b8afff4e6e6284d7  $src/unixnu.tar.gz" | sha256sum -c -
echo "44457ab703f3141ca699095f2f4e0c6e4259f86b005d2ade0b41b14b8e751b0f  $src/mesa-85fda3b.tar.gz" | sha256sum -c -
if [[ ! -e abi/NativeAdrenoABI.h ]]; then
    cp /mnt/d/ios/work/ref-adreno740/NativeAdrenoABI.h abi/
fi
if [[ ! -e mesa ]]; then
    mkdir mesa
    tar xzf "$src/mesa-85fda3b.tar.gz" --strip-components=1 --no-same-owner -C mesa
    git -C mesa init -q
    git -C mesa -c core.autocrlf=false add -f .
    test "$(git -C mesa write-tree)" = b72ff1eb2138026ed6aba524770899faabf7d7c8
    if [[ ! -e unixnu ]]; then cp -r "$src/unixnu" .; fi
    python3 -B - <<'PY'
import json,subprocess
from pathlib import Path
for patch in json.loads(Path('unixnu/scripts/data/adreno-compiler-inputs.json').read_text())['patches']:
    subprocess.run(['git','-C','mesa','apply','--whitespace=nowarn','../unixnu/'+patch],check=True)
PY
    git -C mesa add -A
    test "$(git -C mesa write-tree)" = 698fa9e3ea1c3b6e081d16dd4db9e4cc4d84dd71
fi
git -C mesa diff --quiet
python3 -B "$repo/tools/manet-z17-adapt.py"
python3 -Bu "$repo/tools/manet-z17-build.py"
python3 -Bu "$repo/tools/manet-z17-link.py"
for compiler in g++ clang++-21; do
    "$compiler" -std=c++17 -Iabi -I"$repo/tools" -O1 -g -Wall -Wextra -Werror \
        -fsanitize=address,undefined -fno-omit-frame-pointer "$repo/tools/manet-z17-host.cpp" -o "host-$compiler"
    "./host-$compiler"
done
cc -std=gnu11 -O2 -ffunction-sections -fdata-sections -Wl,--gc-sections \
   -Iios/src/freedreno/common -Imesa/src/freedreno/common -Imesa/include -Imesa/src -Iios/src \
   -DHAVE_ENDIAN_H -DHAVE_STRUCT_TIMESPEC -DHAVE_PTHREAD -DHAVE_SYS_TYPES_H \
   "$src/check_device.c" mesa/src/freedreno/common/freedreno_dev_info.c -o fd-check
./fd-check
if [[ ! -e symbols.z17.rsrc ]]; then
    python3 -Bu "$repo/tools/manet-z17-repack.py"
fi
echo "613d431a308126a297fe5fa8799775d06fab8866cd74d27ebe2d2ef8062c2a12  symbols.z17.rsrc" | sha256sum -c -
if [[ ! -e "$src/symbols.z17.rsrc" ]]; then cp symbols.z17.rsrc "$src/"; fi
cmp symbols.z17.rsrc "$src/symbols.z17.rsrc"
