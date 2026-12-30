"""Separate initial query, two table replies and fresh GBIF acknowledgements."""
from pathlib import Path
import re
import sys
from manet_var53b5f_log import check as previous

def check(text):
    ready,query,_,rows=previous(text)
    rows=rows[:-1]
    events=list(dict.fromkeys(re.findall(r'manet-gpu: b5i [^\r\n]+',text)))
    def one(pattern):
        hits=[re.fullmatch("manet-gpu: b5i "+pattern,row) for row in events]
        hits=[m for m in hits if m]
        return hits[0] if len(hits)==1 else None
    def ordered(*patterns):
        pos=[text.find("manet-gpu: "+p) for p in patterns]
        return min(pos)>=0 and pos==sorted(pos)
    def reply(msg,hdr):
        m=one(fr"reply id={msg} head=(0x[0-9a-f]+) echo={hdr:#x} status=0")
        return bool(m and ((int(m[1],16)>>8)&4095) in (0x103,0x104))
    v=one("version=0x20060001 valid=1")
    rings=one("tables=2 cmd=216/216 msg=12/12 core=0")
    perf=bool(query and v and reply(15,0x20340f) and ordered("b5g live ","b5i version=","b5i reply id=15 "))
    bw=bool(perf and rings and reply(3,0x30a003) and ordered("b5i reply id=15 ","b5i reply id=3 ",
        "b5i tables=2 ","b5f reset=1 "))
    clean=bool(one(r"baseline=(?:0|0x3) client=0x1") and one("arbiter=0x2 transition=1") and
        one("fresh=1 final=2") and ordered("b5f reset=1 ","b5i baseline=","b5i arbiter=",
        "b5i fresh=1","b5f end phase=9 fw=1 hfi=1 ack=1 reset=1 drain=1 removed=1 hold=1",
        "b5f state ctrl=0 global=0 cb=0x400 irq=0 route=0x20000 halt=0x2 ack=0x2 cm3=0x1")
        and "b5f terminal return" in text)
    return perf,bw,clean,rows+events+[f"Performance ACK={perf}",f"Bandwidth ACK={bw}",
        f"Fresh GBIF drain and mapping removal={clean}", "CORE_FW_START and GX not requested"]

if __name__=="__main__":
    p,b,c,rows=check(Path(sys.argv[1]).read_text("utf8",errors="replace"))
    print("\n".join(rows))
    sys.exit(0 if p and b and c else 1)
