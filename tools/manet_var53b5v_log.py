"""Distinguish OOB power, clocks and subsequent power collapse."""
from pathlib import Path
import re
import sys
from manet_var53b5u_log import start,assess,features,tables

def core_ack(text):
    rows=list(dict.fromkeys(re.findall(r'manet-gpu: b5i reply [^\r\n]+',text)))
    expected=[(15,0x20340f),(3,0x30a003),(11,0x40040b),(11,0x50040b),(14,0x60020e)]
    if len(rows)!=5:return False
    for row,(msg,hdr) in zip(rows,expected):
        m=re.fullmatch(fr'manet-gpu: b5i reply id={msg} head=(0x[0-9a-f]+) echo={hdr:#x} status=0',row)
        if not m or int(m[1],0)&0xfffff not in (0x10300+msg,0x10400+msg):return False
    return text.find(rows[-1])<text.find('manet-gpu: b5q ifpc=1 sched=1 core=1 cmd=228/228 msg=24/24 live_gx_off=1')

def power(text):
    rows=list(dict.fromkeys(re.findall(r'manet-gpu: b5v [^\r\n]+',text)))
    if len(rows)!=3:return False,False
    m=re.fullmatch(r'manet-gpu: b5v dcvs=(\w+) echo=0xc0041e status=0',rows[0])
    if not m or (int(m[1],0)&0xfffff) not in (0x1031e,0x1041e):return False,False
    if rows[1]!='manet-gpu: b5v vote=1 cmd=284/284 msg=80/80':return False,False
    m=re.fullmatch(r'manet-gpu: b5v before=(\w+) ack=1 irq=(\w+) live=(\w+) on=1 release=1 after=(\w+) off=([01])',rows[2])
    if not m:return False,False
    before,irq,live,after,off=[int(x,0) for x in m.groups()]
    ok=bool(0<=text.find('manet-gpu: b5u start=1 alloc=4 next=0x60052000 cmd=280/280 msg=76/76 gx_off=1')<text.find(rows[0])
            and before&1 and before!=0xffffffff and 0x80000000<=irq<0xffffffff and not live&3)
    return ok,bool(ok and off and after&1 and after!=0xffffffff and text.find(rows[2])<text.find('manet-gpu: b5f reset=1'))

if __name__=='__main__':
    text=Path(sys.argv[1]).read_text('utf8',errors='replace')
    perf,bw,_,_=tables(text)
    f=features(text,perf and bw)
    safe,_,reason=assess(text,f)
    core=core_ack(text)
    on,off=power(text)
    print(reason)
    for row in dict.fromkeys(re.findall(r'manet-gpu: b5[vut] [^\r\n]+',text)):print(row)
    print(f'core={core} start={start(text)} gx_on={on} gx_off_after_release={off} retained={safe}')
    sys.exit(0 if core and start(text) and on and off and safe else 1)
