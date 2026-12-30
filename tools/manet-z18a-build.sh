#!/usr/bin/env bash
# One exact return deadline for both board checks and the RAM capture profile.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
base=$HOME/manet-build
cd "$base"
work="$base/var53c37z18a-clean"
dest="$repo/dist/xnu27-var53c37z18a"
test ! -e "$dest"
test -z "$(git -C xnu27-cc status --porcelain --untracked-files=no)"
echo "2b8ea39de39482f0a708df1ec10d1cb165f1e2659e5fcc3c8a7b7cf31f21336e  var53c37z18-clean/xnu27-cc/BUILD/obj/mach.development.bcm2837" | sha256sum -c -
if [[ ! -e "$work" ]]; then
    mkdir "$work"
    cp -a var53c37z18-clean/hk "$work/"
    tar --exclude=xnu27-cc/BUILD -cf - xnu27-cc | tar -xf - -C "$work"
    mkdir "$work/xnu27-cc-deps"
    for name in stage1 MacOSX26.5.sdk; do ln -s "$base/xnu27-cc-deps/$name" "$work/xnu27-cc-deps/$name"; done
fi
cd "$work"
python3 -B - <<'PY'
from pathlib import Path
import hashlib
for name in ('manet_a750.h','manet_a750_map.h'):
    p=Path('hk/drivers/board')/name
    old=(Path('../var53c37z18-clean')/p).read_bytes()
    if old.count(b'seconds != 285')!=1 or old.count(b'"loader_return_after"')!=1:raise ValueError(name)
    new=old.replace(b'seconds != 285',b'seconds != 345')
    if p.read_bytes() not in (new,old):raise ValueError(name)
    p.write_bytes(new)
    print(name,345,hashlib.sha256(new).hexdigest())
PY
export TOOLCHAIN=cctools XNU_CLANG_DIR=/usr/lib/llvm-21/bin THEOS="$base/theos"
export PATH="$XNU_CLANG_DIR:$PATH" DARWIN_SDK="$base/iPhoneOS27.2.sdk" XNU_SDK_VERSION=27.2
export XNU_SRC="$PWD/xnu27-cc" XNUDEPS="$PWD/xnu27-cc-deps"
log="$PWD/build-$(date +%Y%m%d-%H%M%S).log"
echo "$log"
cd hk
bash kernel/build.sh -j6 > "$log" 2>&1 || { grep -m12 'error:' "$log" || tail -30 "$log"; exit 1; }
image="$XNU_SRC/BUILD/obj/mach.development.bcm2837"
for key in 'manet-z18: blit=' 'manet-z18k: copy=' 'manet-z15: ticket=' 'manet-z16k: armed' 'manet-z15b: gate'; do grep -aq "$key" "$image"; done
mkdir "$dest"
cp "$image" "$dest/"
for name in manet_a750.h manet_a750_map.h; do cp "drivers/board/$name" "$dest/"; done
sha256sum "$image"
