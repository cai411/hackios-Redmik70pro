# manet (Redmi K70 Pro / SM8650) bring-up 取证包

目标：把 HakiOS 移植需要的**三个时钟偏移**和**设备侧硬事实**，用三份脚本在你自己机器上一次性抽出来。
会话内的 shell 起不来（`pwsh` 每次都是 `[exit code: 3221225794]`，STATUS_DLL_INIT_FAILED），
所以 adb / git / dtc 都没法由我这边代跑 —— 命令已封装成脚本，你本地执行，输出贴回来即可。

| 文件 | 作用 | 依赖 |
|---|---|---|
| `01-dump-device.ps1` | 抓设备事实：getprop、`/proc/cmdline`（面板名）、分区表、`/sys/firmware/fdt`，可选备份分区 | Windows + adb |
| `02-extract-clocks.sh` | 从 `bsp-manet-u-oss` 稀疏克隆 `drivers/clk/qcom`，抽出 `gcc-disp-ahb-cbcr` / `dispcc-mdss-gdscr` / `dispcc-mdss-ahb-cbcr`，直接生成 `soc-clocks.dtsi` | Git Bash 或 WSL + git |
| `03-make-dts.sh` | `fdt.dtb → phone.dts`、提面板名、校验，并调 `tools/boards.py new manet` 建板级包 | Git Bash 或 WSL + dtc + HakiOS 仓库 |

## 执行顺序

```bash
# 0) Windows 侧，手机已解锁 USB 调试并授权
pwsh -File .\manet-bringup\01-dump-device.ps1
#    要备份分区（需 root）再加：-BackupPartitions

# 1) Git Bash / WSL 侧
bash manet-bringup/02-extract-clocks.sh

# 2) 拿到 phone.dts 之后
bash manet-bringup/03-make-dts.sh
```

## 三份产物

- `dump/getprop.txt`、`dump/cmdline.txt`、`dump/by-name.txt` → 机型/槽位/分区口径
- `dump/fdt.dtb`、`dump/phone.dts` → 活的设备树（板级包 `board.dts` 的底稿）
- `clocks/soc-clocks.dtsi`、`clocks/clocks.env` → 三个寄存器偏移，直接粘进 `soc.dtsi`

## 需要回贴给我的四样东西

1. `clocks/clocks.env`（三个十六进制值 + 命中的源文件行号）
2. `dump/cmdline.txt` 里 `msm_drm.dsi_display0=` 的值（面板型号）
3. `dump/by-name.txt` 里是否存在 `xbl` / `xbl_config` / `abl` / `dtbo` / `boot` / `init_boot` / `vendor_boot` / `uefi*`
4. `dump/getprop.txt` 里 `ro.boot.hardware`、`ro.boot.slot_suffix`、`ro.build.display.id`

拿到 1 就能补 `soc.dtsi` 的 `clocks {}`，拿到 2 就能填 `display {}`，拿到 3 决定阶段二走
Mu-Silicium（需要 xbl/abl 侧信息）还是 U-Boot（只要 dts）。4 用于锁定固件版本，避免下次刷了别的包对不上。

## 红线

- `01-*.ps1 -BackupPartitions` 只做**读**：`dd if=/dev/block/by-name/...` → `/sdcard/manet-backup/` → `adb pull`。
  全程不写任何分区。
- 备份别只留在手机上：`/sdcard` 会随恢复出厂被清。
- 先确认 `fastboot getvar unlocked` 返回 `unlocked: yes` 再谈刷写；`xbl` 刷坏是硬砖，没有 EDL 授权救不回。
