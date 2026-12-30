#!/bin/bash
# Independent output. Never rebuild in hk/ or a previously booted work tree.
set -euo pipefail
ulimit -c 0
export PYTHONDONTWRITEBYTECODE=1
root=$(cd "$(dirname "$0")/.." && pwd)
cd "$root"
dest="$root/dist/startup-ram1"
b="$root/hk/arch/arm64/boot"
m="$b/manet-startup"
work=$(mktemp -d "$HOME/manet-build/startup-ram1.XXXXXXXX")
echo "Staging: $work"
out="$work/package"
mkdir "$out"
exec > >(tee "$work/build.log") 2>&1
python3 hk/tools/gen_headers.py --out "$work"
python3 "$b/mkidentity.py" ios27/DeviceTree.bin > "$work/identity.h"
grep -q 'IDENTITY_PLATFORM_NAME "t8030"' "$work/identity.h"
grep -q 'platform_manet =' "$work/platforms.h"
grep -q '0xC7800000, 0x04000000' uefi-manet/Platforms/Xiaomi/manetPkg/Library/MemoryMapLib/MemoryMapLib.c
for cc in gcc clang-21; do
    host=(-std=c11 -O2 -Wall -Wextra -Werror -I"$work")
    "$cc" "${host[@]}" "$m/tests.c" "$m/startup.c" -o "$work/$cc-unit"
    "$work/$cc-unit"
    "$cc" "${host[@]}" -Wno-unused-function "$m/integration_test.c" "$m/startup.c" -o "$work/$cc-menu"
    "$work/$cc-menu" dist/payload-cpu0x4-var53c37z2b-auto.bin tmp/var53c37z2b/system.apfs \
        dist/payload-cpu0x4-var53c37z3-auto.bin tmp/var53c37z3/system.apfs "$work/$cc.bgrx"
    if [[ -f dist/payload-cpu0x4-var53c37z3a-auto.bin ]]; then
        "$work/$cc-menu" dist/payload-cpu0x4-var53c37z3a-auto.bin tmp/var53c37z3/system.apfs \
            dist/payload-cpu0x4-var53c37z2b-auto.bin tmp/var53c37z2b/system.apfs
    fi
done
cmp "$work/gcc.bgrx" "$work/clang-21.bgrx"
# The same current board generator, identity, ABI, PE base and no-CRT link as boot/build.sh.
flags=(--target=aarch64-unknown-windows -ffreestanding -fno-builtin -fno-stack-protector
    -fshort-wchar -mgeneral-regs-only -O1 -Wall -Wextra -Wno-unused-parameter -Werror
    -I"$work" -DPAYLOAD_BASE=0xC7800000ULL)
link=(/subsystem:efi_application /entry:efi_main /nodefaultlib /base:0xA1000000 /Brepro)
clang-21 "${flags[@]}" -c "$b/loader.c" -o "$work/control.obj"
lld-link-21 "${link[@]}" /out:"$work/control.efi" "$work/control.obj"
sha256sum "$work/control.efi"
flags+=(-DMANET_STARTUP=1)
clang-21 "${flags[@]}" -E -P "$b/loader.c" > "$work/loader.i"
if grep -nE -- '->(write_blocks|flush_blocks|set_variable)\(|set_watchdog_timer\(0,|dsu_write\(' "$work/loader.i"; then
    echo 'unexpected storage or watchdog path' >&2; exit 1
fi
clang-21 "${flags[@]}" -c "$b/loader.c" -o "$work/loader.obj"
clang-21 "${flags[@]}" -c "$m/startup.c" -o "$work/startup.obj"
lld-link-21 "${link[@]}" /out:"$out/loader.efi" "$work/loader.obj" "$work/startup.obj"
file "$out/loader.efi"
python3 "$b/mkpayload.py" -o "$work/startup.xnup" "loader.efi=$out/loader.efi" --usb
python3 "$b/mkboot.py" --board manet -p "$work/startup.xnup" -o "$out/resident-manet-startup-ram1.img"
python3 tools/manet_startup_image.py --record "$out"
cp "$m/FONT-LICENSE.txt" "$out/"
bash tools/manet-startup-preview.sh "$out"
# Reproducibility check on subsequent builds. A previous image is never replaced.
if [[ -e $dest ]]; then
    for f in "$out/"*; do cmp "$f" "$dest/${f##*/}"; done
    echo "Existing package matches byte for byte"
else
    mkdir "$dest"
    cp "$out/"* "$dest/"
fi
python3 tools/manet_startup_image.py >/dev/null
echo "Ready: $dest"
