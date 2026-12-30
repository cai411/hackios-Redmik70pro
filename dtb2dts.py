#!/usr/bin/env python3
# dtb2dts.py — 纯 Python 的 DTB -> 类 dts 文本转换器（不依赖 libfdt / dtc，Windows 上直接能跑）
#
# 用法:
#   python dtb2dts.py fdt.dtb manet.dts
#   python dtb2dts.py fdt.dtb                 # 打印到 stdout
#   python dtb2dts.py fdt.dtb --grep disp     # 只打印含关键字的行（看显示/触摸/串口相关节点）
#
# 说明:
#   * 输入是扁平设备树二进制 (magic 0xd00dfeed)，/sys/firmware/fdt 与 boot.img 里拆出的 dtb 都是这个格式。
#   * 输出不是 100% 严格可编译的 dts（不做 phandle/label 还原、不合并 include），但结构与属性值完整，
#     足够用于移植时抄 compatible / reg / interrupts / gpio / power-domain。
#   * 若想得到严格可编译的 dts，用 dtc: dtc -I dtb -O dts -o manet.dts fdt.dtb

import struct
import sys

FDT_MAGIC = 0xD00DFEED
FDT_BEGIN_NODE = 1
FDT_END_NODE = 2
FDT_PROP = 3
FDT_NOP = 4
FDT_END = 9


def be32(buf, off):
    return struct.unpack_from(">I", buf, off)[0]


def cstr(buf, off):
    end = buf.index(b"\0", off)
    return buf[off:end].decode("utf-8", "replace")


def fmt_value(val, pname):
    if not val:
        return "true" if pname in ("compatible", "", "status") else ""  # 空属性在 dts 里就是布尔

    # 1) 可打印字符串（可能多个，\0 分隔）
    printable = all(32 <= b <= 126 or b in (0, 9, 10) for b in val)
    if printable and val[-1] == 0:
        parts = [p.decode("utf-8", "replace") for p in val.split(b"\0") if p]
        if parts:
            return ", ".join('"%s"' % p.replace('"', '\\"') for p in parts)

    # 2) 32 位整数数组
    if len(val) % 4 == 0:
        cells = [be32(val, i) for i in range(0, len(val), 4)]
        if len(cells) == 1:
            return "<0x%x>" % cells[0]
        return "<" + " ".join("0x%x" % c for c in cells) + ">"

    # 3) 裸字节
    return "[" + " ".join("%02x" % b for b in val) + "]"


def dtb_to_dts(data):
    if be32(data, 0) != FDT_MAGIC:
        raise SystemExit("不是合法 DTB（magic != 0xd00dfeed）；若是 dtb.img 复合体，先拆出单个 dtb")

    totalsize = be32(data, 4)
    off_struct = be32(data, 8)
    off_strings = be32(data, 12)
    version = be32(data, 20)
    last_comp = be32(data, 24)
    boot_cpu = be32(data, 28)
    size_strings = be32(data, 32)

    lines = []
    lines.append("// 由 dtb2dts.py 生成 —— 结构完整、非严格可编译")
    lines.append("// totalsize=0x%x version=%d last_comp_version=%d boot_cpuid_phys=%d"
                 % (totalsize, version, last_comp, boot_cpu))

    strings = data[off_strings:off_strings + size_strings]
    pos = off_struct
    depth = 0
    node_count = 0

    while pos < len(data):
        tok = be32(data, pos)
        pos += 4

        if tok == FDT_BEGIN_NODE:
            name = cstr(data, pos)
            pos = (pos + len(name) + 1 + 3) & ~3
            node_count += 1
            label = name if name else "/"
            lines.append("\t" * depth + label + " {")
            depth += 1

        elif tok == FDT_END_NODE:
            depth = max(depth - 1, 0)
            lines.append("\t" * depth + "};")

        elif tok == FDT_PROP:
            ln = be32(data, pos)
            nameoff = be32(data, pos + 4)
            pos += 8
            val = data[pos:pos + ln]
            pos = (pos + ln + 3) & ~3
            pname = cstr(strings, nameoff)
            rendered = fmt_value(val, pname)
            lines.append("\t" * depth + "\t%s%s;" % (pname, (" = " + rendered) if rendered else ""))

        elif tok == FDT_NOP:
            continue

        elif tok == FDT_END:
            break

        else:
            raise SystemExit("DTB 结构块在 offset 0x%x 处遇到非法 token %d" % (pos - 4, tok))

    lines.append("")
    lines.append("// 节点数: %d" % node_count)
    return "\n".join(lines)


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1

    src = argv[1]
    dst = None
    filters = []
    i = 2
    while i < len(argv):
        if argv[i] == "--grep":
            i += 1
            if i < len(argv):
                filters.append(argv[i])
        else:
            dst = argv[i]
        i += 1

    with open(src, "rb") as f:
        data = f.read()

    out = dtb_to_dts(data)

    if filters:
        ls = out.splitlines()
        keep = set()
        for n, line in enumerate(ls):
            if any(f.lower() in line.lower() for f in filters):
                keep.update(range(max(0, n - 8), min(len(ls), n + 1)))
        out = "\n".join(l for n, l in enumerate(ls) if n in keep)

    if dst:
        with open(dst, "w", encoding="utf-8", newline="\n") as f:
            f.write(out)
        print("[+] 写入 %s (%d 行)" % (dst, out.count("\n") + 1))
    else:
        sys.stdout.write(out)

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
