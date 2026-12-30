"""Separate the direct CP, PAS, GMU, RSC and mapping lifetime evidence."""
from pathlib import Path
import sys,re
from manet_var53c14a_log import check as previous

def check(text):
    r=previous(text)
    r.update(ack=False,prepared=False,sleep=False,released=False)
    rows=iter(dict.fromkeys(re.findall(r'manet-gpu: c15 ([^\r\n]+)',text)))
    def take(pattern):return re.fullmatch(pattern,next(rows,''))
    def stage(n,cmd,msg):
        return take(fr'stage={n} level=(\w+) gfx=(\w+) busy=(\w+) busy2=\w+ irq=\w+ cmd={cmd} msg={msg}')
    if not r['validated'] or not stage(0,'228/228','24/24') or not stage(1,'228/228','24/24'):return r
    if not take(r'counter=\w+ request=0x700321 freq=1 bw=1') or not stage(2,'232/232','24/28'):return r
    ack=take(r'ack=(\w+) echo=0x700321 status=0')
    if not ack or int(ack[1],0)&0xfffff not in (0x10321,0x10421):return r
    r['ack']=True
    m=stage(3,'232/232','28/28')
    if not m or not int(m[2],0)&1 or int(m[3],0)&(1<<30):return r
    if not take('retired=1 prepared=1') or not r['off']:return r
    r['prepared']=True
    m=take(r'sleep=1 reset=1 off=1 req=0 rsc=(\w+) busy=0 hold=1')
    if not m or not int(m[1],0)&65536 or next(rows,''):return r
    r['sleep']=bool(re.search(r'b5f end phase=\d+ fw=1 hfi=1 ack=1 reset=1 drain=0 removed=0 hold=1',text))
    return r

if __name__=='__main__':
    text=Path(sys.argv[1]).read_text('utf8',errors='replace')
    for row in dict.fromkeys(re.findall(r'manet-gpu: (?:c1 |c14a |c14 |c15 |c9a |c9 |c53 |b5[vpoxjn] |b5f (?:reset|end|state))[^\r\n]+',text)):print(row)
    r=check(text)
    print(r)
    sys.exit(0 if r['sleep'] else 1)
