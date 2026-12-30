#!/usr/bin/env bash
# 03-make-dts.sh — fdt.dtb -> phone.dts -> HakiOS 板级包 (manet)
#
# 前置: 01-dump-device.ps1 已产出 dump/fdt.dtb（root）
#       若没 root，见文末 “无 root 备用路线” 里的 payload-dumper-go 流程
#
# 用法:
#   bash 03-make-dts.sh
#   FDT=dump/fdt.dtb HAKIOS=hakios-xnu-kernel bash 03-make-dts.sh

set -uo pipefail

FDT="${FDT:-dump/fdt.dtb}"
OUTDTS="${OUTDTS:-dump/phone.dts}"
HAKIOS="${HAKIOS:-hakios-xnu-kernel}"
HAKIOS_REPO="${HAKIOS_REPO:-https://github.com/oosexgang/hakios-xnu-kernel.git}"
BOARD="${BOARD:-manet}"
SOC="${SOC:-sm8650}"
DESC="${DESC:-Xiaomi Redmi K70 Pro}"

say() { printf '\033[36m[*]\033[0m %s\n' "$*"; }
ok()  { printf '\033[32m[+]\033[0m %s\n' "$*"; }
warn(){ printf '\033[33m[!]\033[0m %s\n' "$*"; }
die() { printf '\033[31m[x]\033[0m %s\n' "$*" >&2; exit 1; }

# ---------- 1. fdt -> dts ----------
if [ -f "$FDT" ]; then
  command -v dtc >/dev/null || die "缺 dtc：Ubuntu 用 sudo apt install device-tree-compiler；Windows 用 WSL/Git Bash + dtc"
  say "反编译 $FDT -> $OUTDTS（dtc 的 Warning 可忽略）"
  dtc -I dtb -O dts -f -o "$OUTDTS" "$FDT" 2>/dev/null || die "dtc 失败：fdt.dtb 可能不是合法 DTB（检查是不是被文本重定向破坏了）"
  ok "phone.dts = $(wc -l < "$OUTDTS") 行"
else
  warn "$FDT 不存在，跳过反编译。走后文 OTA 路线拿到 dtbo.dts 后再跑本脚本并设 FDT=..."
fi

# ---------- 2. 从 dts 里挑板级包要用的东西 ----------
if [ -f "$OUTDTS" ]; then
  echo
  say "== model / compatible =="
  grep -nE '^\s*(model|compatible)\s*=' "$OUTDTS" | head -8 | sed 's/^/    /'

  say "== 面板 / 显示 =="
  grep -niE 'panel|dsi_display|qcom,dsi' "$OUTDTS" | head -20 | sed 's/^/    /'

  say "== 内存 / DDR =="
  grep -niE 'memory@|device_type\s*=\s*"memory"' "$OUTDTS" | head -10 | sed 's/^/    /'

  say "== clock controller 块基址（clocks { } 可能要）=="
  grep -nE 'clock-controller@|clock-controller\s*\{' "$OUTDTS" | head -20 | sed 's/^/    /'

  say "== 触摸 / 电源键 / tlmm =="
  grep -niE 'touch|goodix|focaltech|pinctrl@|pon@|spmi' "$OUTDTS" | head -20 | sed 's/^/    /'
fi

# ---------- 3. 建板级包 ----------
if [ ! -d "$HAKIOS/.git" ]; then
  say "clone HakiOS (branch common)"
  git clone --depth=1 -b common "$HAKIOS_REPO" "$HAKIOS" || die "clone HakiOS 失败"
fi

[ -x "$HAKIOS/tools/boards.py" ] || die "没有 $HAKIOS/tools/boards.py —— 确认分支是 common"

if [ -f "$OUTDTS" ]; then
  say "boards.py new $BOARD --soc $SOC --dts $OUTDTS"
  ( cd "$HAKIOS" && ./tools/boards.py new "$BOARD" --soc "$SOC" --dts "../$OUTDTS" --description "$DESC" ) \
    || die "boards.py new 失败：把它打印的错误贴回来（多半是 --dts 路径或 dts 里缺 model）"
else
  warn "没有 phone.dts，先只建空壳板级包（后面再补 --dts）"
  ( cd "$HAKIOS" && ./tools/boards.py new "$BOARD" --soc "$SOC" --description "$DESC" ) || die "boards.py new 失败"
fi

# ---------- 4. 后处理：塞 clocks ----------
CLKFILE="${CLKFILE:-clocks/soc-clocks.dtsi}"
if [ -f "$CLKFILE" ]; then
  BOARD_DTS=$(find "$HAKIOS/arch/arm64/boot/dts" -maxdepth 2 -name 'board.dts' -path "*$BOARD*" | head -1)
  if [ -n "$BOARD_DTS" ]; then
    if grep -q 'gcc-disp-ahb-cbcr' "$BOARD_DTS" 2>/dev/null; then
      ok "$BOARD_DTS 里已有 clocks 配置，未改动（对照 $CLKFILE 手工核）"
    else
      say "把 $CLKFILE 插到 $BOARD_DTS 的根节点里（手工确认位置后再粘，别让 dtsc 语法检查失败）"
      sed 's/^/    /' "$CLKFILE"
    fi
    echo
    say "板级包路径："
    find "$HAKIOS/arch/arm64/boot/dts" -maxdepth 2 -path "*$BOARD*" | sed 's/^/    /'
  fi
  echo
  say "自检（必须无 error）："
  ( cd "$HAKIOS" && ./tools/boards.py check ) || warn "boards.py check 有报错，贴回来"
  ( cd "$HAKIOS" && ./tools/boards.py status "$BOARD" )
else
  warn "还没跑 02-extract-clocks.sh，clocks 未填（先留 soft backlight 也能起）"
fi

cat <<'EOF'

---------- 无 root 备用路线（拿 dtbo 里的 dts） ----------
# 1) 从你手机上当前固件的完整 OTA 包解出 payload.bin，然后：
payload-dumper-go -o ota payload.bin          # 得到 ota/dtbo.img, ota/boot.img ...
# 2) 展开 dtbo 里的每个 dtb：
mkdtimg dump ota/dtbo.img -b dtbo              # 产出 dtbo.0.dtb, dtbo.1.dtb ...
for f in dtbo.*.dtb; do dtc -I dtb -O dts -f -o "${f%.dtb}.dts" "$f" 2>/dev/null; done
# 3) 找带 manet 的那一份（可能只是 fragment，没有完整内存/时钟信息）：
grep -l -i manet dtbo.*.dts
# 4) 再跑：FDT=dtbo.N.dtb bash 03-make-dts.sh
# 注意: dtbo 是 overlay fragment，不像 /sys/firmware/fdt 那样完整；
#       clocks / memory 这类信息优先用 root 抓的 fdt.dtb。
EOF
