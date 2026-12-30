#!/usr/bin/env bash
# Prepare only the upstream bridge inputs on WSL. No Cargo or device access.
set -euo pipefail
repo=$(pwd)
src="$repo/out/z18-inputs"
root="$HOME/manet-build/z18/bridge-inputs"
mkdir -p "$root"/{bin,drivers}
test "$(sha256sum "$repo/out/z17/unixnu.tar.gz" | cut -d ' ' -f 1)" = 55633c52a04de97e7bb3eb2ab8f69a90ee8ce9d6122188c3b8afff4e6e6284d7
cd "$root"
prefix=UniXNU-988d8affbe863b62a4101cef5164b8acfd1e555e
if [[ ! -d scripts ]]; then
    tar -xzf "$repo/out/z17/unixnu.tar.gz" --strip-components=1 --no-same-owner \
        "$prefix/scripts/build-adreno-metal-bridge.py" \
        "$prefix/scripts/check-metal-runtime-interface.py" \
        "$prefix/scripts/data/gpu-metal-vulkan-inputs.json"
fi
checkout_pin() {
    local name=$1 dst=$2 rev=$3
    if [[ ! -e "$dst" ]]; then
        mkdir "$dst"
        cp -R "$src/$name.git" "$dst/.git"
        git --git-dir="$dst/.git" config core.bare false
        git -C "$dst" checkout -q --detach "$rev"
    fi
    test "$(git -C "$dst" rev-parse HEAD)" = "$rev"
}
checkout_pin AdrenoMetal drivers/AdrenoMetal a28c12ee2abee7ad6297c43f54a2629a6c3c33d1
checkout_pin metal2vulkan metal2vulkan 87a869f7fc4b73265d4812c40d8cccb6a83c7b17
test -z "$(git -C drivers/AdrenoMetal status --porcelain)"
if [[ ! -e bin/llvm-as ]]; then ln -s "$(command -v llvm-as-21)" bin/llvm-as; fi
export PATH="$root/bin:$PATH"
python3 -B scripts/build-adreno-metal-bridge.py --target ios27 --source "$root/metal2vulkan" --manifest-only
export GIT_INDEX_FILE="$root/build/verify-index"
git -C metal2vulkan read-tree HEAD
git -C metal2vulkan add -A
tree=$(git -C metal2vulkan write-tree)
test "$tree" = 8b79a1cb2da721f7fd7a99fab97fd1e67d1c8b0f
echo "verified bridge tree $tree"
sha256sum build/adreno-metal-bridge/{*.air,Cargo.toml}
dst="$repo/out/z18-inputs/fixtures"
mkdir -p "$dst"
for file in build/adreno-metal-bridge/{*.air,Cargo.toml}; do
    test -e "$dst/${file##*/}" || cp -n "$file" "$dst/"
    cmp "$file" "$dst/${file##*/}"
done
