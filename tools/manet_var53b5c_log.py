"""Validate a disabled retained context, never report a full register restore."""
import re
import sys
from pathlib import Path
from manet_var53b4_log import check as previous, STEPS

def expected(diff):
    rows=["b5c begin reset=1 disabled=1 blocked=1"]
    for i,target in enumerate((1,0x1f300,0x38011,0x80803520)):
        rows.append(f"b5c intent={i} target={target:#x}")
        if i==0:
            rows.append("b5a global=0 cb=0x400 mode=0x1 sticky=0")
        rows.append(f"b5c read={i} delta={1<<i:#x} diff="+(diff if i==2 else "0"))
    rows.append("b5c disabled=1 roots_unchanged=1 exact_restore=0")
    return ["manet-gpu: "+row for row in rows]

def check(text):
    prior,rows=previous(text)
    events=re.findall(r"manet-gpu: b5\w* [^\r\n]+",text)
    for diff in ("0","0x20","0x40","0x60"):
        group=expected(diff)
        if events and events==group*(len(events)//len(group)):
            pos=[text.find(k) for k in ("manet-gpu: b4 end ",*group,STEPS[3])]
            good=prior and min(pos)>=0 and pos==sorted(pos)
            break
    else:
        good=False
    return good,rows+events[:len(group)]+[f"CB2 disabled, format retained, SID5 removed verified={good}"]

if __name__=="__main__":
    ok,rows=check(Path(sys.argv[1]).read_text("utf8",errors="replace"))
    print("\n".join(rows))
    sys.exit(0 if ok else 1)
