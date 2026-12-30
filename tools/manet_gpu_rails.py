"""Compare command database capabilities with SM8650 clock tables, offline only."""
from pathlib import Path
import re
import sys
from manet_hfi_audit import cells

ROOT = Path(__file__).resolve().parents[1]


def rail_tables(text):
    result = {}
    addresses = set()
    for name in ("cx.lvl", "mx.lvl", "mxc.lvl"):
        key = re.escape(name)
        headers = set(re.findall(rf"manet-gpu: rail name={key} addr=(0x[0-9a-f]+) count=(\d+)\s*$", text, re.M))
        rows = sorted(set((int(i),int(v)) for i,v in re.findall(
            rf"manet-gpu: level name={key} index=(\d+) value=(\d+)\s*$", text, re.M)))
        if len(headers)!=1:
            raise ValueError(f"{name} missing or conflicting header")
        addr,count = next(iter(headers))
        if not int(addr,16) or int(addr,16) in addresses:
            raise ValueError(f"{name} missing or aliased address")
        addresses.add(int(addr,16))
        levels = [v for _,v in rows]
        if (not 1<=len(rows)<=16 or len(rows)!=int(count) or
            [i for i,_ in rows]!=list(range(len(rows))) or levels[0]!=0 or
            levels!=sorted(set(levels)) or levels[-1]>65535):
            raise ValueError(f"{name} invalid level sequence")
        result[name]=levels
    return result


def select_level(levels, floor):
    for index,value in enumerate(levels):
        if value>=floor:
            return index,value
    raise ValueError(f"No supported level at or above {floor}")


def compare(text, dt):
    rails = rail_tables(text)
    node = dt.partition("qcom,gmu@3d69000 {")[2].partition("};")[0]
    if cells(node,"qcom,gmu-freq-table") != [260000000,64,625000000,128]:
        raise ValueError("Unexpected manet GMU table")
    for name,levels in rails.items():
        yield f"{name} {levels}"
    # OnePlusOSS e39bf703, gpucc-pineapple.c, vdd-level.h and rpmh-regulator-levels.h.
    # HUB=200 MHz requires CX 56. GMU source votes on CX/MX. PLL1 votes on MX.
    for rate,dt_level,source,pll in [(260,64,56,56),(625,128,128,192)]:
        yield f"GMU {rate} MHz: DT={dt_level}, clock source CX/MX={source}, PLL1 {rate*2} MHz MX={pll}"
        for rail,floor in [("cx.lvl",max(56,source,dt_level)),("mx.lvl",max(source,pll))]:
            index,value=select_level(rails[rail],floor)
            yield f"  {rail} reference floor={floor}, first matching index={index} level={value}"
    yield "No live votes or voltage measured. No hardware changes authorized by this comparison."


if __name__=="__main__":
    raw=Path(sys.argv[1]).read_text(encoding="utf8",errors="replace")
    for line in compare(raw,(ROOT/"dump/manet.dts").read_text(encoding="utf8")):
        print(line)
