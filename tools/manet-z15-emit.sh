#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
nm=ref/NativeMetal-z6
pm=$nm/cpp/pm4-a740
dir=out/z15-parts
mkdir "$dir"
echo '7338e57ac31abC875b9b225e87e19c850dcb5ca758f966cee1d34becab813f47  tools/manet-z14-emit.cpp' | sha256sum -c
sed 's/rt.clear_value\[2\]/rt.clear_value[0]/' tools/manet-z14-emit.cpp > "$dir/red-clear.cpp"
for cc in clang++-21 g++; do
    "$cc" -std=c++20 -O1 -I"$nm/schema/include" -I"$pm/include" -I"$pm/third_party/mesa-registers/generated" \
        "$dir/red-clear.cpp" "$pm"/src/*.cpp -o "$dir/emit-$cc"
    "$dir/emit-$cc" > "$dir/$cc.words"
done
cmp "$dir/clang++-21.words" "$dir/g++.words"
wc -l "$dir/g++.words"
