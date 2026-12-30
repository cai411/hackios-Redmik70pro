#!/usr/bin/env bash
# 02-extract-clocks.sh — 从 Xiaomi 官方内核源码 (bsp-manet-u-oss) 抽 SM8650 显示时钟偏移
#
# 产出 (默认 ./clocks/):
#   clocks.env        三个十六进制值 + 命中行号，便于回贴
#   soc-clocks.dtsi   可直接粘进 manet 的 soc.dtsi 的 clocks { } 节点
#
# 用法:
#   bash 02-extract-clocks.sh                    # 首次会 sparse clone（只拉 drivers/clk/qcom）
#   BRANCH=bsp-manet-u-oss SRC=xiaomi-manet bash 02-extract-clocks.sh
#
# 依赖: git（Git Bash / WSL / Linux 均可）

set -uo pipefail

BRANCH="${BRANCH:-bsp-manet-u-oss}"
REPO="${REPO:-https://github.com/MiCode/Xiaomi_Kernel_OpenSource.git}"
SRC="${SRC:-xiaomi-manet}"
OUT="${OUT:-clocks}"

die() { printf '\033[31m[x]\033[0m %s\n' "$*" >&2; exit 1; }
say() { printf '\033[36m[*]\033[0m %s\n' "$*"; }
ok()  { printf '\033[32m[+]\033[0m %s\n' "$*"; }

command -v git >/dev/null || die "缺 git"

# ---------- 1. 稀疏克隆 ----------
if [ ! -d "$SRC/.git" ]; then
  say "clone $BRANCH (blobless + sparse, 只落地 drivers/clk/qcom)"
  git clone --depth=1 --filter=blob:none --sparse -b "$BRANCH" "$REPO" "$SRC" \
    || die "clone 失败：网络或分支名不对（确认 $BRANCH 存在）"
fi
git -C "$SRC" sparse-checkout set drivers/clk/qcom include/dt-bindings/clock 2>/dev/null \
  || git -C "$SRC" sparse-checkout set drivers/clk/qcom

GCDIR="$SRC/drivers/clk/qcom"
[ -d "$GCDIR" ] || die "没拿到 $GCDIR"

say "clk 目录里和本平台相关的驱动（SM8650 在小米树里代号 pineapple）："
ls "$GCDIR" | grep -iE 'pineapple|lanai|8650' | sed 's/^/    /'

GCC=$(ls "$GCDIR"/gcc-pineapple.c 2>/dev/null | head -1)
DISPCC=$(ls "$GCDIR"/dispcc-pineapple.c 2>/dev/null | head -1)
[ -n "$GCC" ]    || GCC=$(ls "$GCDIR"/gcc-lanai.c 2>/dev/null | head -1)
[ -n "$DISPCC" ] || DISPCC=$(ls "$GCDIR"/dispcc-lanai.c 2>/dev/null | head -1)
[ -n "$GCC" ]    || GCC=$(ls "$GCDIR"/gcc-*8650*.c 2>/dev/null | head -1)
[ -n "$DISPCC" ] || DISPCC=$(ls "$GCDIR"/dispcc-*8650*.c 2>/dev/null | head -1)
[ -n "$GCC" ]    || die "找不到 gcc-pineapple.c：把上面 ls 的输出贴回来，我按真实文件名改脚本"
[ -n "$DISPCC" ] || die "找不到 dispcc-pineapple.c：同上"

REV=$(git -C "$SRC" rev-parse --short HEAD)
ok "GCC     = $GCC"
ok "DISPCC  = $DISPCC"
ok "kernel  = $BRANCH @ $REV"

# ---------- 2. 抽块 ----------
block_of() { # $1=file $2=symbol 片段 ; 输出从匹配行到行首 '};'
  awk -v pat="$2" 'index($0, pat){f=1} f{print} f && /^};/{exit}' "$1"
}

hexof() { # 数据走 stdin，参数是字段名优先级表
  local data p v
  data=$(cat)
  for p in "$@"; do
    v=$(printf '%s\n' "$data" \
        | grep -oiE "(^|[^[:alnum:]_])${p}[[:space:]]*=[[:space:]]*0x[0-9a-fA-F]+" \
        | head -1 | grep -oiE '0x[0-9a-fA-F]+')
    if [ -n "${v:-}" ]; then printf '%s' "$v"; return 0; fi
  done
  return 1
}

mkdir -p "$OUT"

say "== gcc_disp_ahb_clk（Linux 符号 gcc_disp_ahb_clk）=="
GCC_BLOCK=$(block_of "$GCC" 'gcc_disp_ahb_clk =')
[ -n "$GCC_BLOCK" ] && printf '%s\n' "$GCC_BLOCK" | head -20 | sed 's/^/    /'
GCC_DISP_AHB=$(printf '%s\n' "$GCC_BLOCK" | hexof cbcr enable_reg halt_reg)

say "== mdss_gdsc（MDSS GDSC）=="
GDSC_BLOCK=$(block_of "$DISPCC" 'mdss_gdsc =')
[ -n "$GDSC_BLOCK" ] && printf '%s\n' "$GDSC_BLOCK" | head -20 | sed 's/^/    /'
GDSC_REG=$(printf '%s\n' "$GDSC_BLOCK" | hexof gdscr reg cbcr)

say "== disp_cc_mdss_ahb_clk =="
DISPCC_AHB_BLOCK=$(block_of "$DISPCC" 'disp_cc_mdss_ahb_clk =')
[ -n "$DISPCC_AHB_BLOCK" ] && printf '%s\n' "$DISPCC_AHB_BLOCK" | head -20 | sed 's/^/    /'
DISPCC_AHB=$(printf '%s\n' "$DISPCC_AHB_BLOCK" | hexof cbcr enable_reg halt_reg)

# ---------- 3. 兜底：直接找 #define ----------
if [ -z "${GCC_DISP_AHB:-}" ]; then
  say "块抽取失败，退回 #define 扫描："
  grep -nE 'DISP(_HF)?_AXI_CBCR|DISP_AHB_CBCR' "$GCC" | head -20 | sed 's/^/    /'
fi
if [ -z "${GDSC_REG:-}" ] || [ -z "${DISPCC_AHB:-}" ]; then
  say "dispcc 兜底扫描："
  grep -nE 'MDSS_GDSC|MDSS_AHB_CBCR|mdss_ahb_clk|mdss_gdsc' "$DISPCC" | head -30 | sed 's/^/    /'
fi

# ---------- 4. 落盘 ----------
: > "$OUT/clocks.env"
{
  printf 'KERNEL_BRANCH=%s\n' "$BRANCH"
  printf 'KERNEL_REV=%s\n'    "$REV"
  printf 'GCC_FILE=%s\n'      "$GCC"
  printf 'DISPCC_FILE=%s\n'   "$DISPCC"
  printf 'GCC_DISP_AHB_CBCR=%s\n'   "${GCC_DISP_AHB:-UNKNOWN}"
  printf 'DISPCC_MDSS_GDSCR=%s\n'   "${GDSC_REG:-UNKNOWN}"
  printf 'DISPCC_MDSS_AHB_CBCR=%s\n' "${DISPCC_AHB:-UNKNOWN}"
} >> "$OUT/clocks.env"

cat > "$OUT/soc-clocks.dtsi" <<EOF
/*
 * manet (Redmi K70 Pro, SM8650-AB) 显示时钟偏移
 * 来源: $BRANCH @ $REV
 *   gcc_disp_ahb_clk        <- $GCC
 *   mdss_gdsc, mdss_ahb_clk <- $DISPCC
 * 生成: $(date -Iseconds)
 *
 * 语义: 这些是 SoC 内 clock 控制器块内的**字节偏移**，由 HakiOS 加上块的 reg base 使用。
 * 如果 soc.dtsi 的 clocks 节点还要求块基址，从 vendor dts 取 clock-controller@ 的 reg:
 *   grep -nE 'clock-controller@' phone.dts
 */
clocks {
	gcc-disp-ahb-cbcr   = <${GCC_DISP_AHB:-0x0}>;
	dispcc-mdss-gdscr   = <${GDSC_REG:-0x0}>;
	dispcc-mdss-ahb-cbcr = <${DISPCC_AHB:-0x0}>;
};
EOF

echo
ok "clocks.env:"
sed 's/^/    /' "$OUT/clocks.env"
echo
ok "$OUT/soc-clocks.dtsi:"
sed 's/^/    /' "$OUT/soc-clocks.dtsi"

if [ "${GCC_DISP_AHB:-}" = "" ] || [ "${GDSC_REG:-}" = "" ] || [ "${DISPCC_AHB:-}" = "" ]; then
  printf '\033[33m[!]\033[0m 有值没抽到，把上面带行号的兜底输出整段贴回来。\n'
else
  printf '\033[32m[+]\033[0m 三个偏移都拿到了，粘进 soc.dtsi 的 clocks { } 即可。\n'
fi
