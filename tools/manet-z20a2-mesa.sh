#!/usr/bin/env bash
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
base="$HOME/manet-build"
cd "$base/z20a2"
export PATH="$base/z17/deps/usr/bin:/usr/lib/llvm-21/bin:$PATH"
export PYTHONPATH="$base/z17/deps/usr/lib/python3/dist-packages"
export LD_LIBRARY_PATH="$base/z17/deps/usr/lib/x86_64-linux-gnu"
test "$(git -C mesa write-tree)" = e9af1d92c323db2fc311f578d162b505e06137e3
export GIT_INDEX_FILE="$PWD/import.index"
git -C mesa read-tree e9af1d92c323db2fc311f578d162b505e06137e3
git -C mesa add -f src/freedreno/vulkan/manet-z17-kmd.h
test "$(git -C mesa write-tree)" = 82334461ff808780bddf0250bd28d6d032fe7fcc
git -C mesa diff --quiet
for cc in g++ clang++-21; do
    "$cc" -O1 -g -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined \
        -fno-omit-frame-pointer -Iabi -Imesa/src/freedreno/vulkan \
        "$repo/tools/manet-z20a2-host.cpp" -o "test-import-$cc"
    "./test-import-$cc"
done
python3 -Bu "$repo/tools/manet-z17-build.py"
python3 -B - "$repo" <<'PY'
import sys,runpy
from pathlib import Path
repo=Path(sys.argv[1])
sys.path.insert(0,str(repo/'tools'))
driver=runpy.run_path(str(repo/'tools/manet-z17-link.py'))['driver']
out=repo/'out/z20a2-parts'
out.mkdir(exist_ok=True)
driver.__globals__['out']=out
driver()
PY
