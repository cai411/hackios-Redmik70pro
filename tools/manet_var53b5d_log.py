"""Require reset-held firmware, private packet, and complete b5c teardown."""
import re
import sys
from pathlib import Path
from manet_var53b5c_log import check as previous, STEPS

PREFIX="manet-gpu: b5d "
PACKET=PREFIX+"packet=1 query=125 posted=0 doorbell=0"
BEGIN=PREFIX+"tcm begin reset=1 published=0"
END=PREFIX+"tcm used=135 verified=8192 restored=135 checked=8192 ok=1 released=0"
WORD=r"(0|0x[0-9a-f]{1,8})"
INITIAL=PREFIX+rf"initial cba2r=0 cbar=0 tcr2={WORD} tcr={WORD} retained=0 asid2_hint=[01] lease=0"

def check(text):
    prior,rows=previous(text.replace(PREFIX,"manet-gpu: stage5d "))
    events=re.findall(PREFIX+r"[^\r\n]+",text)
    good=False
    if len(events)>=4:
        match=re.fullmatch(INITIAL,events[1])
        group=[PACKET,events[1],BEGIN,END]
        markers=["manet-gpu: b2 snapshot complete",PACKET,"manet-gpu: b2 hfi_page=",
                 "manet-gpu: b2 streams pass=1",events[1],STEPS[0],
                 "manet-gpu: b5c disabled=1",BEGIN,END,STEPS[3]]
        pos=[text.find(k) for k in markers]
        if match and events==group*(len(events)//4) and min(pos)>=0 and pos==sorted(pos):
            a,b=(int(v,0) for v in match.groups())
            good=prior and a&~0x60!=0x38011 and b!=0x80803520 and 0xffffffff not in (a,b)
    return good,rows+events[:4]+[f"TCM verified and restored under reset={good}, no GMU boot or HFI submission"]

if __name__=="__main__":
    ok,rows=check(Path(sys.argv[1]).read_text("utf8",errors="replace"))
    print("\n".join(rows))
    sys.exit(0 if ok else 1)
