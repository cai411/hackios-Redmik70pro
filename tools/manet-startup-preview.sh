#!/bin/bash
# Standalone offline preview using the same rasterizer and glyph atlas as the loader.
set -euo pipefail
cd "$(dirname "$0")/.."
m=hk/arch/arm64/boot/manet-startup
out=${1:-dist/startup-ram1}
work=$(mktemp -d "$HOME/manet-build/menu-preview.XXXXXX")
clang-21 -target wasm32-unknown-unknown -Wall -Wextra -Werror -Oz -ffreestanding -nostdlib \
    -Wl,--no-entry -Wl,--export-memory -Wl,--export=preview_open -Wl,--export=preview_selection \
    -Wl,--export=preview_step "$m/startup.c" "$m/preview.c" -o "$work/startup.wasm"
python3 -B - "$m" "$out" "$work" <<'PY'
import base64,sys
from pathlib import Path
m,out,work=map(Path,sys.argv[1:])
html=(m/'preview.template').read_text()
assert html.count('WASM_DATA')==1
html=html.replace('WASM_DATA',base64.b64encode((work/'startup.wasm').read_bytes()).decode())
dest=out/'startup.html'
if dest.exists():
    if dest.read_text()!=html:raise FileExistsError(dest)
else:
    with dest.open('x') as f:f.write(html)
print(dest)
PY
