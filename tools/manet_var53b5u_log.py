"""Check the real START completion separately from CORE and protective reset."""
import re
import sys
from pathlib import Path
from manet_var53b5t_log import assess,features,tables

def start(text):
    rows=list(dict.fromkeys(re.findall(r'manet-gpu: b5u [^\r\n]+',text)))
    if not rows:return False
    m=re.fullmatch(r'manet-gpu: b5u start=1 alloc=(\d+) next=(0x\w+) cmd=(\d+)/(\d+) msg=(\d+)/(\d+) gx_off=1',rows[-1])
    if not m:return False
    count,end,cr,cw,mr,mw=[int(x,0) for x in m.groups()]
    if count>48 or end>0x60200000 or end<0x60040000 or end%4096:return False
    tx,rx,alloc=232,24,0
    for row in rows[:-1]:
        if ' request kind=' in row:continue
        match=re.fullmatch(r'manet-gpu: b5u rx=(\w+) data=(\w+),(\w+) tx=(\d+) rx_end=(\d+)',row)
        if not match:return False
        head,d1,d2,idx,tail=[int(x,0) for x in match.groups()]
        n=(head>>8)&255
        rx+=(n+3)&~3
        if idx!=tx or tail!=rx:return False
        if head&0xfffff in (0x1030a,0x1040a):
            return (row==rows[-2] and d1==0x70010a and not d2 and cr==cw==tx and
                    mr==mw==rx and count<=alloc and (not alloc or count>0) and
                    0<=text.find('manet-gpu: b5q ifpc=1 sched=1 core=1')<text.find(row)
                    <text.find(rows[-1]))
        if head&0xfffff in (0xa14,0xb14) and d1==n-10:
            tx+=12
            alloc+=1
        elif head&0xfffff==0x36e:tx+=8
        else:return False
    return False

if __name__=='__main__':
    text=Path(sys.argv[1]).read_text('utf8',errors='replace')
    perf,bw,_,_=tables(text)
    safe,core,reason=assess(text,features(text,perf and bw))
    ok=start(text)
    print(reason)
    for row in dict.fromkeys(re.findall(r'manet-gpu: b5u [^\r\n]+',text)):print(row)
    print(f'core={core} start={ok} retained={safe} gx_boot=False')
    sys.exit(0 if safe and core and ok else 1)
