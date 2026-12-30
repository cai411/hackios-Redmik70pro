"""Validate b5's disabled context trial separately from any later GMU activation."""
import re
import sys
from pathlib import Path
from manet_var53b4_log import check as previous, STEPS

def check(text):
    prior,rows=previous(text)
    events=list(dict.fromkeys(re.findall(r"manet-gpu: b5 [^\r\n]+",text)))
    markers=["manet-gpu: b4 end ",*events,STEPS[3]]
    pos=[text.find(m) for m in markers]
    ok=prior and len(events)==6 and min(pos)>=0 and pos==sorted(pos)
    if ok:
        ok=events[0]=="manet-gpu: b5 begin reset=1 blocked=1 disabled=1"
        bits=views=0
        for i,target in enumerate((1,0x1f300,0x38011,0x80803520)):
            m=re.fullmatch(fr"manet-gpu: b5 step={i} delta=(\w+) target={target:#x} maskdiff=(\w+)",events[i+1])
            if not m or not all(re.fullmatch(r"(?:0x[0-9a-f]+|0)",s) for s in m.groups()):
                ok=False
                break
            delta,diff=(int(s,0) for s in m.groups())
            if delta>1023 or diff & ~(0x60 if i==2 else 0):
                ok=False
            bits|=delta&(1<<i)
            views|=delta&~(1<<i)
        ok=ok and bits&3==3 and events[-1]==(
            f"manet-gpu: b5 end changed={bits} accepted=15 restored={bits} views={views:#x} exact=1 ok=1 translation=0"
            .replace("views=0x0 ","views=0 "))
    return ok,rows+events+[f"Disabled CB2 format trial and restoration verified={ok} (no translation)"]

if __name__=="__main__":
    ok,rows=check(Path(sys.argv[1]).read_text("utf8",errors="replace"))
    print("\n".join(rows))
    sys.exit(0 if ok else 1)
