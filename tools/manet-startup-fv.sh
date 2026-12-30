#!/bin/bash
# Only produce a new host file. The existing loader, shim and FD remain untouched.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
trace=()
pack=()
case "${1:-}" in
    "") ;;
    --keys) trace=(-DMANET_KEY_TRACE=1); pack=(--keys) ;;
    --keys896) trace=(-DMANET_KEY_TRACE=1 -DMANET_KEY_896=1); pack=(--keys896) ;;
    *) echo "usage: $0 [--keys|--keys896]" >&2; exit 2 ;;
esac
cd "$(dirname "$0")/.."
b="$PWD/hk/arch/arm64/boot"
work=$(mktemp -d "$HOME/manet-build/startup-ram2.XXXXXXXX")
echo "$work"
python3 hk/tools/gen_headers.py --out "$work"
python3 "$b/mkidentity.py" ios27/DeviceTree.bin > "$work/identity.h"
m="$b/manet-startup"
for cc in gcc clang-21; do
    "$cc" -std=c11 -O2 -Wall -Wextra -Werror -Wno-unused-function -I"$work" -DMANET_STARTUP_FV=1 "${trace[@]}" \
        "$m/integration_test.c" "$m/startup.c" -o "$work/$cc-menu"
    "$work/$cc-menu" dist/payload-cpu0x4-var53c37z2b-auto.bin tmp/var53c37z2b/system.apfs \
        dist/payload-cpu0x4-var53c37z3a-auto.bin tmp/var53c37z3/system.apfs "$work/$cc.bgrx"
done
cmp "$work/gcc.bgrx" "$work/clang-21.bgrx"
for suffix in '' .android .fastboot; do
    cmp "$work/gcc.bgrx$suffix" "$work/clang-21.bgrx$suffix"
    head -c 9388800 "$work/gcc.bgrx$suffix" | sha256sum
done
sha256sum "$work/gcc.bgrx"
flags=(--target=aarch64-unknown-windows -ffreestanding -fno-builtin -fno-stack-protector
       -fshort-wchar -mgeneral-regs-only -O1 -Wall -Wextra -Wno-unused-parameter -Werror "${trace[@]}"
       -I"$work" -DPAYLOAD_BASE=0xC7800000ULL -DMANET_STARTUP=1 -DMANET_STARTUP_FV=1)
clang-21 "${flags[@]}" -E -P "$b/loader.c" > "$work/loader.i"
if grep -nE -- '->(write_blocks|flush_blocks|set_variable)\(|set_watchdog_timer\(0,|dsu_write\(' "$work/loader.i"; then
    exit 1
fi
clang-21 "${flags[@]}" -c "$b/loader.c" -o "$work/loader.obj"
clang-21 "${flags[@]}" -c "$b/manet-startup/startup.c" -o "$work/startup.obj"
lld-link-21 /subsystem:efi_boot_service_driver /entry:efi_main /nodefaultlib /base:0xA1000000 /Brepro \
    /out:"$work/ManetStartup.efi" "$work/loader.obj" "$work/startup.obj"
python3 tools/manet_startup_fv.py "${pack[@]}" --build "$work/ManetStartup.efi"
