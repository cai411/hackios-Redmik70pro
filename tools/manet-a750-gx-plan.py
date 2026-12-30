"""Offline check of manet SQE/AQE images and u's GPU-visible import ranges.
Does not publish page tables or interact with a device.
"""
import hashlib
from pathlib import Path
import re
import struct
import sys
from manet_var53b5u_log import start

IMAGES = (
    ("sqe", 0x61000000, 85300, "8e2c5ce74140de7e161f14654b44de999855bce01b690fdd18c3358a73498cd1"),
    ("aqe", 0x61020000, 33176, "25237c161d727b8ea92b4beb837a31651b44ea78bfc34d95672af8f346a45825"),
)

def plan(directory, log):
    text = log.read_text("utf8", errors="replace")
    if not start(text):
        raise ValueError("unverified START")
    records = list(dict.fromkeys(re.findall(r"manet-gpu: b5u request [^\r\n]+",text)))
    expected = [(2,0x33f,4096,2),(15,0x339,4096,15),(16,0x178,32768,16),(1,0x37b,32768,26)]
    if len(records)!=len(expected):
        raise ValueError("unexpected number of allocations")
    va=0x60040000
    spans=[]
    for line, (kind,flags,size,handle) in zip(records,expected):
        if line!=f"manet-gpu: b5u request kind={kind} flags={flags:#x} bytes={size:#x} align=0 handle={handle}":
            raise ValueError(line)
        if flags&1:
            spans.append((va,va+size,f"import kind={kind} handle={handle} flags={flags:#x}"))
        va+=size
    for name,base,size,digest in IMAGES:
        data=(directory/f"gen70900_{name}.fw").read_bytes()
        if len(data)!=size or hashlib.sha256(data).hexdigest()!=digest:
            raise ValueError(f"{name} differs from manet vendor_a")
        prefix,first,length=struct.unpack_from("<III",data)
        if prefix or length!=0x01000000+(size-4)//4:
            raise ValueError(f"{name} header mismatch")
        spans.append((base,base+((size-4+4095)&~4095),
                      f"{name} source_offset=4 payload={size-4} first={first:#x}"))
    if any(left[1]>right[0] for left,right in zip(spans,spans[1:])) or spans[-1][1]>0x61030000:
        raise ValueError("overlap")
    return spans

if __name__=="__main__":
    for lo,hi,tag in plan(Path(sys.argv[1]),Path(sys.argv[2])):
        print(f"[{lo:#x},{hi:#x}) pages={(hi-lo)//4096} {tag}")
