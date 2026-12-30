#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
nm=ref/NativeMetal-z6
pm=$nm/cpp/pm4-a740
dir=out/z14-parts
mkdir -p "$dir"
for cc in clang++-21 g++; do
    "$cc" -std=c++20 -O1 -I"$nm/schema/include" -I"$pm/include" -I"$pm/third_party/mesa-registers/generated" \
        tools/manet-z14-emit.cpp "$pm"/src/*.cpp -o "$dir/emit-$cc"
    "$dir/emit-$cc" > "$dir/$cc.words"
done
cmp "$dir/clang++-21.words" "$dir/g++.words"
wc -l "$dir/g++.words"
