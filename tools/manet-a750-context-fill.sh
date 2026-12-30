#!/bin/bash
# Generate exactly the reviewed, linear 64x8 RGBA8 A2D command buffer.
set -euo pipefail
out=$(realpath "$1")
cd "$(dirname "$0")/.."
d=ref/SnapMetal-53445e2
test ! -e "$out/manet-a750-context-fill.h"
work=$(mktemp -d "$HOME/manet-build/var53-fill.XXXXXXXX")
g++ -std=c++20 -O2 -I"$d/include" -ffunction-sections -Wl,--gc-sections tools/manet-a750-context-fill.cpp "$d/src/a750_context.cpp" "$d/src/pm4_encoder.cpp" -o "$work/check"
"$work/check" >"$work/words"
echo "216f834fd622be3ee949e9ddfb6aeba272bd61540c9aa0c213ef07baf2123076  $work/words" | sha256sum -c -
python3 -B - "$work/words" "$out/manet-a750-context-fill.h" <<'PY'
import sys
from pathlib import Path
w=Path(sys.argv[1]).read_text().strip()
a=[int(x.strip(),0) for x in w.rstrip(',').split(',')]
assert len(a)==164 and a[1]==0x88000001
full=a
a=full[-49:]
assert len(a)==49 and a[27:29]==[0x61049400,0] and a[30]==4 and a[41]==0x7003f
assert a[42:44]==[0x702c0001,3] and a[-1]==0x70268000
assert a[20:24]==[0x39,0x80,0x39,0xff]
a=full
i=0
while i<len(a):
    x=a[i]
    assert x>>28 in (4,7)
    n=x&127 if x>>28==4 else x&32767
    assert (x&255 if x>>28==4 else x&65535).bit_count()%2
    assert ((x>>8)&0xfffff if x>>28==4 else (x>>16)&255).bit_count()%2
    i+=1+n
assert i==164
with open(sys.argv[2],'x') as out:out.write('static const uint32_t c53_fill_words[]={\n'+w+'\n};\n')
PY
