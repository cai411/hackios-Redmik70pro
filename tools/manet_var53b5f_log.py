"""Separate observed CM3 readiness, a validated HFI reply and quiescence."""
from pathlib import Path
import re
import sys

def check(text):
    rows=list(dict.fromkeys(re.findall(r"manet-gpu: b5[fgh] (?!terminal return)[^\r\n]+",text)))
    unhalt=[r for r in rows if re.fullmatch(r"manet-gpu: (?:b5f unhalt=1 ack=0|b5g unhalt=1 ack=(?:0|0x3)) releasing=1",r)]
    def line(pattern):
        hits=[re.fullmatch("manet-gpu: b5f "+pattern,row) for row in rows]
        hits=[m for m in hits if m]
        return hits[0] if len(hits)==1 else None
    fw=line(r"cm3_reset=0 init=(0x[0-9a-f]+) ready=1 hfi_before=(?:0|0x1)")
    ordered=["b5d tcm used=135 verified=8192 restored=135 checked=8192 ok=1 released=0",
             "b5f publish root=private leaves=138 asid=2 reset=1","b5f roots match=1 control=0",
             "b5f enabled=1 sid=5 bank=2 synced=1 scm_begin=1","b5f scm=0 answer=",
             "b5f tcm=540 config=1",unhalt[0][11:] if len(unhalt)==1 else "invalid-unhalt","b5f cm3_reset="]
    pos=[text.find("manet-gpu: "+s) for s in ordered]
    ready=bool(fw and int(fw[1],0)&0xfff==0x100 and min(pos)>=0 and pos==sorted(pos))
    result=line(r"reset=1 hfi=1 ack=1 value=(0|0x[0-9a-f]+) status=(0x[0-9a-f]+)")
    end=line(r"end phase=9 fw=1 hfi=1 ack=1 reset=1 drain=([01]) removed=([01]) hold=1")
    reply=bool(ready and result and int(result[2],0)&1 and end and
               pos[-1]<text.find(result[0])<text.find(end[0]))
    if "manet-gpu: b5h " in text:
        starts=[r for r in rows if r.startswith("manet-gpu: b5h ")]
        live=[r for r in rows if r.startswith("manet-gpu: b5g live ")]
        consumed=bool(len(starts)==len(live)==1 and
            re.fullmatch(r"manet-gpu: b5h hfi_start ctrl=(?:0|0x1) status=(?:0|0x1)",starts[0]) and
            re.fullmatch(r"manet-gpu: b5g live halt=0 ack=(?:0|0x[0-3]) fw=0x100 hfi=0x1 cmd=4/4 msg=4/4",live[0]) and
            pos[-1]<text.find(starts[0])<text.find(live[0])<text.find("manet-gpu: b5f reset="))
        rows.append(f"Both HFI rings advanced and consumed={consumed}")
        reply=reply and consumed
    clean=bool(line(r"state ctrl=0 global=0 cb=(?:0x400|0) irq=0 route=0x20000 halt=0x3 ack=0x3 cm3=0x1")
               and line(r"end phase=\d+ fw=\d hfi=\d ack=\d reset=1 drain=1 removed=1 hold=1")
               and "panic(cpu" in text and "b5f terminal return" in text)
    rows.extend([f"CM3 firmware ready={ready}",f"HFI GET_VALUE reply verified={reply}",
                 f"Reset, drain and unmap verified={clean}; pool retained until reboot"])
    return ready,reply,clean,rows

if __name__=="__main__":
    ready,reply,clean,rows=check(Path(sys.argv[1]).read_text("utf8",errors="replace"))
    print("\n".join(rows))
    sys.exit(0 if ready and reply and clean else 1)
