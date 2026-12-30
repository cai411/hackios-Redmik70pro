#!/bin/bash
set -euo pipefail
ulimit -c 0
cd "$(dirname "$0")/.."
out=$(mktemp -d "$HOME/manet-build/z3a-compare.XXXXXXXX")
echo "Host simulation: $out"
for version in z3 z3a; do
    d="$out/$version"
    mkdir "$d"
    cp tools/manet-var53c37z3-test.c "$d/test.c"
    if [[ $version == z3a ]]; then
        python3 -B tools/manet-var53c37z3a.py "$d"
        opts=(-DTEST_NEW)
    else
        cp tools/manet-var53c37z3-shadow.h "$d/"
        opts=()
    fi
    sed '/^int main(void)/,$d' "$d/test.c" > "$d/sweep.c"
    cat tools/manet-var53c37z3a-sweep.c >> "$d/sweep.c"
    for cc in gcc clang-21; do
        for test in test sweep; do
            "$cc" -std=c11 -Wall -Wextra -Werror -O2 -Itools "${opts[@]}" "$d/$test.c" -o "$d/$test"
            "$d/$test" > "$d/$cc-$test.log"
        done
        echo "$version $cc"
        tail -1 "$d/$cc-test.log"
        grep -e '^eligible=' "$d/$cc-sweep.log"
    done
    cmp "$d/gcc-sweep.log" "$d/clang-21-sweep.log"
    cmp "$d/gcc-test.log" "$d/clang-21-test.log"
done
