#!/usr/bin/env bash
# onboard-manet.sh — 把 manet (Redmi K70 Pro / SM8650) 板级包投放到 Mu-Silicium 仓库
# 用法: bash onboard-manet.sh /path/to/Mu-Silicium
set -euo pipefail

REPO=${1:-}
if [ -z "$REPO" ]; then
  echo "usage: bash onboard-manet.sh /path/to/Mu-Silicium" >&2
  exit 1
fi
REPO=$(cd "$REPO" && pwd)
SRC=$(cd "$(dirname "$0")" && pwd)/uefi-manet

[ -f "$REPO/build_uefi.py" ]            || { echo "ERROR: $REPO 不是 Mu-Silicium 仓库（缺 build_uefi.py）" >&2; exit 1; }
[ -d "$SRC/Platforms/Xiaomi/manetPkg" ] || { echo "ERROR: 缺 $SRC/Platforms/Xiaomi/manetPkg" >&2; exit 1; }

echo "==> 1/6 安装板级包 Platforms/Xiaomi/manetPkg"
mkdir -p "$REPO/Platforms/Xiaomi"
rm -rf "$REPO/Platforms/Xiaomi/manetPkg"
cp -a "$SRC/Platforms/Xiaomi/manetPkg" "$REPO/Platforms/Xiaomi/"

echo "==> 2/6 安装 Resources/Configs/manet.toml"
mkdir -p "$REPO/Resources/Configs"
cp -a "$SRC/Resources/Configs/manet.toml" "$REPO/Resources/Configs/"

echo "==> 3/6 安装 Resources/DTBs/manet.dtb"
mkdir -p "$REPO/Resources/DTBs"
cp -a "$SRC/Resources/DTBs/manet.dtb" "$REPO/Resources/DTBs/"

echo "==> 4/6 安装 Binaries/manet（102 个 PE32 + 65 面板 XML + 8 个 raw）"
mkdir -p "$REPO/Binaries"
rm -rf "$REPO/Binaries/manet"
cp -a "$SRC/Binaries/manet" "$REPO/Binaries/"

echo "==> 5/6 校验关键文件"
fail=0
chk() { if [ -e "$1" ]; then printf '  OK   %s\n' "$1"; else printf '  FAIL %s\n' "$1"; fail=1; fi; }
chk "$REPO/Platforms/Xiaomi/manetPkg/DeviceBuild.py"
chk "$REPO/Platforms/Xiaomi/manetPkg/manet.dsc"
chk "$REPO/Platforms/Xiaomi/manetPkg/manet.fdf"
chk "$REPO/Platforms/Xiaomi/manetPkg/manet.dec"
chk "$REPO/Platforms/Xiaomi/manetPkg/Include/DXE.inc"
chk "$REPO/Platforms/Xiaomi/manetPkg/Include/RAW.inc"
chk "$REPO/Platforms/Xiaomi/manetPkg/Include/APRIORI.inc"
chk "$REPO/Platforms/Xiaomi/manetPkg/Library/MemoryMapLib/MemoryMapLib.cpp"
chk "$REPO/Resources/Configs/manet.toml"
chk "$REPO/Resources/DTBs/manet.dtb"
chk "$REPO/Binaries/manet/RawFiles"

echo "==> 6/6 统计"
printf '  DXE.inc  INF 行数 : %s\n' "$(grep -cE '^[[:space:]]*INF ' "$REPO/Platforms/Xiaomi/manetPkg/Include/DXE.inc" || true)"
printf '  DXE.inc  MISSING  : %s\n' "$(grep -c MISSING "$REPO/Platforms/Xiaomi/manetPkg/Include/DXE.inc" || true)"
printf '  RAW.inc  条目数   : %s\n' "$(grep -cE '^[[:space:]]*FILE FREEFORM' "$REPO/Platforms/Xiaomi/manetPkg/Include/RAW.inc" || true)"
printf '  Binaries .efi 数  : %s\n' "$(find "$REPO/Binaries/manet" -name '*.efi' | wc -l)"
printf '  Binaries .inf 数  : %s\n' "$(find "$REPO/Binaries/manet" -name '*.inf' | wc -l)"

[ "$fail" -eq 0 ] || { echo "校验未通过，见上面 FAIL 行" >&2; exit 1; }
cat <<'EOF'

板级包就位。下一步（在同一个 shell 里）：

  export CLANGPDB_AARCH64_PREFIX=aarch64-linux-gnu-
  cd <repo>
  ./build_uefi.py -d manet -r DEBUG -c -m 0

产物：./Mu-manet-0.img（Android boot image，可直接 fastboot boot）
      ./Mu-manet-0.bin（BootShim + SILICIUM_UEFI.fd 裸 payload）
EOF
