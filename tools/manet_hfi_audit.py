"""Offline only. Compare candidate A750 layouts and the selected DT tables."""
from pathlib import Path
import re
import struct

ROOT = Path(__file__).resolve().parents[1]
BASE = 0x60020000
LIMIT = 0x60032000


def geometry(count):
    if count == 17:
        return 848, 0x12000, [0]*7+[1]*4+[2]*3+[3]*2+[4]
    if count == 3:
        return 4096, 0x4000, [10]*3
    raise ValueError("Unknown queue count")


def queue_image(count):
    offset, size, priorities = geometry(count)
    buf = bytearray(size)
    struct.pack_into("<6I", buf, 0, 0, 6+12*count, 6, 12, count, count)
    for i, priority in enumerate(priorities):
        struct.pack_into("<4I", buf, 24+48*i, 1, BASE+offset+i*4096, i|(priority<<8), 1024)
        if count == 3:
            struct.pack_into("<3I", buf, 24+48*i+24, 1, 1, 1)
    return buf


def check_image(buf, count):
    offset, size, priorities = geometry(count)
    if len(buf)!=size or BASE+size>LIMIT:
        raise ValueError("Wrong HFI window")
    if struct.unpack_from("<6I",buf)!=(0,6+12*count,6,12,count,count):
        raise ValueError("Wrong queue table")
    previous = BASE+24+48*count
    for i, priority in enumerate(priorities):
        h = struct.unpack_from("<12I",buf,24+48*i)
        start,end = h[1],h[1]+4*h[3]
        if start!=BASE+offset+4096*i or start<previous or end>BASE+size:
            raise ValueError("Overlapping or misplaced ring")
        if (h[0],h[2],h[3])!=(1,priority*256+i,1024):
            raise ValueError("Queue metadata mismatch")
        if h[4:]!=((0,0,1,1,1,0,0,0) if count==3 else (0,)*8):
            raise ValueError("Wrong initial queue state")
        previous=end
    if any(buf[24+48*count:]):
        raise ValueError("Nonempty ring or padding")
    return size-(previous-BASE)


def cells(text,name):
    field=re.search(re.escape(name)+r"\s*=\s*<([^>]+)>",text)
    if not field:
        raise ValueError(name)
    return [int(v,0) for v in field[1].split()]


def compare_dt(dts, legacy):
    def table(name):
        try:
            body=legacy.split(name+"(void)",1)[1].split("};",1)[0].split("= {",1)[1]
        except IndexError as exc:
            raise ValueError(f"Missing reference table {name}") from exc
        return [int(v,0) for v in re.findall(r"\b(0x[0-9a-fA-F]+|\d+)u\b",body)]
    gmu=table("ggl_sm8650_gmu_pwrlevels")
    if len(gmu)!=9:
        raise ValueError("Unexpected reference GMU table")
    expected=[item for i in range(3,len(gmu),3) for item in (gmu[i]*1000,gmu[i+1])]
    if cells(dts,"qcom,gmu-freq-table")!=expected:
        raise ValueError("GMU frequency table differs")
    bw=table("ggl_sm8650_ddr_bw_table_kbps")
    if len(bw)!=10 or cells(dts,"qcom,bus-table-ddr")!=bw:
        raise ValueError("DDR bandwidth table differs")
    gpu=table("ggl_sm8650_gpu_pwrlevels")
    if len(gpu)!=13*9:
        raise ValueError("Unexpected reference GPU table")
    levels=dts.partition("qcom,gpu-pwrlevels-0 {")[2].partition("qcom,gpu-pwrlevels-1 {")[0]
    nodes=re.findall(r"qcom,gpu-pwrlevel@[\da-f]+ \{(.*?)\};",levels,re.S)
    keys=("gpu-freq","level","bus-freq","bus-min","bus-max","acd-level")
    if len(nodes)!=12:
        raise ValueError("Unexpected manet GPU table")
    for i,node in enumerate(reversed(nodes),1):
        row=gpu[9*i:9*i+9]
        actual=[cells(node,"qcom,"+key)[0] for key in keys]
        if actual!=[row[0]*1000,*row[1:5],row[8]]:
            raise ValueError(f"GPU bin 0 mismatch at {i}: {actual} vs {row}")
    return "Matched manet DT: 2 GMU levels, 10 DDR entries, 12 GPU bin-0 rows. Active bin unknown."


if __name__=="__main__":
    for n in (3,17):
        tail=check_image(queue_image(n),n)
        print(f"queues={n} first_offset={geometry(n)[0]} bytes={geometry(n)[1]} unused_tail={tail}")
    path=ROOT/"ref/saskeui-ace5-52r/ios16/gpu/giulia_gpu_a750_legacy_hfi.h"
    print(compare_dt((ROOT/"dump/manet.dts").read_text(encoding="utf8"),path.read_text(encoding="utf8")))
